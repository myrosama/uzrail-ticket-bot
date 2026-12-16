<div align="center">

<img src="docs/icon.png" width="88" alt="UzRail Bot icon">

# UzRail Ticket Bot

**Catch sold-out Uzbekistan Railways tickets the moment a seat frees up.**<br>
Runs on your own computer, controlled from your own Telegram bot. Free and open source.

[![Installers](https://github.com/myrosama/uzrail-ticket-bot/actions/workflows/installers.yml/badge.svg)](https://github.com/myrosama/uzrail-ticket-bot/actions/workflows/installers.yml)
[![Version](https://img.shields.io/github/v/tag/myrosama/uzrail-ticket-bot?label=version&color=08bfa8)](https://github.com/myrosama/uzrail-ticket-bot/tags)
![Runs on Windows, macOS and Linux](https://img.shields.io/badge/runs%20on-Windows%20%7C%20macOS%20%7C%20Linux-142033)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

[Install](#install) · [Setup](#setup-in-2-minutes) · [How it works](#how-it-works) · [FAQ](#faq)

<img src="docs/screenshots/app-status.png" width="820" alt="The UzRail Bot window: seats held for two passengers with the time left to pay, and the live board of free seats per train">

</div>

> [!WARNING]
> **The bot stopped working on 16 December 2026 and is no longer maintained.** The railway site now refuses
> train searches from scripts, so the bot can't see seats, let alone book them. Version 0.6.8, the last one,
> pauses every copy once and says why in Telegram. [What happened, how to keep it or remove it](#status-december-2026)

## Status, December 2026

Since 16 December 2026, around 10:46 Tashkent time, eticket.uzrailpass.uz answers every train search the bot
sends with HTTP 403 and "Please reload the page and start your search again". It does this whether you are
logged in or not. The same search typed into a normal browser still works, so the site now tells people and
scripts apart. Every part of the bot depends on that search, Notify only trips as much as Auto-buy ones.
No fix is planned: the only way around the block would be to disguise the bot as a browser, and this project
won't do that.

Running copies update themselves to version 0.6.8 within six hours. It pauses the bot and sends you one
Telegram message about it. While paused, nothing is searched or booked, seats it already holds stay held, and
you can still pay for them. Older versions that keep running send thousands of refused searches an hour, which
can get your railway account locked.

### If you still want to use it

Send `/resume` to your Telegram bot, or tap **Resume** in the app or the Mini App. The bot then watches your
trips as before. While the railway refuses searches, it tries each trip date once every 15 minutes instead of
every second, and it goes back to normal by itself if searching works again. Use it at your own risk: the
railway may still lock accounts that book automatically.

New downloads still work. The [install commands](#install) set it up as before on a new computer, and a new
copy starts paused with the same message.

### Removing it

Choose **Quit** in the tray menu, then run the uninstaller:

- **Windows:** `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/myrosama/uzrail-ticket-bot/main/install.ps1))) -Uninstall`
- **macOS / Linux:** `curl -fsSL https://raw.githubusercontent.com/myrosama/uzrail-ticket-bot/main/install.sh | bash -s -- --uninstall`

Your settings folder stays behind; delete it to remove everything, including your saved railway login.

### What the bot did

The first real catch came on 7 November: a plaskart seat on a sold-out Tashkent to Urgench train, held 3.3 s
after it appeared on the site. Over the next six weeks the bot went through 19 versions and made more than 120
bookings for the people who used it. It gained a Telegram Mini App, Pay links to Hamkorbank's own page with the
ticket PDF sent to the chat, a desktop app for Windows, macOS and Linux, and a server mode for anyone whose
computer can't stay on.

Many users never shared usage logs, so the logs only show part of it. The ones that were shared cover about
554,000 checks of the railway site, and the fastest catch in them came 1.1 s after the bot spotted the seat.

The railway tightened its rules over the same weeks. In late November it began refusing a second pending
booking for the same passenger. On 14 December it stopped new bookings while an account has an unpaid one.
Two days later came the search block.

### Thank you

Thank you to everyone who installed it, sent a problem report or left usage logs on. Your reports led to
several of the December fixes, including Pay links that died after ten minutes and Macs that never received a
Pay button. The code stays here under the MIT license for anyone curious how it worked; the rest of this page
describes the bot as it was.

> [!NOTE]
> **Unofficial.** It sends the same requests as the eticket.uzrailpass.uz website, using your own account.
> Automated booking may be against the site's terms; use it at your own risk. It never pays by itself: you
> always confirm the payment on the bank's page.

## Why

On popular routes (Tashkent ⇄ Urgench, Samarkand, Bukhara, Khiva…) tickets sell out early. Seats come back at
random moments: someone cancels, or a 12-minute reservation runs out unpaid. Whoever clicks first gets them.

UzRail Bot checks the railway site about every second and reserves the seat for you within about two seconds.
Then it sends you a **Pay** button in Telegram.

## Highlights

- A seat is usually held in your name about 2 s after it appears (measured on real sold-out trains).
- Every route and class: plaskart, kupe, SV, lux and sitting. Pick a route to see its trains, times and classes.
- Up to 4 passengers in priority order. If fewer seats appear, the first passengers get them.
- You pay on Hamkorbank's own page, and the ticket PDF arrives in the chat.
- A held seat can go to another of your saved passengers in a couple of seconds.
- Telegram shows each passenger's status and a live board of free seats; the desktop app adds an activity feed
  and a live console.
- It runs on your computer. Your railway password is encrypted on your phone before it leaves it.
- New versions install in the background, never in the middle of a booking.

## Install

One command gets Python if needed, installs the app, adds it to your apps and opens it.

**Windows**: open PowerShell and paste:

```powershell
irm https://raw.githubusercontent.com/myrosama/uzrail-ticket-bot/main/install.ps1 | iex
```

**macOS and Linux**: open Terminal and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/myrosama/uzrail-ticket-bot/main/install.sh | bash
```

| | Where it appears |
| --- | --- |
| Windows | Start menu and desktop: **UzRail Bot**, with a tray icon |
| macOS | **Applications → UzRail Bot**, with a menu-bar icon |
| Linux | The app menu, with a tray icon |
| Linux server, no screen | `… \| bash -s -- --headless` sets up in the terminal and runs as a systemd service |

Every change to the installers is tested on real Windows, macOS and Ubuntu machines: install, start the app,
talk to it, quit, uninstall.

## Setup in 2 minutes

1. Create a Telegram bot: open [@BotFather](https://t.me/BotFather), send `/newbot` and copy the token.
2. Paste the token into the UzRail Bot window. Then open your new bot on your phone and press **Start**.
   The window shows your name; confirm it. Only your Telegram account can control the bot.
3. In Telegram, tap **🚆 Trips & settings**. A small app opens inside Telegram:
   - connect your eticket.uzrailpass.uz login;
   - add a trip: route, dates, the trains and classes you accept, a maximum price and up to 4 passengers in
     priority order (from your saved passengers on the railway site);
   - choose **Auto-buy** or **Notify only**.
4. Leave the computer on. The bot keeps it from going to sleep by itself while it watches; closing a laptop's
   lid still follows your system's lid setting.

<p align="center">
  <img src="docs/screenshots/miniapp-home.png" width="250" alt="Your trips in the Telegram mini app, dark theme">
  &nbsp;
  <img src="docs/screenshots/miniapp-trains.png" width="250" alt="Trains on the chosen route with times, classes and running days">
  &nbsp;
  <img src="docs/screenshots/miniapp-classes.png" width="250" alt="Ticket classes this route actually has, with train counts">
</p>

As soon as you pick From and To, the editor lists that route's trains:
- departure → arrival times;
- the classes each train carries;
- whether it runs on your dates.

Every train is watched by default; tap one to watch only that train. **Ticket classes** then shows just the
classes those trains have.

## What you get in Telegram

1. **🎫 Tickets appeared**: train, class, free seats and price.
2. **✅ Seats reserved** replaces it: car, seat and berth for each passenger, a **💳 Pay** button and a countdown
   (the bank's payment page stays open 10 minutes). If someone was faster, you get **❌ Not this time** and the bot
   keeps watching.
3. After you pay, the bot sends the **ticket PDF**.

If you don't pay in time, the seats go back on sale. Those passengers go back on the search list, and the bot
catches the seat again if it reappears.

**🔄 Transfer** gives a held seat to anyone among your saved passengers, whether lower in the trip or not on it
at all. The bot cancels the reservation and re-books the same seat for them at once, while everyone else sees
the freed seat only 2 to 9 s later. On the live site the seat was held again about 2 s after the release. In
the trip, the new passenger takes the old one's place.

**📊 Status** lists every passenger:
- held: where, when, and how long is left to pay;
- searching;
- ticket bought.

It also shows what the railway has right now on your dates.

## How it works

```mermaid
flowchart TB
    R[("Railway site")] <-->|"check every 0.8 s<br/>reserve new seats"| B["UzRail Bot<br/>(your computer)"]
    B <-->|"alerts · Pay · PDF<br/>trips · transfer"| T["Your<br/>Telegram"]
```

There is no browser automation. The bot talks to the railway's own API, the same one the website uses.

The moment a seat shows up, the bot sends one reservation to the train's most likely car on an already-open
connection and tries the train's other cars in parallel. The railway confirms over its live channel; the bot
keeps the first hold and releases any extras.

| Step | Time |
| --- | --- |
| Noticing a new seat | up to ~0.8 s (the check interval) |
| Sending the reservation | under 0.1 s |
| The railway confirming the hold | 1 to 2 s |
| **Real catches, seat visible → held** | **1.1 to 3.3 s, usually about 2 s** |

When the site answers "too many requests" (HTTP 429), the bot pauses that kind of request, and pauses longer
each time it happens again. The research behind all of this, with measurements, is in
[docs/RESEARCH.md](docs/RESEARCH.md).

## The desktop app

The window has four pages. **Status** shows what the bot is doing, held seats with Pay, Transfer and Cancel,
and a live board of free seats per train. **Trips** shows each passenger as searching, seat held or ticket
bought. **Activity** is the event feed, with filters. **Settings** has the account, updates and usage logs.
Whatever you do in the window (pause, transfer, cancel, change a trip) is also posted in Telegram.

On Windows and Linux the tray icon is green while watching, amber when seats are held, grey when paused and red
on a problem. On a Mac the menu-bar icon keeps one colour. Closing the window keeps the bot running.

**Live console** opens a terminal window that prints every check, request and booking step as it happens.

<p align="center"><img src="docs/screenshots/app-activity.png" width="720" alt="The Activity page with filters for seats and bookings and for problems"></p>

<details>
<summary><b>Command line</b></summary>

`uzrailbot` on macOS and Linux; on Windows `%LOCALAPPDATA%\UzRailBot\venv\Scripts\python -m uzrailbot`.

| Command | |
| --- | --- |
| `uzrailbot` | The desktop app |
| `uzrailbot run` | No window: console mode for servers |
| `uzrailbot setup` | Link a different Telegram bot (in the terminal) |
| `uzrailbot report [N]` | Timeline of the latest session: every check, detection and booking step with timings |
| `uzrailbot live` | Live console (`--all` replays the whole session) |
| `uzrailbot autostart on\|off` | Start with the computer |
| `uzrailbot where` | Where settings and logs are kept |

In Telegram: `/status` (trips, held seats, check speed, live connection, and the machine's CPU, memory, disk and
traffic), `/activity` (recent holds, misses and errors), `/passengers` (reload saved passengers), `/pause`, `/resume`,
`/account`.

</details>

## Run it on a server

The bot watches only while it runs. To keep it watching with your computer off, run it on a small Linux server.

1. Rent a server with Ubuntu or Debian and at least 512 MB of memory. The bot itself needs about 35 MB.
2. Connect to it over SSH and paste:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/myrosama/uzrail-ticket-bot/main/install.sh | bash -s -- --headless
   ```

3. Paste your Telegram bot token when asked, then press **Start** in your bot. Everything else works in Telegram
   and the Mini App, as before.
4. Quit the bot on your computer. Two copies of one Telegram bot fight over its messages and can book the same
   people twice.

It starts again after a reboot and updates itself. There is no window on a server: `/status` and `/activity` in
Telegram show what the PC app's window would.

| Where | Cost (December 2026) | |
| --- | --- | --- |
| A VPS in Tashkent ([uzsci.net](https://uzsci.net/en/vps/), [MyCloud](https://mycloud.uz/en/vps-servers), [Airnet](https://airnet.uz/en/vds)) | about 54,000–200,000 so'm a month | Fastest: as close to the railway site as your home computer |
| [Google Cloud](https://docs.cloud.google.com/free/docs/free-cloud-features) e2-micro | free, one server in a US region | Slower, because the US is far from Tashkent, so it can lose close races for a seat. 1 GB of traffic a month is free; the bot may use a little more, which costs cents |
| Oracle Cloud Always Free | free | Not a good fit: Oracle takes back servers that stay almost idle for 7 days, and this bot uses very little |

The railway site answers from servers abroad (tested from 25 countries).

## FAQ

<details>
<summary><b>Does it pay for me?</b></summary>

No. It reserves the seat and sends you a Pay button. You enter your card on Hamkorbank's own page.
</details>

<details>
<summary><b>What if I don't pay in time?</b></summary>

The bank's payment page closes 10 minutes after it opens, and the railway releases the seat 2 minutes later. Those passengers go straight back on the search list, so the bot catches the
seat again if it reappears, or another one.
</details>

<details>
<summary><b>Does my computer have to stay on?</b></summary>

Yes, unless you run it on a server (see [Run it on a server](#run-it-on-a-server)). The bot can only watch while it
runs. It keeps the computer awake while trips are active.
</details>

<details>
<summary><b>Can this get my railway account blocked?</b></summary>

It is unofficial, so there's no guarantee. It checks about once every 0.8 s per route and date and pauses
when the site asks it to slow down. Use it at your own risk.
</details>

<details>
<summary><b>Is my password safe?</b></summary>

The Telegram mini app encrypts your railway password on your phone with your computer's public key, so
Telegram only ever carries ciphertext. On your computer it is stored encrypted: DPAPI on Windows, a private
key file on macOS and Linux. The password is never sent anywhere else.
</details>

<details>
<summary><b>Which trains and routes are covered?</b></summary>

All of them. The mini app's timetable lists 84 trains with their stops, times, running days and classes, so
any From/To pair along a route works. The bot itself always checks the railway's live train list, so it
also sees trains the timetable doesn't have.
</details>

<details>
<summary><b>How do I update or uninstall?</b></summary>

Updates are automatic: on start and every 6 hours, never during a booking. Settings → **Check now** forces
it.

To uninstall:
- **Windows:** `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/myrosama/uzrail-ticket-bot/main/install.ps1))) -Uninstall`
- **macOS / Linux:** `curl -fsSL https://raw.githubusercontent.com/myrosama/uzrail-ticket-bot/main/install.sh | bash -s -- --uninstall`

Your settings folder is kept; delete it to remove everything.
</details>

<details>
<summary><b>Something went wrong. Where are the logs?</b></summary>

- **Settings → Data folder** opens the logs folder. `logs/sessions/` has a full recording of every run, and
  it never contains passport numbers.
- `uzrailbot report` prints the latest session as a timeline.
- The **Live console** shows what's happening right now.
</details>

## Privacy

Your settings, railway login, trips and logs live on your computer:
- Windows: `%LOCALAPPDATA%\UzRailBot`
- macOS: `~/Library/Application Support/UzRailBot`
- Linux: `~/.local/share/UzRailBot`

The Telegram mini app is a static page (`docs/`, on GitHub Pages). To show live status and carry your taps back to
the computer, it talks to the bot through a small Cloudflare Worker (`tools/logs-worker`). Everything sent through it
is encrypted, and the key travels only in your Telegram link, so the Worker can't read it. The desktop window talks to
the bot only over `127.0.0.1`, with a random key per run.

**Usage logs.** When the app opens or closes, it sends its activity log to the developer, so bugs can be found and
fixed from real runs. That log has every check of the railway site, every booking step and every error. It has no
names, passport numbers, passwords or emails: the bot never writes them, and links, emails, phone numbers and
passport-like numbers are blanked out before sending. A random id groups one PC's logs. The server
(`tools/logs-worker`) doesn't store IP addresses and deletes logs after 30 days. It's on by default; turn it off in
the desktop app under **Settings → Share usage logs**, or set `"share_logs": false` in `config.json`.

<details>
<summary><b>Development</b></summary>

```bash
python -m venv .venv && .venv/bin/pip install -e .     # Windows: start.bat
python -m uzrailbot                                    # UZRAILBOT_HOME=<dir> keeps test data separate
python tools/build_stations.py                         # refresh docs/stations.json (stations for the mini app)
python tools/build_timetable.py                        # refresh docs/timetable.json (~20 min; --resume)
python tools/make_icons.py                             # regenerate the icons
```

| Path | |
| --- | --- |
| `uzrailbot/engine.py` | Watch, book, hold, transfer |
| `uzrailbot/eticket.py` | The railway API client |
| `uzrailbot/telegram.py` | The Telegram bot |
| `uzrailbot/gui.py`, `uzrailbot/ui/` | The desktop window and tray |
| `uzrailbot/updater.py` | Self-update from this repository |
| `docs/` | The Telegram mini app, served by GitHub Pages |
| `.github/workflows/installers.yml` | Installer tests on Windows, macOS and Ubuntu |

To ship an update to every installed copy, raise `__version__` in `uzrailbot/__init__.py` and push to `main`.
Pushes without a version change don't trigger updates. The mini app updates for everyone as soon as GitHub
Pages publishes it.

Version 0.6.7 restores the v0.6.5 implementation after the v0.6.6 rollback. It is numbered higher so managed
v0.6.6 installs can receive the rollback through the normal updater.

</details>

## License

[MIT](LICENSE). Not affiliated with Uzbekistan Railways (O'zbekiston temir yo'llari) or Hamkorbank.
