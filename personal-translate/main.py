#!/usr/bin/env python3
import os
import re
import asyncio
from telethon import TelegramClient, events
from openai import OpenAI

import html
import re

def convert_markdown_stars_to_html(text: str) -> str:
    """
    Convert **bold** to **<b>bold</b>** while escaping HTML.
    Keeps literal ** in the output.
    """

    # First escape HTML so '<' and '&' do not break Telegram HTML mode
    safe = html.escape(text)

    # Convert **text** into **<b>text</b>**
    safe = re.sub(r'\*\*(.+?)\*\*', r'**<b>\1</b>**', safe)

    return safe

# ==========================
# Telegram Configuration
# ==========================
api_id = int(os.getenv("TELEGRAM_API_ID", "27575996"))
api_hash = os.getenv("TELEGRAM_API_HASH", "1142ea463d8d001967a2e907812bc9c5")
group_name = os.getenv("TELEGRAM_GROUP_NAME", "Neo（大剧本）翻译群")  # title or chat-id string

# ==========================
# OpenAI Configuration
# ==========================
openai_client = OpenAI(api_key="")
# MODEL_NAME = os.getenv("OPENAI_MODEL_NAME", "ft:gpt-4.1-2025-04-14:personal:numerical-translator:Ceg1fdr7")
# MODEL_NAME = os.getenv("OPENAI_MODEL_NAME", "ft:gpt-4.1-2025-04-14:personal:crypto-translation-20251124:CfN2COPU")
MODEL_NAME = os.getenv("OPENAI_MODEL_NAME", "ft:gpt-4.1-2025-04-14:personal:our-prosperity-group:CfkTIRKr:ckpt-step-184")

# ==========================
# Utilities
# ==========================
CN_REGEX = re.compile(r"[\u4e00-\u9fff]")

def contains_chinese(text: str) -> bool:
    return bool(CN_REGEX.search(text or ""))

def paragraph_check(text: str) -> bool:
    if len(text.split('\n\n')) >= 3:
        return True
    
import re

def text_cleanup(translated: str) -> str:
    # 1. Replace ", and" → " and"
    translated = translated.replace(", and", " and")

    # 2. Replace 【 】 → [ ]
    translated = translated.replace("【", "[").replace("】", "]")

    # 3. Remove "the " before Athena (case-insensitive)
    translated = re.sub(r"\bthe\s+Athena\b", "Athena", translated, flags=re.IGNORECASE)

    cleaned_lines = []
    for line in translated.split("\n"):
        stripped = line.rstrip()

        # --- Rule 1: leading solid bullet → middle dot ---
        if stripped.startswith("•"):
            stripped = "·" + stripped[1:]

        # --- Rule 2: ensure spacing after leading middle dot ---
        if stripped.startswith("·"):
            content = stripped[1:].strip()
            stripped = f"· {content}"

        # --- Rule 3: remove trailing solid bullet ---
        stripped = re.sub(r"•\s*$", "", stripped)

        cleaned_lines.append(stripped)

    return "\n".join(cleaned_lines)

SYSTEM_PROMPT = """Use the premium Prosperity Group translation style you have been trained on.  
Output must follow the signature tone of Athena System announcements:  
· authoritative financial insight
· identity-building encouragement
· clarity, smooth rhythm, and professional diction
Translate with precision while preserving emotional elevation, structural flow, and VIP-level messaging.
"""

async def translate_text_with_model(text: str) -> str | None:
    """Translate only if Chinese detected; return bilingual text or None."""
    try:
        if not contains_chinese(text):
            return None

        # Split text into paragraphs for better processing
        paragraphs = text.split("\n")
        output_paragraphs = []

        for paragraph in paragraphs:
            # If the line is empty, keep it empty
            if paragraph.strip() == "":
                output_paragraphs.append("")
                continue

            resp = openai_client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": paragraph},
                ],
                temperature=0,
            )

            translated = (resp.choices[0].message.content or "").strip()

            translated = text_cleanup(translated)

            output_paragraphs.append(translated)

        # Join back into one final text
        final_text = "\n".join(output_paragraphs)
        print(final_text)
        return final_text

    except Exception as e:
        return f"翻译错误: {e}"

# ==========================
# Telegram Client Setup
# ==========================
client = TelegramClient('bot_session', api_id, api_hash, connection_retries=None)


@client.on(events.NewMessage)
async def handle_new_message(event: events.NewMessage.Event):
    """Process ALL human messages — including your own — but not bot's own replies."""
    if not event.message or not event.message.message:
        return

    message_text = event.message.message.strip()
    if not message_text:
        return

    # skip BOT messages to avoid infinite loops
    if event.is_reply and event.message.from_id == (await client.get_me()).id:
        return

    # only inside the target group
    chat = await event.get_chat()
    if hasattr(chat, "title") and chat.title == group_name:
        pass
    else:
        return

    # Logging
    sender = await event.get_sender()
    sender_name = getattr(sender, "first_name", "") or getattr(sender, "username", "Unknown")
    print(f"[MSG] From: {sender_name}")
    print(f"[MSG] Text: {message_text}")

    if not paragraph_check(message_text):
        print("[SKIP] Not enough paragraphs")
        return

    # Show typing
    async with event.client.action(event.chat, 'typing'):
        await asyncio.sleep(0.3)
        translated_result = await translate_text_with_model(message_text)

    if translated_result:
        formatted = convert_markdown_stars_to_html(translated_result)
        await event.reply(formatted, parse_mode="html")

        print("[OK] Translation sent")
    else:
        print("[SKIP] Non-Chinese message")

async def main():
    print("Starting Telegram bot...")
    await client.start()
    me = await client.get_me()
    print(f"Logged in as: {me.first_name} ({me.id})")
    print("Bot is listening...")
    await client.run_until_disconnected()

if __name__ == "__main__":
    while True:
        try:
            print("Starting Telegram bot...")
            asyncio.run(main())
        except (ConnectionError, OSError) as e:
            print(f"[WARN] Connection lost: {e}")
            print("[INFO] Reconnecting in 5 seconds...")
            import time
            time.sleep(5)
            continue
        except KeyboardInterrupt:
            print("Shutting down…")
            break
        except Exception as e:
            print(f"[ERROR] Unexpected error: {e}")
            print("[INFO] Restarting in 5 seconds...")
            import time
            time.sleep(5)
            continue
