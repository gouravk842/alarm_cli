# Alarm Clock CLI

A Python command-line alarm clock. Set recurring alarms, run a live countdown in your terminal, or keep a background daemon running so alarms fire after you close the terminal.

**Python 3.11+** · CLI only · JSON storage · No database · No web UI

---

## Screenshots

### Set an alarm and list

![Set and list alarms](docs/screenshots/set-and-list.png)

### Background status

![Daemon status](docs/screenshots/status.png)

### Foreground live countdown

![Foreground mode](docs/screenshots/foreground.png)

### Alarm fire screen

![Alarm fired](docs/screenshots/alarm-fired.png)

Regenerate screenshots locally:

```bash
python scripts/capture_screenshots.py
```

---

## Install

```bash
git clone git@github.com:gouravk842/alarm_cli.git
cd alarm_cli

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[notifications]"
```

```bash
alarm --help
```

---

## Command examples

### Global options

```bash
alarm --version
alarm --help
alarm --tz Asia/Kolkata list
alarm --tz US/Eastern set 09:00 --label "Standup"
```

---

### `alarm set` — create an alarm

Auto-starts the background daemon unless you pass `--no-daemon`.

```bash
alarm set 07:30 --label "Morning standup"
alarm set 21:50 --label "Evening check" --tz Asia/Kolkata
alarm set 06:00 --label "Wake up" --repeat daily
alarm set 07:30 --label "Standup" --repeat weekdays
alarm set 09:00 --label "Weekend lie-in" --repeat weekends
alarm set 10:00 --label "MWF sync" --repeat mon,wed,fri
alarm set 08:00 --label "Later" --no-daemon
```

Supported times: `07:30`, `7:30 AM`, `7pm`, `19:00`. If the time already passed today, the alarm is scheduled for tomorrow.

---

### `alarm list` — show alarms

```bash
alarm list
alarm list --all
alarm list --tz Asia/Kolkata
alarm list --utc
```

---

### `alarm delete` — remove alarms

```bash
alarm delete 1
alarm delete --all
```

---

### `alarm background` — background mode

Alarms keep running after you close the terminal. Desktop notifications and repeating sound fire for ~60 seconds.

```bash
alarm background
alarm start          # same, but errors if already running
```

---

### `alarm foreground` / `alarm run` — foreground mode

Live countdown in this terminal. Stops the background daemon first. When an alarm fires, press **any key** to stop ringing, **S** to snooze, **+/-** to adjust snooze.

```bash
alarm foreground
alarm run
alarm foreground --tz Asia/Kolkata
```

---

### `alarm stop` — stop background daemon

```bash
alarm stop
```

---

### `alarm status` — check scheduler

```bash
alarm status
alarm status --tz Asia/Kolkata
```

---

### `alarm config show` — view settings

```bash
alarm config show
alarm config show --path ./config.example.toml
```

Example `~/.config/alarm-clock/config.toml`:

```toml
default_snooze_minutes = 10
sound_enabled = true
notifications_enabled = true
timezone = "Asia/Kolkata"
```

---

### Planned commands *(not yet implemented)*

```bash
alarm toggle 1
alarm edit 1 --label "New label" --time 08:00 --repeat weekdays
alarm history --limit 20
alarm snooze 1 --minutes 10
```

Snooze works on the fire screen during `alarm foreground` — press **S**.

---

## Typical workflow

```bash
# Set alarms (daemon starts automatically)
alarm set 06:30 --label "Wake up" --repeat weekdays --tz Asia/Kolkata
alarm set 07:30 --label "Standup" --repeat weekdays --tz Asia/Kolkata

alarm list
alarm status

# Optional: watch live countdown in terminal
alarm foreground

# Switch back to background after Ctrl+C
alarm background
```

---

## Features

- One-time and recurring alarms (`daily`, `weekdays`, `weekends`, `mon,wed,fri`)
- Rich terminal UI — tables, live panel, full-screen fire screen
- Snooze / dismiss on fire screen (any key stops ringing)
- Background daemon with auto-start on `alarm set`
- OS notifications (macOS `osascript`, Linux `notify-send`, or plyer)
- Repeating alarm sound in foreground and background
- UTC storage, timezone-aware display
- Atomic JSON persistence

---

## Data & config

All data lives in `~/.config/alarm-clock/`:

| File | Purpose |
|------|---------|
| `alarms.json` | Your alarms |
| `config.toml` | Default settings |
| `daemon.pid` | Background process ID |
| `daemon.log` | Background daemon activity |

```bash
mkdir -p ~/.config/alarm-clock
cp config.example.toml ~/.config/alarm-clock/config.toml
```

---

## Development

```bash
pip install -e ".[dev]"
pytest
```

---

## Documentation

- [User Guide](docs/USER_GUIDE.md) — installation, timezones, troubleshooting
- [Developer Guide](docs/DEVELOPER_GUIDE.md) — architecture and internals

---

## License

MIT
