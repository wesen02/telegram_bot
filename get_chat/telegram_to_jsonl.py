#!/usr/bin/env python3
"""
Unified script to extract Telegram messages, clean them, and convert to JSONL format
for training language models.

Flow:
1. Get messages from Telegram containing specific text from specific user
2. Clean and deduplicate the message pairs
3. Convert to JSONL format for training
"""

import os
import json
import re
import asyncio
from dotenv import load_dotenv
from telethon import TelegramClient


class TelegramToJSONL:
    def __init__(self, env_file='.env.translator'):
        """Initialize the converter with environment variables"""
        load_dotenv(env_file)

        # Telegram API credentials
        self.api_id = int(os.getenv("API_ID", "23466807"))
        self.api_hash = os.getenv("API_HASH", "fbe5a9adb04bc226acba26e1cb49207f")
        self.group_name = os.getenv("GROUP_NAME", "Neo（大剧本）翻译群")

        # Default parameters
        self.target_display_name = "N77"
        self.search_text = "co-creation"
        self.search_pattern = None  # Regex pattern for advanced searching
        self.search_numerical = False  # Flag to enable numerical pattern matching
        self.numerical_pattern = r"^\s*\d+\.\s*.*"     # number + dot + optional space + text
        self.message_limit = 10000

    async def find_user_by_display_name(self, client, group_name, display_name):
        """Find a user inside the group by display name (first + last name)"""
        group = await client.get_entity(group_name)

        async for member in client.iter_participants(group):
            full_name = " ".join(filter(None, [member.first_name, member.last_name]))
            if display_name.lower() in full_name.lower():
                return member

        return None

    async def get_messages_from_person_with_text(self, client, group_name, display_name,
                                                search_text, limit=None, search_numerical=False, search_pattern=None):
        """Get messages from a specific person containing search text OR numerical pattern OR regex pattern"""
        group = await client.get_entity(group_name)

        # Locate the target user
        target = await self.find_user_by_display_name(client, group_name, display_name)
        if not target:
            raise Exception(f"User '{display_name}' not found in the group")

        messages = []
        async for msg in client.iter_messages(group, limit=limit):
            if not msg.text:
                continue

            message_matches = False

            if search_numerical:
                # Only match messages with lines starting with number-dot
                for line in msg.text.split("\n"):
                    if re.match(self.numerical_pattern, line.strip()):
                        message_matches = True
                        break
            elif search_pattern:
                # Regex pattern search
                message_matches = bool(re.search(search_pattern, msg.text))
            else:
                # Standard keyword search
                message_matches = search_text.lower() in msg.text.lower()

            if msg.sender_id == target.id and message_matches:
                message_data = {'message': msg, 'reply_to': None}

                if msg.reply_to_msg_id:
                    try:
                        reply_message = await client.get_messages(group, ids=msg.reply_to_msg_id)
                        if reply_message:
                            message_data['reply_to'] = reply_message
                    except Exception as e:
                        print(f"Could not fetch reply message {msg.reply_to_msg_id}: {e}")

                messages.append(message_data)

        return messages


    def clean_and_deduplicate_messages(self, data, target_text, use_numerical=False, use_pattern=False):
        """
        Clean messages and extract:
        - multiple numerical pairs (1., 2., 3., ...)
        - OR single keyword-based pair (old behavior)
        - OR regex pattern-based pair
        """

        previous_pairs = set()
        clean_messages = []

        for msg in data.get("messages", []):
            if not msg.get("reply_to") or not msg["reply_to"].get("text"):
                continue

            english_lines = [line.strip() for line in msg["message"]["text"].split("\n") if line.strip()]
            chinese_lines = [line.strip() for line in msg["reply_to"]["text"].split("\n") if line.strip()]

            if use_numerical:
                # Extract every line that starts with number-dot
                for idx, line in enumerate(english_lines):
                    if re.match(self.numerical_pattern, line):
                        en_line = english_lines[idx]
                        cn_line = chinese_lines[idx] if idx < len(chinese_lines) else ""

                        pair_key = (en_line, cn_line)
                        if pair_key in previous_pairs:
                            continue

                        previous_pairs.add(pair_key)

                        clean_messages.append({
                            "message": {"text": en_line},
                            "reply_to": {"text": cn_line}
                        })

            elif use_pattern and target_text:
                # Regex pattern matching - use first matching line
                matched_index = None
                for i, line in enumerate(english_lines):
                    if re.search(target_text, line):
                        matched_index = i
                        break

                if matched_index is None:
                    continue

                en_line = english_lines[matched_index]
                cn_line = chinese_lines[matched_index] if matched_index < len(chinese_lines) else ""

                # Normalize the asterisks in the matched line
                fixed_line = re.sub(target_text, r"our\1", en_line, flags=re.IGNORECASE)

                pair_key = (fixed_line, cn_line)
                if pair_key in previous_pairs:
                    continue

                previous_pairs.add(pair_key)

                clean_messages.append({
                    "message": {"text": fixed_line},
                    "reply_to": {"text": cn_line}
                })

            else:
                # ORIGINAL keyword matching
                matched_index = None
                for i, line in enumerate(english_lines):
                    if target_text.lower() in line.lower():
                        matched_index = i
                        break

                if matched_index is None:
                    continue

                en_line = english_lines[matched_index]
                cn_line = chinese_lines[matched_index] if matched_index < len(chinese_lines) else ""

                pair_key = (en_line, cn_line)
                if pair_key in previous_pairs:
                    continue

                previous_pairs.add(pair_key)

                clean_messages.append({
                    "message": {"text": en_line},
                    "reply_to": {"text": cn_line}
                })

        return clean_messages


    def convert_to_jsonl(self, messages, output_jsonl_path):
        """Convert cleaned messages to JSONL format for training"""
        with open(output_jsonl_path, 'w', encoding='utf-8') as f:
            for msg_pair in messages:
                original_text = msg_pair['reply_to']['text']
                translated_text = msg_pair['message']['text']

                # Create JSONL format with messages array
                jsonl_entry = {
                    "messages": [
                        {"role": "user", "content": f"{original_text}"},
                        {"role": "assistant", "content": translated_text}
                    ]
                }

                # Write as a single line JSON
                f.write(json.dumps(jsonl_entry, ensure_ascii=False) + '\n')

    async def run_pipeline(self, target_display_name=None, search_text=None, limit=None,
                          output_jsonl=None, intermediate_json=None, search_numerical=None, search_pattern=None):
        """Run the complete pipeline from Telegram to JSONL"""

        # Use provided parameters or defaults
        target_display_name = target_display_name or self.target_display_name
        search_text = search_text or self.search_text
        search_pattern = search_pattern or self.search_pattern
        search_numerical = search_numerical if search_numerical is not None else self.search_numerical
        limit = limit or self.message_limit

        # Adjust output filenames for numerical or pattern search
        if search_numerical:
            output_jsonl = output_jsonl or f"numerical_messages_{target_display_name}.jsonl"
            intermediate_json = intermediate_json or f"numerical_messages_{target_display_name}.json"
            search_description = "numerical pattern"
        elif search_pattern:
            output_jsonl = output_jsonl or f"pattern_messages_{target_display_name}.jsonl"
            intermediate_json = intermediate_json or f"pattern_messages_{target_display_name}.json"
            search_description = f"pattern '{search_pattern}'"
        else:
            output_jsonl = output_jsonl or f"{search_text}_messages_{target_display_name}.jsonl"
            intermediate_json = intermediate_json or f"{search_text}_messages_{target_display_name}.json"
            search_description = f"'{search_text}'"

        print(f"🔍 Starting pipeline for user '{target_display_name}' searching for {search_description}")

        # Step 1: Get messages from Telegram
        print("📥 Step 1: Fetching messages from Telegram...")
        client = TelegramClient("history_session", self.api_id, self.api_hash)
        await client.start()

        try:
            messages = await self.get_messages_from_person_with_text(
                client, self.group_name, target_display_name, search_text, limit, search_numerical, search_pattern
            )

            print(f"✅ Found {len(messages)} messages")

            # Convert messages to JSON format
            json_messages = []
            for msg_data in messages:
                msg = msg_data['message']
                reply = msg_data['reply_to']

                if not reply:
                    continue  # Skip messages without reply

                message_obj = {
                    "message": {
                        "date": msg.date.isoformat(),
                        "text": msg.text,
                        "sender_id": msg.sender_id,
                        "id": msg.id
                    },
                    "reply_to": {
                        "date": reply.date.isoformat(),
                        "text": reply.text,
                        "sender_id": reply.sender_id,
                        "id": reply.id
                    }
                }

                json_messages.append(message_obj)

            # Save intermediate JSON
            data = {
                "search_info": {
                    "target_display_name": target_display_name,
                    "search_text": search_text,
                    "search_numerical": search_numerical,
                    "total_messages": len(json_messages)
                },
                "messages": json_messages
            }

            with open(intermediate_json, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            print(f"💾 Saved intermediate data to {intermediate_json}")

        finally:
            await client.disconnect()

        # Step 2: Clean and deduplicate messages
        print("🧹 Step 2: Cleaning and deduplicating messages...")
        clean_messages = self.clean_and_deduplicate_messages(
            data,
            search_text,
            use_numerical=search_numerical,
            use_pattern=bool(search_pattern)
        )
        print(f"✅ Cleaned to {len(clean_messages)} unique message pairs")

        # Update data with cleaned messages
        data["messages"] = clean_messages
        data["search_info"]["unique_messages"] = len(clean_messages)

        # Save cleaned intermediate JSON
        with open(intermediate_json, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Step 3: Convert to JSONL
        print("📄 Step 3: Converting to JSONL format...")
        self.convert_to_jsonl(clean_messages, output_jsonl)

        print(f"🎉 Pipeline completed!")
        print(f"📊 Final output: {len(clean_messages)} training pairs saved to {output_jsonl}")

        return {
            "original_messages": len(messages),
            "unique_pairs": len(clean_messages),
            "output_file": output_jsonl,
            "intermediate_file": intermediate_json
        }


async def main():
    """Main function with command line usage"""
    converter = TelegramToJSONL()

    # You can customize these parameters
    target_display_name = "N77"       # Target user display name
    search_pattern = r"\bour(\s+\*{2,}\s+Prosperity Group)"  # Regex pattern to match
    search_text = "market conditions"      # Pattern becomes search_text for cleaning
    search_numerical = False           # Use numerical pattern matching instead of text search
    limit = 1000000                     # Message limit (None for all)

    # Run the complete pipeline
    result = await converter.run_pipeline(
        target_display_name=target_display_name,
        search_text=search_text,
        limit=limit,
        search_numerical=search_numerical,
        search_pattern=""
    )

    print(f"\n📈 Summary:")
    print(f"   - Original messages found: {result['original_messages']}")
    print(f"   - Unique training pairs: {result['unique_pairs']}")
    print(f"   - Training data saved to: {result['output_file']}")


if __name__ == "__main__":
    asyncio.run(main())