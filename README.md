# Alarm Clock CLI

A polished Python command-line alarm clock. Set recurring alarms, run a foreground scheduler with a live countdown, or keep a background daemon alive so alarms fire even after you close the terminal.

**Python 3.11+** · CLI only · JSON storage · No database · No web UI

---

## Documentation

| Document | Audience | Contents |
|----------|----------|----------|
| **[Command Reference](docs/COMMAND_REFERENCE.md)** | All users | Example for every command |
| **[User Guide](docs/USER_GUIDE.md)** | General users | Install, commands, timezones, config, troubleshooting |
| **[Developer Guide](docs/DEVELOPER_GUIDE.md)** | Contributors | Architecture, libraries, logic flows, testing, extending |

---

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[notifications]"

alarm set 07:30 --label "Morning standup"   # auto-starts background daemon
alarm list
alarm status
alarm foreground                 # live countdown in this terminal
alarm background                 # switch back to background mode
```

---

## Features at a glance

- One-time and recurring alarms (`daily`, `weekdays`, `weekends`, `mon,wed,fri`)
- Rich terminal UI — tables, live panel, full-screen fire screen
- Snooze / dismiss (`S`, `D`, `+`, `-`) with optional single-key input
- Background daemon with PID file management
- OS notifications + platform sound (optional, graceful fallback)
- UTC storage, timezone-aware display
- Atomic JSON persistence

---

## Tech stack

| Required | Optional |
|----------|----------|
| [Typer](https://typer.tiangolo.com/) — CLI | [plyer](https://plyer.readthedocs.io/) — desktop notifications |
| [Rich](https://rich.readthedocs.io/) — terminal UI | [readchar](https://github.com/magicsquare/readchar) — single-key input |
| stdlib: `zoneinfo`, `tomllib`, `json`, `signal` | |

See [Developer Guide → Tech stack](docs/DEVELOPER_GUIDE.md#tech-stack-and-libraries) for rationale and alternatives considered.

---

## Project structure

```
alarm_clock/
├── cli/           Typer commands
├── core/          Model, manager, scheduler
├── storage/       JSON + config.toml
├── notification/  OS notify, sound, fire handlers
├── ui/            Rich tables, live panel, fire screen
├── daemon/        Background worker + PID management
└── utils/         Time parsing, recurrence, timezones
```

---

## Configuration

```bash
mkdir -p ~/.config/alarm-clock
cp config.example.toml ~/.config/alarm-clock/config.toml
alarm config show
```

Data directory: `~/.config/alarm-clock/` (`alarms.json`, `config.toml`, `daemon.pid`, `daemon.log`)

---

## Development

```bash
pip install -e ".[dev]"
pytest                             # 72 tests
```

---

## AI-assisted design

Built incrementally with AI (Cursor) as a design partner: requirements spec → architecture → 12-step implementation plan → tests at each step. Details in [Developer Guide → AI notes](docs/DEVELOPER_GUIDE.md#ai-assisted-development-notes).

---

## License

MIT
