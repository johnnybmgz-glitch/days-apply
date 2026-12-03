# Days Apply

**A desktop app that turns one master CV into a targeted CV and cover letter for every job posting, and keeps track of every application you send.**

![How Days Apply works](docs/how_it_works.png)

Applying for jobs means rewriting the same CV and letter again and again. Days Apply keeps your full CV in one place, reads a posting, and drafts a CV summary and a cover letter aimed at that exact role, using only facts that are already in your CV. You read and edit everything before it goes anywhere. Nothing is ever submitted automatically.

The app runs entirely on your own computer. Your CV, your applications and your keys stay in two local files next to the program.

## Animated walkthrough

![Animated walkthrough of how Days Apply prepares an application](docs/how_it_works_animated.gif)

The animation follows one application from start to finish: the master CV, the three ways a posting comes in (including how inbox emails are scored), the request built on your computer, the AI provider, the four JSON fields it must return, the PDFs and the tracker. Scores, model names and file names are taken from `app.py` itself; the CV, company and emails are fictional demo data. A full HD version is in [`docs/how_it_works_animated.mp4`](docs/how_it_works_animated.mp4).

It is drawn by [`docs/make_animated_flowchart.py`](docs/make_animated_flowchart.py) with [Manim](https://www.manim.community/). To render it yourself from the repository root:

```
pip install -r requirements.txt manim
manim -qh docs/make_animated_flowchart.py DaysApplyFlow
```

## What it does

* **Targeted documents.** For each posting it lists the key requirements, writes a short targeted CV profile with matching strengths, and writes a complete cover letter addressed to that company and role. A strict rule in the prompt forbids inventing any experience, title, date or degree.
* **Three ways to bring in a posting.** Paste the text, click **Fetch** on a link (the app reads the page for you on most job sites), or let it **scan your inbox** for job alerts from the last 14 days.
* **Split screen.** Job sites open inside the same window, next to the app, so you browse on one side and paste on the other.
* **Send by email.** When a posting gives an application address, the CV and letter are attached as PDF and sent from your own email account, after you review the message.
* **Tracker and statistics.** Every sent application moves to the tracker, where you set its status (Sent, Interview, Rejected, Offer received, Pending) and see at a glance how many you sent, how many received a reply and how many led to an interview, plus your activity over the last two weeks.
* **Networking contacts.** A separate tab prepares a short email with your master CV for people who hire or recommend, outside a specific posting.
* **Free or paid AI.** Works with Google Gemini (free tier, no card) or Anthropic Claude (paid, data not used for training). You choose in Settings.

![Split screen: the app on the left, a job site on the right](docs/split_screen.png)

## Screens

**Generate.** Detected requirements, targeted CV and cover letter, ready to edit, copy, download as PDF or send.

![Generated CV and cover letter for a posting](docs/generate.png)

**Tracker.** Totals, email and manual pipelines, responses received and a breakdown by status and by day.

![Tracker statistics](docs/tracker.png)

**Settings.** Choice of AI provider and the email account used for scanning and sending, each with step by step instructions.

![Settings tab](docs/settings.png)

*All names, companies and documents in these screenshots are fictional demo data.*

## Getting started

### Option 1: build the Windows app (no terminal needed)

1. Install [Python 3.9 or newer](https://www.python.org/downloads/). During the install, tick **Add python.exe to PATH**.
2. Download this repository (**Code**, then **Download ZIP**) and extract it fully.
3. Double click **`build_exe.bat`**. It installs what it needs and builds the app. This takes a few minutes and only happens once.
4. Open the new `dist` folder. Use `DaysApply\DaysApply.exe` yourself, and send `DaysApply.zip` to anyone else who wants the app.

### Option 2: run from the source code

```
pip install -r requirements.txt
python app.py
```

This opens the same desktop window (PySide6). If PySide6 is missing, the app opens in your web browser instead. Any change to `app.py` or `static/index.html` shows up the next time you start it.

## First setup inside the app

**AI key (required).** In the **Settings** tab:

* **Gemini (default, free):** sign in at [aistudio.google.com](https://aistudio.google.com), click **Get API key**, then **Create API key**, and paste it in Settings. No credit card needed. On this free tier Google may use the exchanges to improve its models.
* **Anthropic (optional, paid):** create a key at [console.anthropic.com](https://console.anthropic.com). About one cent per generation, and the data is not used for training.

**Email account (optional, for scanning and sending).** For Gmail:

1. Turn on 2-Step Verification at [myaccount.google.com/security](https://myaccount.google.com/security).
2. Create an app password at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords). This is a separate 16 character code you can revoke at any time, not your real Google password.
3. Paste your address and that app password in Settings, and check that IMAP is enabled in Gmail.

Outlook and Hotmail work the same way with an app password from [account.live.com/proofs/AppPassword](https://account.live.com/proofs/AppPassword). For other providers, also fill in the IMAP server under the advanced option in Settings.

Before your first real application by email, send one to yourself to check that the PDFs arrive as expected.

## Your data and privacy

Two files are created next to the app the first time it runs:

| File | Contents |
|---|---|
| `data.json` | Master CV, reference letter, signature, queue, tracker and contacts |
| `config.json` | AI keys and email app password |

Both stay on your disk and are excluded from this repository by `.gitignore`. The only data that leaves your computer is the CV and posting text sent to the AI provider you chose, and your email login sent directly to your own email provider. The local server listens only on `127.0.0.1`, so other machines on the network cannot reach it.

**LinkedIn.** The Fetch button respects each site's `robots.txt`. LinkedIn does not allow automatic reading of its pages, so for LinkedIn postings you paste the text yourself.

## How it is built

| Part | Technology | Role |
|---|---|---|
| Back end | Python, Flask | Local API: data, settings, AI calls, IMAP scan, SMTP send, page fetching |
| Interface | HTML, CSS, JavaScript (`static/index.html`) | Tabs, queue, editors, charts, PDF export |
| Desktop window | PySide6 (Qt WebEngine) | One window split in two panes, linked to the page through QWebChannel |
| Documents | pypdf, python-docx | Reads an uploaded CV or letter in PDF or Word |
| AI | Gemini API or Anthropic API | Writes the targeted CV and cover letter as structured JSON |
| Packaging | PyInstaller (onedir) | Builds `DaysApply.exe`; onedir mode keeps the launch fast |

```
days-apply/
  app.py              Flask back end and PySide6 desktop window
  static/index.html   Whole user interface
  static/logo.svg     App logo (logo.ico for Windows)
  build_exe.bat       One click Windows build
  days_apply.spec     PyInstaller build settings
  requirements.txt    Python dependencies
  docs/               Images and animated flowchart used in this README
```

## Author

Johnny Lukanka, Electrical Engineering (Honours), Cape Peninsula University of Technology, South Africa.

## License

MIT. See [LICENSE](LICENSE).
