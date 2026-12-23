---
name: telegram-custom-emoji
description: >-
  Search, select, and render Telegram custom emoji (399 named icons from
  references/icon_map.csv) into Bot API HTML (<tg-emoji>) or UTF-16
  MessageEntity JSON. Use whenever building Telegram bot messages, captions,
  notifications, status badges, menus, or code (aiogram, python-telegram-bot,
  grammY, Telegraf, raw Bot API) that need custom emoji, or when the user
  mentions "custom emoji", "tg-emoji", "custom_emoji_id", "emoji-id",
  "MessageEntity custom_emoji", or asks to add a Telegram icon to a message.
---

# Telegram Custom Emoji

Use this skill to look up and render Telegram custom emoji reliably in Bot API
messages. It pairs a curated 399-icon catalog (`references/icon_map.csv`) with a
zero-dependency CLI (`scripts/emoji.py`) that searches icons by semantic name
and outputs valid Telegram HTML or UTF-16 `MessageEntity` JSON.

Never guess a `custom_emoji_id` from memory and never compute UTF-16 entity
offsets by hand.

## Resources

- [`references/icon_map.csv`](./references/icon_map.csv) — 399 icons with columns
  `id,name,fallback` (unique numeric `custom_emoji_id`, unique `snake_case`
  semantic name, and default standard-emoji fallback).
- [`scripts/emoji.py`](./scripts/emoji.py) — CLI with `search`, `render`, and
  `validate` subcommands. Automatically loads `references/icon_map.csv` relative
  to the script (override with `--map`).

## Workflow

### 1. Find the right icon

Search by keyword, topic, or fallback emoji instead of reading the entire CSV:

```bash
python3 scripts/emoji.py search check
python3 scripts/emoji.py search lock filled
python3 scripts/emoji.py search 💎
```

Output columns are `name<TAB>fallback<TAB>id`. If multiple variants match
(e.g., `lock_closed`, `lock_outline`, `lock_star_filled`), pick the closest
visual style or confirm with the user when precision matters.

### 2. Compose text with placeholders

Insert `{e:<name>}` where each icon belongs. Append `|<emoji>` to override the
default fallback emoji:

- `{e:check_circle}` — uses the icon's default fallback (`✅`)
- `{e:alert_circle|⚠️}` — overrides the fallback to `⚠️`
- `{e:5774022692642492953}` — also accepts an exact `id` from the map

### 3. Render with `scripts/emoji.py`

Choose the output format that matches how the bot sends messages:

- **Plain text to Telegram HTML (default, recommended):**
  Escapes `<`, `>`, `&` in your text automatically. Send with `parse_mode="HTML"`.
  ```bash
  python3 scripts/emoji.py render "Order saved {e:check_circle}"
  ```
- **HTML message with existing tags (`<b>`, `<i>`, `<code>`, `<a>`, `<blockquote>`):**
  Pass `--no-escape` so your Telegram HTML tags are preserved while placeholders
  are expanded into `<tg-emoji>` tags. Ensure any user-supplied text inside the
  template is already HTML-escaped.
  ```bash
  python3 scripts/emoji.py render --no-escape "<b>Status:</b> {e:check_circle} Active"
  ```
- **Multiline text via stdin:**
  Pass `-` (or pipe directly) to avoid shell-quoting issues.
  ```bash
  python3 scripts/emoji.py render --no-escape - <<'EOF'
  <b>{e:sparkles_trio} Release Notes</b>
  {e:check_circle} Payment gateway connected
  {e:alert_circle|⚠️} Maintenance at 02:00 UTC
  EOF
  ```
- **Entities mode (`text` + `entities`, no `parse_mode`):**
  Use when sending raw text without a parse mode or merging with programmatic
  entities. Offsets and lengths are calculated in UTF-16 code units as required
  by the Telegram Bot API.
  ```bash
  python3 scripts/emoji.py render --format entities "Done {e:check_circle}"
  ```

### 4. Send and verify

