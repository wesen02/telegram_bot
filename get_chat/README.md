# Telegram to JSONL Pipeline

This script provides a unified pipeline to extract messages from Telegram, clean them, and convert them to JSONL format for training language models.

## Features

- Extracts messages from a specific user containing specific text
- Includes reply-to messages for context
- Cleans and deduplicates message pairs
- Converts to JSONL format suitable for fine-tuning
- Saves intermediate JSON files for inspection

## Usage

### Basic Usage

```bash
python telegram_to_jsonl.py
```

### Custom Parameters

```python
import asyncio
from telegram_to_jsonl import TelegramToJSONL

async def custom_run():
    converter = TelegramToJSONL()

    result = await converter.run_pipeline(
        target_display_name="YourUserName",  # User display name
        search_text="your search term",       # Text to search for
        limit=5000,                          # Optional message limit
        output_jsonl="custom_output.jsonl",  # Custom output file
        intermediate_json="custom_data.json" # Custom intermediate file
    )

    print(result)

asyncio.run(custom_run())
```

### Environment Setup

Make sure you have a `.env.translator` file with:

```
API_ID=your_api_id
API_HASH=your_api_hash
GROUP_NAME=Your Telegram Group Name
```

## Output Files

1. **Intermediate JSON** (`{search_text}_messages_{user}.json`): Contains all extracted messages
2. **Final JSONL** (`{search_text}_messages_{user}.jsonl`): Training data in JSONL format

## Pipeline Flow

1. **Extract**: Gets messages from Telegram matching criteria
2. **Clean**: Removes duplicates and extracts relevant paragraphs
3. **Convert**: Formats for language model training

## Requirements

- Python 3.7+
- telethon
- python-dotenv

```bash
pip install telethon python-dotenv
```