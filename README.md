# Yi-er Desktop Pet

Yi-er Desktop Pet is a Python and PySide6 desktop companion designed for study support. It stays on the desktop as a small transparent pet, provides a hover radial menu, tracks study sessions, manages daily tasks, sends healthy reminders, and supports local or AI-powered chat.

Currently, only the Chinese version is available. In the future, an English version may be added. Please support me :D

## Features

- Transparent frameless desktop pet window.
- Drag-and-drop positioning.
- Hover radial menu with five actions.
- Study start/stop timer with personality-based feedback.
- Daily task panel with add, complete, skip, reminder, and carry-over behavior.
- Reminder system for water, movement breaks, sleep time, and inactivity.
- Small floating chat panel with left/right message bubbles and timestamps.
- Local keyword replies when no AI key is configured.
- Gemini-first AI chat support, with optional OpenAI fallback.

## Requirements

- Windows
- Python 3.10 or newer
- PySide6

Install dependencies:

```powershell
pip install -r requirements.txt
```

## Run

```powershell
python main_qt.py
```

To exit, hover over Yi-er and click the bed/exit icon in the radial menu. Pressing `Esc` also exits the application. The exit flow closes all floating panels, stops timers, and ends the Python process.

## Menu

- Book: start or stop a study session.
- Checklist: open the daily task panel.
- Chat bubble: open the chat panel.
- Gear: open settings.
- Bed: exit the program.

## AI Setup

AI keys are optional. 

The app reads keys in this order:

1. `GEMINI_API_KEY` environment variable.
2. `config/gemini_key.txt`
3. `OPENAI_API_KEY` environment variable.
4. `config/openai_key.txt`
5. If no key is available, local keyword replies are used.

Recommended Gemini setup:

1. Open the `config` folder.
2. Create `gemini_key.txt`.
3. Paste the Gemini API key into the file.
4. Keep only the key itself in the file. Do not add quotes or notes!!!

Example files are provided:

- `config/gemini_key.example.txt`
- `config/openai_key.example.txt`

## Project Structure

```text
Yi-er Desktop Pet/
  main_qt.py                 Application entry point
  requirements.txt           Python dependencies
  README.md                  Project documentation
  assets/
    pet/                     Character state images
    icons/                   Radial menu icons
  config/
    lines.json               Chinese personality dialogue
    settings.json            User settings
    tasks.json               Current task data
    task_history.json        Archived task data
    chat_history.json        Chat history
    *.example.txt            API key examples
  src/
    qt_app.py                QApplication setup
    constants.py             Shared paths, colors, settings, prompts
    windows.py               Windows-specific transparent-window helper
    ai.py                    Gemini/OpenAI worker
    widgets.py               Reusable custom Qt widgets
    chat_panel.py            Floating chat panel
    task_window.py           Floating daily task panel
    settings_window.py       Floating settings panel
    pet_window.py            Main pet window, state changes, reminders
```

## Notes for Reviewers

- The UI strings and pet dialogue are Chinese by design.
- AI is limited to chat replies only. 
- The app can run without AI credentials by falling back to local keyword replies.
