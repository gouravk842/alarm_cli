# Alarm Clock CLI — Command Reference

Examples for every command. For installation, timezones, and troubleshooting, see the [User Guide](USER_GUIDE.md).

---

## Quick reference

| Command | Purpose |
|---------|---------|
| `alarm set` | Create an alarm (auto-starts background daemon) |
| `alarm list` | Show all alarms |
| `alarm delete` | Remove one or all alarms |
| `alarm background` | Run alarms in the background |
| `alarm foreground` / `alarm run` | Live countdown in this terminal |
| `alarm stop` | Stop the background daemon |
| `alarm status` | Check mode and next alarm |
| `alarm config show` | View settings from `config.toml` |
| `alarm --help` | List all commands |

---

## Global options

These apply to any command when placed before the subcommand.

### Show version

```bash
alarm --version
```

Example output:

```
alarm-clock-cli 0.1.0
```

### Set default timezone for the session

```bash
alarm --tz Asia/Kolkata list
alarm --tz US/Eastern set 09:00 --label "Standup"
```

Useful when your system timezone is not detected correctly.

### Show help

```bash
alarm --help
alarm set --help
alarm status --help
```

---

## Alarm management

### `alarm set` — Create a new alarm

Creates an alarm and **automatically starts the background daemon** so the alarm will fire even after you close the terminal.

**Syntax**

```bash
alarm set TIME [OPTIONS]
```

**Options**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--label` | `-l` | `Alarm` | Human-readable name |
| `--repeat` | `-r` | none | Recurrence pattern |
| `--tz` | | system/config | Timezone for this alarm |
| `--no-daemon` | | off | Save alarm without starting daemon |

**Time formats**

| Example | Meaning |
|---------|---------|
| `07:30` | 24-hour time |
| `7:30 AM` | 12-hour with AM/PM |
| `7pm` | Compact 12-hour |
| `19:00` | Evening in 24-hour format |

If the time has already passed today, the alarm is scheduled for **tomorrow** (or the next valid day for recurring alarms).

**Examples**

Simple one-time alarm:

```bash
alarm set 07:30 --label "Morning standup"
```

With explicit timezone (recommended on macOS if times show as UTC):

```bash
alarm set 21:50 --label "Evening check" --tz Asia/Kolkata
```

Recurring alarms:

```bash
alarm set 06:00 --label "Wake up" --repeat daily
alarm set 07:30 --label "Standup" --repeat weekdays
alarm set 09:00 --label "Weekend lie-in" --repeat weekends
alarm set 10:00 --label "MWF sync" --repeat mon,wed,fri
```

Save alarm without starting the daemon:

```bash
alarm set 08:00 --label "Later" --no-daemon
```

**Example output**

```
✓  Alarm #1 created — Morning standup @ 07:30 IST (once, tomorrow, in 11h 42m)
Stored as 2026-06-11T02:00:00+00:00 · timezone Asia/Kolkata
✓  Background daemon started (PID 12345)
```

---

### `alarm list` — List alarms

**Syntax**

```bash
alarm list [OPTIONS]
```

**Options**

| Option | Description |
|--------|-------------|
| `--all` | Include fired and paused alarms |
| `--tz TIMEZONE` | Display times in this timezone |
| `--utc` | Add a UTC column to the table |

**Examples**

Active alarms only:

```bash
alarm list
```

All alarms including fired ones:

```bash
alarm list --all
```

Show times in a specific timezone:

```bash
alarm list --tz Asia/Kolkata
alarm list --tz US/Eastern --utc
```

**Example output**

```
┏━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━┓
┃ ID ┃ Label          ┃ Time         ┃ Repeat   ┃ Status ┃ Next in  ┃
┡━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━┩
│  1 │ Morning standup│ 07:30 IST    │ once     │ active │ 11h 42m  │
└────┴────────────────┴──────────────┴──────────┴────────┴──────────┘
```

---

### `alarm delete` — Delete alarms

**Syntax**

```bash
alarm delete [ID] [OPTIONS]
```

**Options**

| Option | Description |
|--------|-------------|
| `--all` | Delete every alarm (asks for confirmation) |

**Examples**

Delete alarm by ID (use `alarm list` to find the ID):

```bash
alarm delete 1
```

Delete all alarms:

```bash
alarm delete --all
```

**Example output**

```
✓  Alarm #1 (Morning standup) deleted
```

---

### `alarm toggle` — Pause or resume *(not yet implemented)*

**Syntax**

```bash
alarm toggle ID
```

**Example (planned)**

```bash
alarm toggle 1
```

---

### `alarm edit` — Change an alarm *(not yet implemented)*

**Syntax**

```bash
alarm edit ID [OPTIONS]
```

**Options**

| Option | Short | Description |
|--------|-------|-------------|
| `--label` | `-l` | New label |
| `--time` | `-t` | New time |
| `--repeat` | `-r` | New repeat pattern |

**Example (planned)**

```bash
alarm edit 1 --label "Updated standup" --time 08:00 --repeat weekdays
```

---

### `alarm history` — View fired alarms *(not yet implemented)*

**Syntax**

```bash
alarm history [OPTIONS]
```

**Options**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--limit` | `-n` | `10` | Number of entries to show |

