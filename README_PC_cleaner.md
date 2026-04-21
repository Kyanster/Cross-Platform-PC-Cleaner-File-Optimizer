# PC cleaner

PC cleaner is a lightweight desktop cleanup tool built with Python and Tkinter. It keeps the workflow simple: scan first, review what was found, then clean up what you actually want gone.

## What it does

- Scans common cache/temp locations based on the operating system
- Analyzes the Downloads folder for installer and archive files
- Lets you select which Downloads files to send to the Recycle Bin / Trash
- Keeps a deleted-files log inside the app
- Uses a clean dark UI with a simple multi-page layout

## Sections in the app

### Cache Cleaner
Scans supported cache/temp locations and estimates how much space can be cleared before deleting anything.

### Downloads Cleaner
Looks through the Downloads folder for common installer and archive file types like `.zip`, `.rar`, `.exe`, `.msi`, `.pkg`, `.dmg`, and more.

### Recently Deleted Log
Shows files deleted through the Downloads Cleaner and lets you clear the app log whenever you want.

## Requirements

- Python 3.10+
- `send2trash`

Install dependency:

```bash
pip install send2trash
```

## How to run

```bash
python PC_cleaner.py
```

## Notes

- Cache cleaning support is built for Windows and macOS
- Downloads Cleaner sends selected files to the system trash instead of permanently deleting them
- The deleted log is stored in `deleted_files_log.json`
- Some cache files or folders may be skipped if they are currently in use or blocked by permissions

## Repo structure

```text
PC_cleaner.py
README.md
deleted_files_log.json
```

## Why this project is useful

This project is a good example of practical Python desktop development. It combines file system scanning, UI design, platform-aware behavior, and safer cleanup actions in one tool that is actually useful to run.
