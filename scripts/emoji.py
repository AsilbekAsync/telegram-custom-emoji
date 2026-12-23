#!/usr/bin/env python3
"""Search, validate, and render Telegram custom emoji from references/icon_map.csv.

Placeholder syntax:
    {e:check_circle}        -> icon by name with its default fallback emoji
    {e:alert_circle|⚠️}     -> icon by name with an explicit fallback emoji override
    {e:5774022692642492953} -> icon by numeric custom_emoji_id from the map

Subcommands:
    search <query...>  Find icons by name, fallback emoji, or ID
    render [text|-]    Render placeholders to Telegram HTML or MessageEntity JSON
    validate           Verify icon_map.csv integrity (unique IDs/names, valid format)

Examples:
    python3 scripts/emoji.py search check
    python3 scripts/emoji.py render "Saved {e:check_circle}"
    python3 scripts/emoji.py render --no-escape "<b>Alert</b> {e:alert_circle|⚠️}"
    python3 scripts/emoji.py render --format entities "Done {e:check_circle}"
    python3 scripts/emoji.py validate
"""

from __future__ import annotations

import argparse
import csv
import difflib
import html
import json
import re
import sys
from pathlib import Path

DEFAULT_MAP = Path(__file__).resolve().parent.parent / "references" / "icon_map.csv"
PLACEHOLDER_RE = re.compile(r"\{e:([a-zA-Z0-9_]+)(?:\|([^}]*))?\}")
NAME_RE = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")


def load_map(path: Path) -> tuple[dict[str, tuple[str, str]], dict[str, tuple[str, str]]]:
    """Load icon_map.csv and return (by_name, by_id) lookup tables.

    Each value is a (custom_emoji_id, fallback_emoji) tuple.
    """
    by_name: dict[str, tuple[str, str]] = {}
    by_id: dict[str, tuple[str, str]] = {}
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        required = {"id", "name", "fallback"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"{path} must contain columns {sorted(required)}, got {reader.fieldnames}"
            )
        for row in reader:
            emoji_id = row["id"].strip()
            name = row["name"].strip()
            fallback = (row.get("fallback") or "🔹").strip() or "🔹"
            if not emoji_id or not name:
                continue
            by_name[name] = (emoji_id, fallback)
            by_id[emoji_id] = (emoji_id, fallback)
    return by_name, by_id


def resolve_icon(
    key: str,
    override: str | None,
    by_name: dict[str, tuple[str, str]],
    by_id: dict[str, tuple[str, str]],
) -> tuple[str, str]:
    """Resolve an icon name or numeric ID to (custom_emoji_id, fallback)."""
    entry = by_name.get(key) or by_id.get(key)
    if entry is None:
        suggestions = difflib.get_close_matches(key, by_name.keys(), n=5, cutoff=0.5)
        hint = f" (did you mean: {', '.join(suggestions)}?)" if suggestions else ""
        raise KeyError(f"unknown icon '{key}'{hint}")
    emoji_id, default_fallback = entry
    fallback = override.strip() if override is not None and override.strip() else default_fallback
    return emoji_id, fallback


def utf16_len(text: str) -> int:
    """Return the length of text in UTF-16 code units (Telegram Bot API standard)."""
    return len(text.encode("utf-16-le")) // 2


def render_html(
    text: str,
    by_name: dict[str, tuple[str, str]],
    by_id: dict[str, tuple[str, str]],
    escape_text: bool = True,
) -> str:
    """Render placeholders into Telegram HTML <tg-emoji> tags."""
    out: list[str] = []
    pos = 0
    for m in PLACEHOLDER_RE.finditer(text):
        chunk = text[pos : m.start()]
        out.append(html.escape(chunk, quote=False) if escape_text else chunk)
        emoji_id, fallback = resolve_icon(m.group(1), m.group(2), by_name, by_id)
        out.append(
            f'<tg-emoji emoji-id="{emoji_id}">{html.escape(fallback, quote=False)}</tg-emoji>'
        )
        pos = m.end()
    tail = text[pos:]
    out.append(html.escape(tail, quote=False) if escape_text else tail)
    return "".join(out)


def render_entities(
    text: str,
    by_name: dict[str, tuple[str, str]],
    by_id: dict[str, tuple[str, str]],
) -> dict[str, object]:
    """Render placeholders into plain text and MessageEntity list with UTF-16 offsets."""
    plain: list[str] = []
    entities: list[dict[str, object]] = []
    pos = 0
    offset16 = 0

    def add_plain(chunk: str) -> None:
        nonlocal offset16
        plain.append(chunk)
        offset16 += utf16_len(chunk)

    for m in PLACEHOLDER_RE.finditer(text):
        add_plain(text[pos : m.start()])
        emoji_id, fallback = resolve_icon(m.group(1), m.group(2), by_name, by_id)
        length16 = utf16_len(fallback)
        entities.append(
            {
                "type": "custom_emoji",
                "offset": offset16,
                "length": length16,
                "custom_emoji_id": emoji_id,
            }
        )
        add_plain(fallback)
        pos = m.end()
    add_plain(text[pos:])
    return {"text": "".join(plain), "entities": entities}