**Example (planned)**

```bash
alarm history --limit 20
```

---

### `alarm snooze` — Snooze from CLI *(not yet implemented)*

Snooze **does work** on the interactive fire screen during `alarm foreground` (press `S`).

**Syntax**

```bash
alarm snooze ID [OPTIONS]
```

**Options**

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--minutes` | `-m` | `5` | Snooze duration |

**Example (planned)**

```bash
alarm snooze 1 --minutes 10
```

---

## Scheduler & daemon

The scheduler is what actually watches the clock and fires alarms. You can run it in **background** (default after `alarm set`) or **foreground** (live panel in your terminal).

### `alarm background` — Background mode *(recommended)*

Starts the daemon so alarms keep running after you close the terminal. Alarms fire with **repeating sound** and **desktop notifications** for about 60 seconds.

**Syntax**

```bash
alarm background
```

**Examples**

Start background mode manually:

```bash
alarm background
```

If already running, it reports the existing PID:

```bash
alarm background
# Daemon already running in background (PID 12345)
```

**Example output**

```
✓  Daemon started (PID 12345)
```

---

### `alarm start` — Start daemon (strict)

Same as `alarm background`, but **errors** if the daemon is already running.

**Syntax**

```bash
alarm start
```

**Example**

```bash
alarm start
```

**Example output (already running)**

```
Daemon already running (PID 12345). Use alarm stop first.
```

---

### `alarm foreground` / `alarm run` — Foreground mode

Shows a **live countdown panel** in your terminal. When an alarm fires:

- Full-screen alert
- Repeating sound until you respond
- **Press any key** to stop the ringing
- Press **S** to snooze, **+/-** to adjust snooze minutes

Stops the background daemon first if it is running.

**Syntax**

```bash
alarm foreground [OPTIONS]
alarm run [OPTIONS]          # same as foreground
```

**Options**

| Option | Description |
|--------|-------------|
| `--tz TIMEZONE` | Display times in this timezone |

**Examples**

Run with live panel:

```bash
alarm foreground
```

Alias:

```bash
alarm run
```

With timezone:

```bash
alarm foreground --tz Asia/Kolkata
```

**While an alarm is firing**

| Key | Action |
|-----|--------|
| Any key | Stop ringing and dismiss |
| `S` | Snooze |
| `+` / `-` | Adjust snooze duration before pressing `S` |
| Ctrl+C | Stop the scheduler entirely |

---

### `alarm stop` — Stop background daemon

**Syntax**

```bash
alarm stop
```

**Examples**

```bash
alarm stop
```

**Example output**

```
✓  Daemon stopped (PID 12345)
```

---

### `alarm status` — Check scheduler state

**Syntax**

```bash
alarm status [OPTIONS]
```

**Options**

| Option | Description |
|--------|-------------|
| `--tz TIMEZONE` | Display next alarm time in this timezone |

**Examples**

```bash
alarm status
alarm status --tz Asia/Kolkata
```

**Example output (daemon running)**

```
Mode:        background (PID 12345)
Active alarms: 2
Next alarm:  Morning standup @ 07:30 IST (tomorrow, in 11h 42m)
Use alarm foreground for a live countdown in this terminal.
```

**Example output (daemon stopped)**

```
Mode:        stopped (alarms won't fire until started)
Active alarms: 2
Next alarm:  Morning standup @ 07:30 IST (tomorrow, in 11h 42m)
Use alarm background or set a new alarm to auto-start the daemon.
```

---

## Configuration

### `alarm config show` — View settings

Shows values from `~/.config/alarm-clock/config.toml`, or defaults if the file does not exist.

**Syntax**

```bash
alarm config show [OPTIONS]
```

**Options**

| Option | Description |
|--------|-------------|
| `--path FILE` | Read a specific `config.toml` file |

**Examples**

Show active config:

```bash
alarm config show
```

Show a custom config file:

```bash
alarm config show --path ./config.example.toml
```

**Example output**

```
        Alarm Clock configuration
┏━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┓
┃ Setting                ┃ Value         ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━┩
│ default_snooze_minutes │ 5             │
│ sound_enabled          │ True          │
│ notifications_enabled  │ True          │
│ timezone               │ Asia/Kolkata  │
└────────────────────────┴───────────────┘
Config file: /Users/you/.config/alarm-clock/config.toml
```

**Config file example** (`~/.config/alarm-clock/config.toml`):

```toml
default_snooze_minutes = 10
sound_enabled = true
notifications_enabled = true
timezone = "Asia/Kolkata"
```

---

## End-to-end examples

### Daily routine (set and forget)

```bash
alarm set 06:30 --label "Wake up" --repeat weekdays --tz Asia/Kolkata
alarm set 07:30 --label "Standup" --repeat weekdays --tz Asia/Kolkata
alarm status
```

The daemon starts automatically when you set each alarm. You can close the terminal — alarms still fire.

### Quick test in the next 2 minutes

```bash
alarm set 22:05 --label "Test alarm" --tz Asia/Kolkata
alarm status
# wait for notification + sound
```

### Watch countdown in terminal

```bash
alarm set 22:10 --label "Demo" --tz Asia/Kolkata
alarm foreground
```

### Switch from background to foreground

```bash
alarm status          # Mode: background (PID …)
alarm foreground      # Stops daemon, shows live panel
# Ctrl+C to exit foreground mode
alarm background      # Back to background
```

### Clean up everything

```bash
alarm stop
alarm delete --all
alarm list
```

---

## When an alarm fires

### Foreground (`alarm foreground`)

- Full-screen terminal alert
- Repeating sound until you press a key
- Snooze with `S`
- Works best when a terminal is open

### Background (`alarm background` / auto-start on `set`)

- macOS desktop notification (via `osascript`, no extra install needed)
- Linux notification via `notify-send` (if available)
- Repeating alarm sound for ~60 seconds
- Logged to `~/.config/alarm-clock/daemon.log`
- No interactive screen (no terminal attached)

**Check background logs**

```bash
cat ~/.config/alarm-clock/daemon.log
```

Example log lines:

```
[2026-06-10 16:35:00 UTC] ALARM FIRED: #1 Test alarm @ 22:05 IST
[2026-06-10 16:35:00 UTC] OS notification sent
[2026-06-10 16:36:00 UTC] Alarm sound repeated 60 time(s)
```

---

## Data files

All stored under `~/.config/alarm-clock/`:

| File | Purpose |
|------|---------|
| `alarms.json` | Your alarms |
| `config.toml` | Default settings |
| `daemon.pid` | Background process ID (while running) |
| `daemon.log` | Background daemon activity |

---

## Related docs

- [User Guide](USER_GUIDE.md) — installation, timezones, troubleshooting
- [Developer Guide](DEVELOPER_GUIDE.md) — architecture and internals
- [README](../README.md) — project overview