- Send HTML output with `parse_mode="HTML"`.
- Send entities output with `text` and `entities` and **omit** `parse_mode`.
- If a custom icon renders as its fallback in Telegram, verify the ID with the
  Bot API `getCustomEmojiStickers` method and check that the bot/account is
  eligible to display custom emoji.

## Quick Category Index

Use `scripts/emoji.py search <keyword>` to inspect exact variants. Common
families in `references/icon_map.csv`:

| Category | Example icon names |
| :--- | :--- |
| **Status & Alerts** | `check_circle`, `close_circle`, `alert_circle`, `info_circle`, `help_circle`, `verified_badge_outline`, `badge_new` |
| **Actions & Navigation** | `search`, `settings_gear`, `sliders_bars`, `compose_edit`, `trash`, `copy_files`, `download`, `upload`, `reply`, `forward`, `logout_arrow` |
| **Links & Tags** | `link`, `link_broken`, `link_locked`, `link_add`, `tag`, `tag_filter`, `tag_zero_percent`, `hashtag_large`, `bookmark` |
| **Security & Access** | `lock_closed`, `lock_open`, `lock_star_filled`, `shield_check`, `shield_alert`, `shield_power`, `eye`, `eye_off`, `face_id` |
| **Chat & Community** | `chat_bubble_round`, `chats_outline`, `bot`, `bot_head`, `megaphone`, `bell`, `bell_slash`, `pin_outline` |
| **Users & Roles** | `user_outline`, `user_add`, `user_check`, `user_blocked`, `users_group`, `users_star`, `crown_filled` |
| **Finance, TON & Shop** | `wallet`, `ton_coin`, `ton_circle`, `ton_coin_stack`, `diamond_outline`, `dollar_circle`, `withdraw_cash`, `storefront_filled`, `price_tag_filled`, `auction_gavel` |
| **Analytics & Time** | `line_chart`, `bar_chart_square`, `calendar`, `clock`, `stopwatch`, `hourglass`, `speedometer` |
| **Files & Media** | `folder`, `folder_check`, `document`, `archive_box`, `photo`, `camera`, `video_camera`, `microphone`, `music_notes`, `play_circle` |
| **Premium, AI & Levels** | `premium_star`, `gift_star`, `gift_filled`, `ai_sparkles`, `sparkles_trio`, `lightning_sparkles`, `boost_badge`, `level_badge_1` .. `level_badge_90` |

## Rules & Constraints

1. **Always use `scripts/emoji.py` for rendering.** Python `len()` counts
   Unicode code points, whereas Telegram counts UTF-16 code units (for example,
   `😀` is 2 UTF-16 units and `⚠️` is 2 UTF-16 units). Manual offsets silently
   corrupt entities.
2. **Keep fallbacks as a single standard emoji.** Telegram requires the inner
   content of `<tg-emoji>` (or the text slice covered by a `custom_emoji`
   entity) to be a valid standard emoji—never plain words or empty strings.
3. **Do not double-escape HTML.** Default `render` escapes `<`, `>`, `&` in
   surrounding text. Use `--no-escape` only when intentionally passing valid
   Telegram HTML markup.
4. **Never rely on an icon as the sole carrier of meaning.** Custom emoji
   visibility depends on Telegram client support and bot/account eligibility;
   non-eligible viewers see the fallback emoji. Write messages that remain clear
   with fallbacks alone.
5. **Check Bot API support for non-text UI fields.** Inline keyboard buttons,
   polls, and other UI elements follow separate Bot API rules from message text
   and captions—verify current Bot API documentation before using custom emoji
   IDs outside message text/captions.
6. **In bot source code**, if the user wants reusable runtime rendering instead
   of pre-rendered strings, embed the verified `custom_emoji_id` and fallback
   from `references/icon_map.csv` (or load the CSV at startup) rather than
   hardcoding unverified IDs.

## Maintaining `references/icon_map.csv`

When adding or editing icons in `references/icon_map.csv`:

- Keep the exact header `id,name,fallback`.
- Use unique numeric `id` values and unique lowercase `snake_case` `name`
  values.
- Provide a single standard emoji in `fallback`.
- Run validation after every edit:
  ```bash
  python3 scripts/emoji.py validate
  ```
