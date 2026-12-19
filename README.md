# Eva

[![Eva, a headset-wearing kitten companion for Windows](docs/media/eva.png)](docs/media/eva-demo.mp4)

**[Watch the 22-second demo](https://github.com/Sasmxtha/EVA/raw/refs/heads/main/docs/media/eva-demo.mp4)** · [Install](#install-on-windows) · [Commands](#try-a-command) · [Privacy](#privacy-and-permissions)

Eva lives on your Windows desktop. Double-click her to jot down a note or start a timer, or press **Ctrl + Space** and ask her to remind you about something. She can read answers aloud, nudge you to take breaks, and pause a supported YouTube video during focus time.

The kitten, notes, timers and built-in commands work without an AI account. Voice input uses a local Whisper model after its first download.

## Install on Windows

Use Windows 10 or 11, Git and **64-bit Python 3.11**. Run these commands in PowerShell.

```powershell
git clone https://github.com/Sasmxtha/EVA.git
cd EVA
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Only the kitten appears at launch. Open **Settings** from her right-click menu to change the keyboard shortcut, enable sign-in launch, or adjust voice and reminder preferences. Run one copy at a time.

## Meet your desktop companion

![Eva running across the desktop](docs/media/running.gif)

| Gesture | What happens |
| --- | --- |
| Drag Eva | Move her to a new spot, including another monitor. |
| Double-click | Open the Word notebook, timer and stopwatch panel. |
| Right-click → Stay here | Keep her in place while she works, sleeps or grooms. |
| Right-click → Kitty activities | Preview an animation or rest reminder. |
| Ctrl + Space | Toggle the command bar. During hide-and-seek, the first press recalls Eva. |
| Enter or Ctrl + Enter | Submit the command. Escape clears the field. |
| × on the command bar | Hide the bar and keep Eva running. |
| Right-click → Exit Eva | Quit the application. |

Eva alternates roughly a minute of quiet sitting with a shuffled activity. Her target mix is 50% sitting and grooming, 20% laptop time, 10% naps, 15% sipping juice and 5% hide-and-seek. She returns after a minute in the hole. She changes locations every 2–5 minutes when free to roam. Reminders, focus sessions, visible clocks and manual controls can interrupt the routine.

## Try a command

![Eva showing a focus countdown](docs/media/focus.png)

| Type or say | Result |
| --- | --- |
| `What time is it?` | Hear the local time. Dates and simple arithmetic also work. |
| `Focus for 25 minutes` | Start a focus session with a countdown beside Eva. |
| `Timer for 10 minutes` | Start a countdown. Try `pause timer`, `resume timer` or `cancel timer`. |
| `Start stopwatch` | Count up. `Set a timer` without a duration also starts the stopwatch. |
| `Remind me to stretch in 20 minutes` | Schedule a pop-up with a five-minute snooze option. |
| `Remind me to call Jo at 5 PM` | Use the next occurrence of that local time. |
| `Show timers` | See the schedule. `Cancel reminder` removes the next reminder. |
| `Note buy milk` | Save a timestamped Word entry and a separate text note. |
| `Open Notepad` | Launch a supported app. Paint and Calculator are also supported. |
| `Open YouTube` or `Search lunar eclipse` | Open the default browser. |
| `Screenshot` | Save a local PNG of the primary monitor. |
| `Help` | Show more examples. |

### Notes and time

![Quick note editor with Word controls, timer and stopwatch](docs/media/notebook.png)

Choose **Save to Word** or press **Ctrl + Enter** in the note editor. **Open notebook** opens the document with your default Word-compatible app. If the file is locked, close Word and retry. Save drafts before exiting. The notebook is created on first save.

Eva supports one timer and one focus session alongside multiple reminders. Saved schedules reload when Eva starts. The stopwatch resets on exit. Eva cannot wake a sleeping laptop or notify you while closed.

### Breaks and YouTube

Reminders appear in a translucent blue cloud that follows Eva when you drag her. Choose **Snooze 5 min** or **Got it** on a water reminder. Water reminders default to 30 minutes and rest reminders to 45 minutes. Change them independently in Settings.

![Eva's water reminder with snooze and dismiss controls](docs/media/reminder-cloud.png)

YouTube breaks are enabled by default. Every 15 seconds Eva checks for a foreground YouTube video and tries to match its title and browser to a single Windows media session. Eva requests a pause after about 30 minutes of accumulated viewing or during focus mode. Browser support varies. If a safe match is unavailable, she may show a reminder instead. **Close YouTube tab** is optional and sends Ctrl + W after rechecking the active target. Closing the last tab can close that browser window. Disable **YouTube breaks** to stop checking.

## Voice and optional AI

Click the microphone to record. Click again or pause to finish. The first transcription downloads the selected faster-whisper model from Hugging Face. Try `tiny` on slower laptops. Audio stays in memory. Some local questions and timer commands run immediately. Review other transcripts before pressing Enter. Windows SAPI provides spoken replies. The stop square interrupts speech.

For general questions and additional command interpretation, copy the template once.

```powershell
Copy-Item .env.example .env -NoClobber
```

Set `ELARA_AI_API_KEY`, `ELARA_AI_BASE_URL` and `ELARA_AI_MODEL` in the private `.env` file. Use a trusted OpenAI-compatible endpoint supporting chat completions with strict JSON schemas. Restart Eva and select **OpenAI compatible** in Settings. Use a vision-capable model for screen descriptions. The `ELARA_` variable prefix and local folder name are retained for compatibility.

## Privacy and permissions

- **Cloud access is off by default.** Eva asks before sending an unrecognized command to the configured provider. Web searches and websites still use the network.
- **Screen sharing is off by default.** Screen descriptions require permission in Settings and confirmation for each upload. Close private windows first. YouTube detection does not take screenshots or retain video titles.
- **Local storage** is under `%LOCALAPPDATA%\Elara`. The notebook is `Elara Notes.docx`. Notes, screenshots and saved schedules are separate from command history. Optional SQLite history stores full commands and responses in plain text. Clear it from the history window while persistence is enabled.
- **Desktop control** uses predefined actions. After confirming keyboard or mouse input, switch to the intended window within three seconds. Input follows focus. Avoid terminals and password fields. Stop cannot undo an action already sent.
- **File commands** work inside the application's `Files` folder with simple names and optional `.txt` or `.md` extensions. Overwriting requires confirmation. Never put secrets in notes or commands.

## Test and build

Run the tests from a PowerShell session in the repository. The test suite uses simulated media sessions, microphone input and app launches.

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest discover -s tests
Remove-Item Env:QT_QPA_PLATFORM
.\build.ps1
.\dist\Eva\Eva.exe
```

Keep the entire `dist\Eva` directory together. The PyInstaller build is unsigned. For a packaged app, put any private `.env` file beside the executable. Do not commit it.

## Code map

| Directory | Purpose |
| --- | --- |
| [ui](ui) and [art](art) | PySide6 windows, animation timing and transparent sprites |
| [companion](companion) | Timers, reminders and Windows media sessions |
| [ai](ai) and [safety](safety) | Local answers, optional provider, schemas and action checks |
| [computer](computer) and [voice](voice) | Desktop actions, screen capture, transcription and speech |
| [storage](storage) and [config](config) | Word notebook, history and preferences |
| [tests](tests) | Unit and integration tests |
