---
name: telegram-custom-emoji
description: Use this skill whenever an agent needs to show Telegram custom emoji (animated/icon emoji from the TgAndroidIcons set) in bot messages, or to map a readable icon name or number to a custom_emoji_id. Trigger on phrases like "custom emoji", "tg-emoji", "emoji-id", "custom_emoji_id", "icon in Telegram message", "Telegram icon", "TgAndroidIcons", "MessageEntity custom_emoji", or any request to put a Telegram icon next to a status, heading, button label or list item. Also use it when a bot needs to build HTML or entities with custom emoji offsets, even if the user only says "use the star icon in my bot message".
---

# Telegram custom emoji

Use this skill to put Telegram custom emoji into bot messages. The skill has a lookup table of 515 icons (number -> custom_emoji_id) and a helper script that builds correct markup. Do not hand-write `emoji-id` values or UTF-16 offsets, because a wrong ID shows nothing and a wrong offset breaks the entity.

## Files

- `references/icon_map.csv`: columns `icon_number, custom_emoji_id, fallback_emoji, description_en`. `description_en` describes each icon, based on the icon sheet. Some descriptions are approximate for visually similar icons (for example the star variants 2–8, timer and clock variants, and tag variants), so confirm with the user when precision matters.
- `scripts/emoji.py`: converts `{e:NUMBER}` placeholders into Telegram markup.

## Workflow

1. **Pick the icon.** Find the icon by its `description_en`. If several icons fit, or the match is unclear, ask the user which one they mean. Never guess a number from memory.
2. **Write the text with placeholders.** Put `{e:NUMBER}` where the icon goes. Add `|X` to override the fallback emoji, e.g. `{e:47|✅}`.
3. **Render it:**
   - HTML mode (recommended for bots): `python3 scripts/emoji.py --map references/icon_map.csv --format html "Saved {e:47}"`
     Send with `parse_mode="HTML"`.
   - Entities mode (when the message must contain raw text, or when you are combining with other entities): `python3 scripts/emoji.py --map references/icon_map.csv --format entities "Saved {e:47}"`
     Send `text` and `entities` together and do not set `parse_mode`.
4. **Send and check.** Confirm the message in a Telegram client. If the icon does not appear, the fallback shows instead. Check the ID with the Bot API `getCustomEmojiStickers` method before you assume the ID is wrong.

## Rules

- Use the script for every rendered message. Its offsets are in UTF-16 units, which is what Telegram counts. Python string indexes are not, so emoji such as 😀 would otherwise shift the offsets.
- In HTML mode, the script escapes `<`, `>` and `&` in your text. Do not add your own escaping on top, and do not mix raw HTML tags with placeholders unless you have checked the output.
- Always leave a sensible fallback emoji. Some viewers may not see the custom icon, and then they see the fallback.
- Use custom emoji for decoration and status markers, not as the only carrier of meaning. A line that reads only as "🔹 Done" with no icon is still understandable.
- Before using custom emoji in inline keyboard buttons or other UI elements, check the current Bot API documentation. Support differs from plain message text.
- Do not claim that every viewer sees the custom icon. Access to custom emoji depends on the Telegram account and the sticker set.

## Example

Input text:

```
Ro'yxat saqlandi {e:47}
Diqqat: {e:169|⚠️} server band
```

HTML output:

```html
Ro'yxat saqlandi <tg-emoji emoji-id="5825794181183836432">🔹</tg-emoji>
Diqqat: <tg-emoji emoji-id="5881702736843511327">⚠️</tg-emoji> server band
```

Send with `parse_mode="HTML"`.

## Updating the map

When the user confirms the meaning of an icon, fill its `description_en` in `references/icon_map.csv`. Keep the `icon_number` and `custom_emoji_id` columns unchanged. If a mapping is wrong, correct it there and tell the user which row changed.
