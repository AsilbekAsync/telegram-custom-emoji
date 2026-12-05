#!/usr/bin/env python3
"""Build Telegram custom emoji markup from {e:NUMBER} placeholders.

Placeholder syntax in your text:
    {e:12}          -> icon number 12 with the default fallback emoji from the map
    {e:12|⚡}       -> icon number 12 with an explicit fallback emoji

Two output formats:
    html      -> <tg-emoji emoji-id="...">fallback</tg-emoji>  (use parse_mode="HTML")
    entities  -> plain text + MessageEntity list (use with text/entities, no parse_mode)

Entity offsets and lengths are in UTF-16 code units, as the Telegram Bot API requires.
Do not compute them by hand; this script does it.

Usage:
    python3 emoji.py --map references/icon_map.csv --format html "Done {e:47}"
    python3 emoji.py --map references/icon_map.csv --format entities "Done {e:47}"
"""
import argparse
import csv
import html
import json
import re
import sys

PLACEHOLDER = re.compile(r"\{e:(\d+)(?:\|([^}]*))?\}")


def load_map(path):
    """Return {icon_number: (custom_emoji_id, fallback_emoji)}."""
    icons = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            icons[row["icon_number"].strip()] = (
                row["custom_emoji_id"].strip(),
                (row.get("fallback_emoji") or "🔹").strip() or "🔹",
            )
    return icons


def _resolve(icons, number, override):
    if number not in icons:
        raise KeyError(f"icon number {number} is not in the map")
    emoji_id, default_fallback = icons[number]
    return emoji_id, (override if override else default_fallback)


def render_html(text, icons):
    out, pos = [], 0
    for m in PLACEHOLDER.finditer(text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        emoji_id, fallback = _resolve(icons, m.group(1), m.group(2))
        out.append(f'<tg-emoji emoji-id="{emoji_id}">{html.escape(fallback, quote=False)}</tg-emoji>')
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def render_entities(text, icons):
    plain, entities, pos, offset16 = [], [], 0, 0

    def add_plain(chunk):
        nonlocal offset16
        plain.append(chunk)
        offset16 += len(chunk.encode("utf-16-le")) // 2

    for m in PLACEHOLDER.finditer(text):
        add_plain(text[pos:m.start()])
        emoji_id, fallback = _resolve(icons, m.group(1), m.group(2))
        length16 = len(fallback.encode("utf-16-le")) // 2
        entities.append({
            "type": "custom_emoji",
            "offset": offset16,
            "length": length16,
            "custom_emoji_id": emoji_id,
        })
        add_plain(fallback)
        pos = m.end()
    add_plain(text[pos:])
    return {"text": "".join(plain), "entities": entities}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("--map", required=True, help="path to icon_map.csv")
    ap.add_argument("--format", choices=["html", "entities"], default="html")
    args = ap.parse_args()

    icons = load_map(args.map)
    try:
        if args.format == "html":
            print(render_html(args.text, icons))
        else:
            print(json.dumps(render_entities(args.text, icons), ensure_ascii=False, indent=2))
    except KeyError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
