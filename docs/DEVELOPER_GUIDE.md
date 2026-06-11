# Alarm Clock CLI — Developer Guide

This guide explains **how the project is built**: architecture, libraries, data flow, design decisions, and how to extend or test the codebase.

For end-user instructions, see [User Guide](USER_GUIDE.md).

---

## Table of contents

1. [Project overview](#project-overview)
2. [Tech stack and libraries](#tech-stack-and-libraries)
3. [Repository layout](#repository-layout)
4. [Architecture and layers](#architecture-and-layers)
5. [Core logic flows](#core-logic-flows)
6. [Data model and persistence](#data-model-and-persistence)
7. [Time and recurrence logic](#time-and-recurrence-logic)
8. [Scheduler and daemon](#scheduler-and-daemon)
9. [Notification system](#notification-system)
10. [CLI design](#cli-design)
11. [Configuration system](#configuration-system)
12. [Build and implementation order](#build-and-implementation-order)
13. [Testing strategy](#testing-strategy)
14. [Extending the project](#extending-the-project)
15. [AI-assisted development notes](#ai-assisted-development-notes)

---

## Project overview

Alarm Clock CLI is a **single-user, local-first** terminal application. Design constraints from the original brief:

| Required | Excluded |
|----------|----------|
| Python CLI | Web UI / HTTP API |
| File-based storage | Database (SQLite, Postgres, etc.) |
| Terminal UX | GUI frameworks |

The implementation goal was a **production-quality demo**, not a minimal script — structured modules, tests, graceful degradation, and a background daemon.

---

## Tech stack and libraries

### Required dependencies

| Library | Version | Role |
|---------|---------|------|
| **[Typer](https://typer.tiangolo.com/)** | ≥ 0.12 | CLI framework built on Click. Uses Python type hints for argument parsing, validation, and auto-generated `--help`. |
| **[Rich](https://rich.readthedocs.io/)** | ≥ 13 | Terminal formatting: coloured tables, panels, live updating displays (`rich.Live`). |

### Optional dependencies (`pip install -e ".[notifications]"`)

| Library | Version | Role |
|---------|---------|------|
| **[plyer](https://plyer.readthedocs.io/)** | ≥ 2.1 | Cross-platform desktop notifications (macOS, Windows, Linux). |
| **[readchar](https://github.com/magicsquare/readchar)** | ≥ 4.0 | Single-keypress input for snooze/dismiss without requiring Enter. |

### Standard library (no extra install)

| Module | Role |
|--------|------|
| `zoneinfo` | IANA timezone database (Python ≥ 3.9; required 3.11+ for project) |
| `tomllib` | Parse `config.toml` (Python ≥ 3.11) |
| `dataclasses` | `Alarm` model definition |
| `json` | Alarm persistence |
| `sched` / `threading` | Not used directly — scheduler uses a simple poll loop + `time.sleep` |
| `signal` | Daemon shutdown on SIGTERM |
| `subprocess` | Launch detached background worker |

### Dev dependencies

| Library | Role |
|---------|------|
| **pytest** | Unit and integration tests |
| **typer.testing.CliRunner** | CLI smoke tests |

### Libraries considered but not used

| Alternative | Why not chosen |
|-------------|----------------|
| **APScheduler** | Overkill for tens of alarms; stdlib poll loop is simpler and easier to review |
| **Click / argparse** | Typer produces cleaner, self-documenting code with less boilerplate |
| **SQLite** | Brief forbids database; JSON is inspectable and sufficient |
| **Socket/IPC daemon** | JSON polling keeps CLI and daemon decoupled without a custom protocol |

---

## Repository layout

```
alarm_clock_cli/
├── alarm_clock/                 # Main Python package
│   ├── __main__.py              # python -m alarm_clock
│   ├── cli/                     # Typer application + commands
│   │   ├── __init__.py          # Root app, global --tz callback
│   │   ├── commands.py          # set, list, delete, …
│   │   ├── daemon.py            # run, start, stop, status
│   │   ├── config_commands.py   # config show
│   │   └── context.py           # Timezone resolution helper
│   ├── core/
│   │   ├── models.py            # Alarm dataclass
│   │   ├── manager.py           # CRUD + persistence orchestration
│   │   └── scheduler.py         # Poll loop, fire due alarms
│   ├── storage/
│   │   ├── json_store.py        # Atomic JSON read/write
│   │   └── config_store.py      # config.toml loader
│   ├── notification/
│   │   ├── dispatch.py          # Orchestrates notify + sound
│   │   ├── terminal.py          # Interactive fire path
│   │   ├── background.py        # Headless fire path
│   │   ├── system.py            # plyer OS notifications
│   │   └── sound.py             # afplay / winsound / paplay
│   ├── ui/
│   │   ├── tables.py            # alarm list rendering
│   │   ├── live.py              # Foreground live panel
│   │   ├── alarm_screen.py      # Full-screen snooze/dismiss UI
│   │   └── formatting.py        # Status badges, countdown strings
│   ├── daemon/
│   │   ├── control.py           # PID file, launch/stop
│   │   ├── worker.py            # Background main loop
│   │   └── __main__.py          # python -m alarm_clock.daemon
│   └── utils/
│       ├── time_parser.py       # 12h/24h parsing, display helpers
│       ├── recurrence.py        # Repeat patterns, next-fire calculation
│       └── timezone_config.py   # Timezone name resolution
├── tests/                       # pytest suite (72 tests)
├── docs/
│   ├── USER_GUIDE.md
│   └── DEVELOPER_GUIDE.md
├── config.example.toml
├── pyproject.toml
└── README.md
```

---

## Architecture and layers

The codebase follows four logical layers. Each layer has a single responsibility.

```
┌─────────────────────────────────────────────────────────┐
│  CLI Layer (Typer)                                      │
│  commands.py, daemon.py, config_commands.py             │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│  Core Layer                                             │
│  AlarmManager (CRUD) · AlarmScheduler (timing loop)       │
└──────────────┬─────────────────────────┬──────────────────┘
               │                         │
┌──────────────▼──────────────┐  ┌───────▼────────────────┐
│  Storage Layer              │  │  Notification + UI     │
│  JSON store, config.toml    │  │  Rich tables, fire UI,   │
│                             │  │  OS notify, sound        │
└─────────────────────────────┘  └──────────────────────────┘
```

**Dependency rule:** CLI → Core → Storage/Notification/UI. Storage never imports CLI.

---

## Core logic flows

### Flow 1: Create an alarm (`alarm set`)

```
User input (time string, --label, --repeat, --tz)
        │
        ▼
normalize_repeat()          validate repeat pattern
        │
        ▼
initial_fire_utc()          compute first fire time in UTC
        │                     (respects weekdays/weekends/custom days)
        ▼
parse_time_components()     extract hour/minute for schedule storage
        │
        ▼
AlarmManager.add()          assign ID, apply config default snooze
        │
        ▼
AlarmStore.save()             atomic write to alarms.json
```

### Flow 2: Foreground scheduler (`alarm run`)

```
LiveRunDisplay.run()
        │
        loop every 1s ──► AlarmScheduler.tick()
                              │
                              ├─► manager.reload()     re-read JSON
                              ├─► find due alarms      fire_at_utc <= now
                              ├─► fire_terminal_alarm()
                              │       ├─ announce_alarm()  OS notify + sound
                              │       └─ show_alarm_screen()  S/D/snooze UI
                              └─► handle result
                                      dismiss → mark fired / re-arm recurring
                                      snooze  → fire_at = now + N minutes
```

### Flow 3: Background daemon (`alarm start`)

```
alarm start
        │
        ▼
launch_daemon()             subprocess.Popen(detached)
        │
        ▼
python -m alarm_clock.daemon
        │
        ▼
run_worker()
        ├─ reconcile_missed_alarms()
        ├─ write PID file
        └─ poll loop (same AlarmScheduler.tick())
                │
                fire_background_alarm()
                    ├─ TTY attached → interactive screen
                    └─ headless → log + notify + sound + auto-dismiss
```

### Flow 4: Missed alarm reconciliation

When scheduler starts (`alarm run` or daemon worker):

```
For each alarm where fire_at_utc <= now:
    paused/fired     → skip
    snoozed          → leave (will fire on next tick)
    one-shot active  → mark fired, warn user
    recurring active → next_fire_utc(), reschedule, warn user
```

---

## Data model and persistence

### Alarm dataclass (`core/models.py`)

```python
@dataclass
class Alarm:
    id: int
    label: str
    fire_at_utc: datetime          # Always UTC
    repeat: Optional[str]          # None | daily | weekdays | weekends | mon,wed,fri
    status: Literal["active", "paused", "snoozed", "fired"]
    snooze_minutes: int
    schedule_hour: Optional[int]   # Wall-clock time for recurrence (survives snooze)
    schedule_minute: Optional[int]
    timezone: Optional[str]        # IANA name, e.g. US/Eastern
    created_at_utc: datetime
```

**Why `schedule_hour` / `schedule_minute`?**

When a user snoozes, `fire_at_utc` moves forward by N minutes. For recurring alarms, the *next* occurrence must still be at the original wall time (e.g. 07:00, not 07:10). Stored schedule fields preserve that.

### JSON file format (`alarms.json`)

```json
{
  "version": 1,
  "next_id": 3,
  "alarms": [
    {
      "id": 1,
      "label": "Morning standup",
      "fire_at_utc": "2026-06-11T11:30:00+00:00",
      "repeat": "weekdays",
      "status": "active",
      "snooze_minutes": 5,
      "schedule_hour": 7,
      "schedule_minute": 30,
      "timezone": "US/Eastern",
      "created_at_utc": "2026-06-10T12:00:00+00:00"
    }
  ]
}
```

### Atomic writes (`storage/json_store.py`)

```
1. Serialize to JSON string
2. Write to temp file in same directory (.alarms-*.tmp)
3. fsync()
4. os.replace(temp → alarms.json)    # atomic on POSIX
```

This prevents corruption if the process is killed mid-write. The daemon may read a consistent old or new file, never a partial one.

### Config directory resolution

```python
def get_config_dir() -> Path:
    return Path.home() / ".config" / "alarm-clock"
```

Called at **runtime** (not import time) so tests can monkeypatch `Path.home`.

---

## Time and recurrence logic

### Time parsing (`utils/time_parser.py`)

Regex-based parser accepts:

- `07:30`, `7:30` → 24-hour (no AM/PM suffix)
- `7:30 AM`, `7:30am`, `7pm` → 12-hour
- `12:00 AM` → midnight, `12:00 PM` → noon

If parsed time ≤ now (in chosen timezone) → schedule for tomorrow.

### Recurrence (`utils/recurrence.py`)

| Pattern | Valid fire days |
|---------|-----------------|
| `daily` | Every day |
| `weekdays` | Mon–Fri |
| `weekends` | Sat–Sun |
| `mon,wed,fri` | Custom comma-separated days |

**`initial_fire_utc()`** — first fire when creating an alarm:
- Start at today's wall time
- If passed, move to tomorrow
- Advance day-by-day until an allowed weekday

**`next_fire_utc()`** — after dismiss or missed reconciliation:
- Use stored `schedule_hour/minute` in alarm's timezone
- Find next allowed day strictly after `after` timestamp

Day-of-week checks use **local timezone** (`moment.astimezone().weekday()`), not UTC weekday, so "weekdays" matches the user's wall clock.

---

## Scheduler and daemon

### AlarmScheduler (`core/scheduler.py`)

Simple **poll-based** design:

```python
while running:
    manager.reload()           # pick up CLI changes
    for alarm in due_alarms:
        result = on_fire(alarm)
        handle dismiss or snooze
    sleep(1.0)
```

**Why polling instead of timers?**

- Multiple alarms + external JSON edits (CLI while daemon runs)
- Easy to test with injected `now_fn` and `sleep_fn`
- No thread-per-alarm complexity

Injectable dependencies for testing:

| Parameter | Default | Test override |
|-----------|---------|---------------|
| `now_fn` | `utc_now` | Fixed datetime |
| `sleep_fn` | `time.sleep` | No-op |
| `on_fire` | `fire_terminal_alarm` | Capture/mock callback |

### Daemon process management (`daemon/control.py`)

| File | Purpose |
|------|---------|
| `daemon.pid` | Current worker PID |
| `daemon.log` | stdout/stderr from worker |

Operations:

- **`get_daemon_state()`** — read PID, check `os.kill(pid, 0)`, clean stale file
- **`launch_daemon()`** — `Popen` with `start_new_session=True` (fully detached)
- **`stop_daemon_process()`** — SIGTERM; worker removes PID in `finally`

**No socket server:** CLI commands write `alarms.json` directly. Daemon re-reads every tick. Avoids IPC complexity; acceptable for single-user local use.

---

## Notification system

### Dispatch pipeline (`notification/dispatch.py`)

```python
announce_alarm(alarm):
    if config.notifications_enabled:
        send_system_notification(alarm)    # plyer
    if config.sound_enabled:
        play_alarm_sound()                 # platform-specific
    elif allow_terminal_bell:
        ring_terminal_bell()               # \a fallback
```

### Platform sound (`notification/sound.py`)

| OS | Mechanism |
|----|-----------|
| macOS | `afplay /System/Library/Sounds/Ping.aiff` |
| Windows | `winsound.MessageBeep()` |
| Linux | `paplay` / `aplay` with freedesktop sound paths |

All paths fail silently; terminal bell is the last resort.

### Fire modes

| Mode | Entry point | Behavior |
|------|-------------|----------|
| Interactive | `fire_terminal_alarm()` | notify + sound + full-screen UI + bell loop |
| Headless | `fire_background_alarm()` | notify + sound + log + auto-dismiss |

---

## CLI design

### Typer app structure (`cli/__init__.py`)

```python
app = typer.Typer(...)
app.add_typer(commands_app)    # flat: alarm set, alarm list, …
app.add_typer(daemon_app)      # flat: alarm run, alarm start, …
app.add_typer(config_app, name="config")
```

Global callback stores `--tz` in `ctx.obj["timezone"]` for subcommands.

### Timezone resolution order (`cli/context.py`)

```python
override (command --tz)
    or global --tz (from ctx.obj)
    or alarm.timezone (per-alarm, for display)
    or config.toml timezone
    or system local (IANA name if detectable)
```

---

## Configuration system

`storage/config_store.py` loads `~/.config/alarm-clock/config.toml`:

```toml
default_snooze_minutes = 10
sound_enabled = true
notifications_enabled = true
timezone = "US/Eastern"
```

- Missing file → hardcoded defaults
- Invalid values → `ConfigError` with readable message
- Loaded once via `@lru_cache` on `get_app_config()`; call `reset_app_config_cache()` in tests

---

## Build and implementation order

The project was built in 12 incremental steps (each fully working before the next):

| Step | Deliverable |
|------|-------------|
| 1 | Project scaffold, `alarm --help` |
| 2 | Alarm model + atomic JSON storage |
| 3 | `set` / `list` / `delete` + time parser |
| 4 | Foreground scheduler + terminal bell |
| 5 | Rich tables + live countdown panel |
| 6 | Fire screen with snooze/dismiss (readchar) |
| 7 | Recurring alarms + missed-alarm reconciliation |
| 8 | Timezone storage and display |
| 9 | Background daemon (start/stop/status) |
| 10 | OS notifications + platform sound |
| 11 | config.toml defaults |
| 12 | Tests + documentation |

---

## Testing strategy

Run all tests:

```bash
pip install -e ".[dev]"
pytest
pytest -v                  # verbose
pytest tests/test_time_parser.py   # single module
```

### Test categories

| File | Covers |
|------|--------|
| `test_models.py` | Alarm serialization roundtrip |
| `test_json_store.py` | Atomic save/load, corrupt file handling |
| `test_time_parser.py` | 12h/24h parsing, tomorrow scheduling |
| `test_recurrence.py` | Repeat patterns, next-fire, reconcile |
| `test_scheduler.py` | Fire due alarms, snooze, daily re-arm |
| `test_alarm_screen.py` | Snooze/dismiss key handling |
| `test_formatting.py` | Status badges, countdown format |
| `test_timezone.py` | Cross-timezone set/display |
| `test_daemon_control.py` | PID file, stale cleanup |
| `test_daemon_worker.py` | Worker loop |
| `test_notifications.py` | plyer integration (mocked) |
| `test_sound.py` | Platform sound detection (mocked) |
| `test_dispatch.py` | Notification + sound orchestration |
| `test_config_store.py` | TOML loading and validation |
| `test_cli_smoke.py` | End-to-end Typer CLI invocations |
| `test_background_fire.py` | Headless fire path |

### Testing patterns used

- **Inject clocks** — `now_fn` on scheduler for deterministic timing
- **Temp directories** — monkeypatch `Path.home` for isolated storage
- **Mock optional deps** — plyer, platform sound, readchar
- **CliRunner** — invoke Typer app without subprocess

---

## Extending the project

### Add a new CLI command

1. Add function to `cli/commands.py` (or new typer sub-app)
2. Use `default_manager()` for alarm access
3. Use `get_cli_timezone(ctx, tz)` for timezone
4. Add CliRunner smoke test in `tests/test_cli_smoke.py`

### Implement stub commands

Priority stubs in `cli/commands.py`:

- `toggle` — flip `alarm.status` between `active` ↔ `paused`
- `edit` — update fields, recompute `fire_at_utc` if time changed
- `history` — append to `history.json` on fire in scheduler
- `snooze` — CLI wrapper around scheduler snooze logic

### Add a new notification backend

1. Create module under `notification/`
2. Call from `dispatch.announce_alarm()`
3. Respect `config.notifications_enabled`
4. Fail silently with `logger.debug`

---

## AI-assisted development notes

This project was developed with AI (Cursor) as a **design and implementation partner**:

1. **Requirements** — Open-ended brief expanded via `feature_doc.js` into a prioritized spec (P1/P2/P3), CLI reference, edge-case appendix, and 12-step plan.

2. **Architecture decisions** — AI proposed and documented trade-offs (JSON vs SQLite, polling vs APScheduler, UTC storage). Human review accepted or adjusted each choice.

3. **Incremental delivery** — One working step at a time; no stubbed multi-file scaffolding. Each step had a concrete "done when" criterion.

4. **Test-driven verification** — AI wrote tests alongside features; 72 tests guard parsing, storage, scheduling, and CLI paths.

5. **Documentation** — AI generated initial README and these guides; intended for human review before submission.

The AI accelerated boilerplate and edge-case identification. **Design intent and final code structure** follow the documented plan rather than ad-hoc generation.

---

## Further reading

- [User Guide](USER_GUIDE.md)
- [README](../README.md)
