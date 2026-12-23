# telegram-custom-emoji

Agent skill for searching and rendering Telegram custom emoji in Bot API messages.

## Structure

- [`SKILL.md`](./SKILL.md) — Agent instructions, workflow, category index, and Bot API rules.
- [`references/icon_map.csv`](./references/icon_map.csv) — 399 named Telegram custom icons (`id,name,fallback`).
- [`scripts/emoji.py`](./scripts/emoji.py) — Zero-dependency Python CLI to `search`, `render` (`html` / `entities` with UTF-16 offsets), and `validate` the icon map.

## Quick Usage

```bash
# Search icons
python3 scripts/emoji.py search check

# Render plain text to Telegram HTML
python3 scripts/emoji.py render "Saved {e:check_circle}"

# Render with existing Telegram HTML tags
python3 scripts/emoji.py render --no-escape "<b>Alert:</b> {e:alert_circle|⚠️} Server busy"

# Render to plain text + UTF-16 MessageEntity JSON
python3 scripts/emoji.py render --format entities "Done {e:check_circle}"

# Validate references/icon_map.csv
python3 scripts/emoji.py validate
```