def cmd_search(args: argparse.Namespace) -> int:
    by_name, _ = load_map(args.map)
    tokens = [t.lower() for t in args.query]
    matches: list[tuple[int, str, str, str]] = []

    for name, (emoji_id, fallback) in by_name.items():
        haystack = f"{name.lower()} {fallback} {emoji_id}"
        if all(tok in haystack for tok in tokens):
            # Rank exact name matches first, then prefix matches, then substring matches.
            joined = "_".join(tokens)
            if name == joined:
                rank = 0
            elif name.startswith(joined):
                rank = 1
            else:
                rank = 2
            matches.append((rank, name, fallback, emoji_id))

    matches.sort(key=lambda item: (item[0], item[1]))
    if not matches:
        # Fall back to fuzzy suggestions on the joined query.
        joined = "_".join(tokens)
        fuzzy = difflib.get_close_matches(joined, by_name.keys(), n=args.limit, cutoff=0.45)
        if fuzzy:
            print(f"No exact matches for '{' '.join(args.query)}'. Closest names:")
            for name in fuzzy:
                emoji_id, fallback = by_name[name]
                print(f"{name}\t{fallback}\t{emoji_id}")
            return 0
        print(f"No icons found matching '{' '.join(args.query)}'.", file=sys.stderr)
        return 1

    shown = matches[: args.limit]
    for _, name, fallback, emoji_id in shown:
        print(f"{name}\t{fallback}\t{emoji_id}")
    if len(matches) > args.limit:
        print(f"... ({len(matches) - args.limit} more; use --limit to see more)", file=sys.stderr)
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    by_name, by_id = load_map(args.map)
    if args.text is None or args.text == "-":
        text = sys.stdin.read()
        if text.endswith("\n"):
            text = text[:-1]
    else:
        text = args.text

    try:
        if args.format == "html":
            print(render_html(text, by_name, by_id, escape_text=not args.no_escape))
        else:
            print(json.dumps(render_entities(text, by_name, by_id), ensure_ascii=False, indent=2))
    except KeyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    errors: list[str] = []
    seen_ids: dict[str, int] = {}
    seen_names: dict[str, int] = {}
    row_count = 0

    with open(args.map, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        expected = ["id", "name", "fallback"]
        if reader.fieldnames != expected:
            errors.append(f"header mismatch: expected {expected}, got {reader.fieldnames}")
        for line_no, row in enumerate(reader, start=2):
            row_count += 1
            emoji_id = (row.get("id") or "").strip()
            name = (row.get("name") or "").strip()
            fallback = (row.get("fallback") or "").strip()

            if not emoji_id or not emoji_id.isdigit():
                errors.append(f"line {line_no}: invalid id '{emoji_id}'")
            elif emoji_id in seen_ids:
                errors.append(f"line {line_no}: duplicate id '{emoji_id}' (first at line {seen_ids[emoji_id]})")
            else:
                seen_ids[emoji_id] = line_no

            if not name or not NAME_RE.match(name):
                errors.append(f"line {line_no}: invalid snake_case name '{name}'")
            elif name in seen_names:
                errors.append(f"line {line_no}: duplicate name '{name}' (first at line {seen_names[name]})")
            else:
                seen_names[name] = line_no

            if not fallback:
                errors.append(f"line {line_no}: missing fallback for '{name}'")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s) across {row_count} rows.", file=sys.stderr)
        return 1

    print(f"OK: {row_count} icons validated ({args.map})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--map",
        type=Path,
        default=DEFAULT_MAP,
        help=f"path to icon_map.csv (default: {DEFAULT_MAP})",
    )

    ap = argparse.ArgumentParser(
        description="Search, validate, and render Telegram custom emoji.",
        parents=[common],
    )
    sub = ap.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", parents=[common], help="search icons by name, fallback, or ID")
    p_search.add_argument("query", nargs="+", help="search keyword(s), emoji, or ID")
    p_search.add_argument("--limit", type=int, default=20, help="max results to display (default: 20)")
    p_search.set_defaults(func=cmd_search)

    p_render = sub.add_parser("render", parents=[common], help="render {e:name} placeholders")
    p_render.add_argument("text", nargs="?", help="message text with {e:name} placeholders, or '-' for stdin")
    p_render.add_argument(
        "--format",
        choices=["html", "entities"],
        default="html",
        help="output format: html (default) or entities JSON",
    )
    p_render.add_argument(
        "--no-escape",
        action="store_true",
        help="preserve existing HTML tags in input text (HTML format only)",
    )
    p_render.set_defaults(func=cmd_render)

    p_val = sub.add_parser("validate", parents=[common], help="validate icon_map.csv integrity")
    p_val.set_defaults(func=cmd_validate)

    return ap


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
