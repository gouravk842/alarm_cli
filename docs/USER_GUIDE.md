# Alarm Clock CLI — User Guide

This guide is for **everyday users** who want to install, configure, and run the alarm clock from the terminal. No programming knowledge required.

---

## What is this?

Alarm Clock CLI is a terminal application that lets you:

- Set alarms at specific times (once or on a repeating schedule)
- See a live countdown until the next alarm
- Get alerted with sound, desktop notifications, and a full-screen terminal prompt
- Run alarms in the **foreground** (while a terminal window is open) or in the **background** (daemon keeps running after you close the terminal)

All data is stored locally on your machine in plain JSON files — no account, no cloud, no database.

---

## Installation

### Requirements

- **Python 3.11 or newer**
- A terminal (Terminal.app, iTerm, Windows Terminal, Linux console, etc.)

Check your Python version:

```bash
python3 --version
```

### Install the tool

```bash
git clone <repository-url>
cd alarm_clock_cli

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# Recommended: includes desktop notifications + single-key controls
pip install -e ".[notifications]"
```

Verify installation:

```bash
alarm --help
```

---

## Basic usage

### 1. Set an alarm

```bash
alarm set 07:30 --label "Morning standup"
```

Supported time formats:

| Example | Meaning |
|---------|---------|
| `07:30` | 24-hour time |
| `7:30 AM` | 12-hour with AM/PM |
| `7pm` | Compact 12-hour |
| `19:00` | 24-hour evening |

If the time has already passed today, the alarm is scheduled for **tomorrow**.

### 2. Set a recurring alarm

```bash
alarm set 06:00 --label "Wake up" --repeat weekdays
alarm set 08:00 --label "Weekend lie-in" --repeat weekends
alarm set 09:00 --label "MWF sync" --repeat mon,wed,fri
alarm set 12:00 --label "Lunch" --repeat daily
```

### 3. List alarms

```bash
alarm list
```

Shows a coloured table with ID, label, time, repeat pattern, status, and countdown.

Include fired/disabled alarms:

```bash
alarm list --all
```

Show times in a specific timezone:

```bash
alarm list --tz US/Eastern
alarm list --utc          # adds a UTC column
```

### 4. Delete alarms

```bash
alarm delete 1            # delete alarm ID 1
alarm delete --all        # delete everything (asks for confirmation)
```

---

## Running the scheduler

You have two modes. Pick based on how you use the tool.

### Foreground mode (`alarm run`)

Best for **demos**, **testing**, and when you keep a terminal open.

```bash
alarm run
```

What you see:

- A live panel updating every second
- Countdown to the next alarm (e.g. `2h 14m 03s`)
- When an alarm fires: full-screen alert, sound, optional desktop notification

Controls when an alarm fires:

| Key | Action |
|-----|--------|
| `D` or Enter | Dismiss |
| `S` | Snooze (default 5 minutes, adjustable) |
| `+` / `-` | Increase / decrease snooze duration before pressing `S` |
| Ctrl+C | Stop the scheduler |

### Background mode (daemon)

Best for **daily use** — alarms keep running after you close the terminal.

```bash
alarm start              # start daemon
alarm status             # check if running + next alarm
alarm stop               # stop daemon
```

The daemon:

- Runs as a separate background process
- Writes its process ID to `~/.config/alarm-clock/daemon.pid`
- Logs activity to `~/.config/alarm-clock/daemon.log`
- Sends notifications and sound even without an open terminal (no interactive fire screen in headless mode)

---

## Timezones

Alarms are **stored in UTC** internally but **displayed in your local timezone** by default.

Set timezone when creating an alarm:

```bash
alarm set 09:00 --label "NYC standup" --tz US/Eastern
```

Set a default timezone for all commands in a session:

```bash
alarm --tz Europe/London list
alarm --tz Europe/London run
```

Timezone priority (highest wins):

1. Command-level `--tz` (e.g. `alarm set --tz UTC`)
2. Global `--tz` (e.g. `alarm --tz UTC set …`)
3. Per-alarm stored timezone
4. `config.toml` timezone setting
5. System local timezone

---

## Configuration file

Optional defaults live at:

```
~/.config/alarm-clock/config.toml
```

Create from the example:

```bash
mkdir -p ~/.config/alarm-clock
cp config.example.toml ~/.config/alarm-clock/config.toml
```

Example contents:

```toml
default_snooze_minutes = 10
sound_enabled = true
notifications_enabled = true
timezone = "US/Eastern"
```

| Setting | Default | Description |
|---------|---------|-------------|
| `default_snooze_minutes` | `5` | Snooze duration for new alarms (1–60) |
| `sound_enabled` | `true` | Play system alarm sound when firing |
| `notifications_enabled` | `true` | Show desktop notification (requires plyer) |
| `timezone` | system | Default timezone when none specified |

View active settings:

```bash
alarm config show
```

---

## Where your data is stored

Everything lives in `~/.config/alarm-clock/`:

| File | What it contains |
|------|------------------|
| `alarms.json` | All your alarms |
| `config.toml` | Your preferences |
| `daemon.pid` | Background process ID (while daemon runs) |
| `daemon.log` | Background daemon output and headless alarm events |

You can inspect `alarms.json` directly — it is human-readable JSON.

---

## Typical workflows

### Morning routine

```bash
alarm set 06:30 --label "Wake up" --repeat weekdays
alarm set 07:30 --label "Standup" --repeat weekdays --tz US/Eastern
alarm start
```

### One-off reminder today

```bash
alarm set 3:30pm --label "Pick up package"
alarm run
```

### Check everything is working

```bash
alarm list
alarm status
alarm config show
```

---

## Troubleshooting

### "No active alarms" when running `alarm run`

You need at least one active alarm. Create one with `alarm set`.

### Daemon says "already running"

Another daemon instance is active:

```bash
alarm status
alarm stop
alarm start
```

Stale PID files are cleaned up automatically when the old process is gone.

### No desktop notification

Install optional dependencies:

```bash
pip install -e ".[notifications]"
```

On macOS you may need to grant notification permissions to your terminal app.

### No sound on Linux

The tool tries `paplay` / `aplay` with common freedesktop sound paths. Minimal Linux installs may only get a terminal bell. Install sound theme packages or use foreground mode in a terminal.

### Invalid time error

Use formats like `07:30`, `7:30 AM`, or `7pm`. See the table in [Basic usage](#1-set-an-alarm).

### Alarms missed while daemon was off

When you run `alarm run` or start the daemon, missed alarms are reconciled automatically:

- **One-time alarms** → marked as fired (skipped)
- **Recurring alarms** → rescheduled to the next valid time

You'll see warning messages when this happens.

---

## Commands not yet available

These appear in `--help` but are planned for a future release:

- `alarm toggle` — pause/resume without deleting
- `alarm edit` — change label, time, or repeat
- `alarm history` — view past fired alarms
- `alarm snooze <id>` — snooze from the command line

Snooze **does work** on the interactive fire screen (`S` key) during `alarm run`.

---

## Further reading

- [Command Reference](COMMAND_REFERENCE.md) — example for every command
- [Developer Guide](DEVELOPER_GUIDE.md) — architecture, libraries, and internals
- [README](../README.md) — project overview and quick links
