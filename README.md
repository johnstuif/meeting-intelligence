# Meeting Intelligence

An automated meeting transcript processor that watches for transcript files, generates structured meeting minutes using AI, and creates organized Notion pages for easy review and future reference.

## Overview

This tool monitors a designated inbox folder for meeting transcript files (.txt or .md), processes them using OpenAI's GPT models to extract key insights, and automatically creates well-structured Notion pages in your database. Perfect for managers, executives, and anyone who needs to maintain organized meeting records.

## Features

- **🔍 Automatic File Watching**: Monitors an inbox folder for new transcript files
- **🤖 AI-Powered Analysis**: Uses OpenAI GPT models to generate structured meeting minutes
- **📊 Structured Output**: Organizes meetings into 8 key sections:
  1. Summary
  2. Key Discussion Points
  3. Decisions Made
  4. Action Items
  5. Coaching & Performance Signals
  6. Strategic or Organizational Signals
  7. Follow-ups & Open Questions
  8. Evidence for Annual Review
- **📝 Notion Integration**: Automatically creates pages in your Notion database
- **📅 Smart Date Parsing**: Extracts dates from filenames (format: `YYYY-MM-DD - Title.txt`)
- **🗂️ File Management**: Moves processed files to a separate folder to avoid reprocessing
- **💾 Transcript Archival**: Includes raw transcript in a collapsible toggle for reference

## Requirements

- Python 3.x
- OpenAI API key
- Notion API key and database ID
- Required packages: `openai`, `notion-client`, `watchdog`, `python-dotenv`

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd meeting-intelligence
```

2. Install dependencies:
```bash
pip install openai notion-client watchdog python-dotenv
```

3. Create a `.env` file with your configuration:
```env
OPENAI_API_KEY=your_openai_api_key
NOTION_API_KEY=your_notion_api_key
NOTION_DATABASE_ID=your_notion_database_id
INBOX_PATH=/path/to/inbox/folder
PROCESSED_PATH=/path/to/processed/folder
OPENAI_MODEL=gpt-4o-mini  # optional, defaults to gpt-4o-mini
```

## Notion Database Setup

Your Notion database should have the following properties:
- **Title** (Title property)
- **Date** (Date property) - optional, will be set if filename includes date

## Usage

1. Start the watcher:
```bash
python watcher.py
```

2. Drop transcript files into your inbox folder with the format:
   - `YYYY-MM-DD - Meeting Title.txt` (with date parsing)
   - `Meeting Title.txt` (without date)

3. The tool will automatically:
   - Detect the new file
   - Wait for the file to finish writing
   - Generate structured meeting minutes
   - Create a Notion page
   - Move the file to the processed folder

## File Naming Convention

For best results, name your transcript files using this format:
```
2026-02-15 - Weekly Team Sync.txt
2026-02-15 - 1-on-1 with John.md
```

This allows the tool to automatically set the Date property in Notion.

## Project Structure

- [watcher.py](watcher.py) - Main application with file watching and processing logic
- [test_notion.py](test_notion.py) - Simple test script to verify Notion API connectivity
- `.env` - Configuration file (not tracked in git)

## How It Works

1. **File Detection**: Uses `watchdog` library to monitor the inbox folder for new .txt or .md files
2. **Stability Check**: Waits for files to finish writing before processing
3. **AI Processing**: Sends transcript to OpenAI with a specialized prompt for meeting minute generation
4. **Notion Creation**: Creates a structured page with meeting minutes and raw transcript
5. **File Management**: Moves processed files to keep inbox clean

## Configuration Options

- `OPENAI_MODEL`: Choose your preferred OpenAI model (default: `gpt-4o-mini` for cost efficiency)
- `INBOX_PATH`: Folder to monitor for new transcripts
- `PROCESSED_PATH`: Where to move files after processing

## Notes

- Empty files are skipped and moved to processed folder
- Hidden files (starting with `.`) and temporary files (ending with `.tmp`) are ignored
- Duplicate filenames in the processed folder are handled by adding timestamps
- The tool runs continuously until stopped with Ctrl+C

You will need a local .env file. Example structure below:
```
OPENAI_API_KEY={key}
NOTION_API_KEY={key}
NOTION_DATABASE_ID={id}
INBOX_PATH={path}
PROCESSED_PATH={path}
```

## License

MIT
