const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  HeadingLevel, AlignmentType, BorderStyle, WidthType, ShadingType,
  LevelFormat, PageNumber, PageBreak, Header, Footer, TabStopType,
  TabStopPosition, ExternalHyperlink
} = require('docx');
const fs = require('fs');

// ─── colour palette ───────────────────────────────────────────────
const BLUE_DARK   = "1F4E79";
const BLUE_MID    = "2E75B6";
const BLUE_LIGHT  = "D6E4F0";
const BLUE_PALE   = "EBF3FB";
const GRAY_DARK   = "404040";
const GRAY_MID    = "595959";
const GRAY_LIGHT  = "F2F2F2";
const WHITE       = "FFFFFF";
const ORANGE      = "C55A11";
const GREEN_DARK  = "375623";
const GREEN_LIGHT = "E2EFDA";
const RED_LIGHT   = "FCE4D6";
const RED_DARK    = "843C0C";
const PURPLE_LIGHT= "EAE4F5";
const PURPLE_DARK = "4B2E83";

const border1 = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
const allBorders = { top: border1, bottom: border1, left: border1, right: border1 };
const noBorder = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: noBorder, bottom: noBorder, left: noBorder, right: noBorder };

// ─── helpers ──────────────────────────────────────────────────────
function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 360, after: 120 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: BLUE_MID, space: 4 } },
    children: [new TextRun({ text, font: "Arial", size: 32, bold: true, color: BLUE_DARK })]
  });
}

function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 280, after: 80 },
    children: [new TextRun({ text, font: "Arial", size: 26, bold: true, color: BLUE_MID })]
  });
}

function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 200, after: 60 },
    children: [new TextRun({ text, font: "Arial", size: 22, bold: true, color: GRAY_DARK })]
  });
}

function body(text, opts = {}) {
  return new Paragraph({
    spacing: { before: 60, after: 60 },
    children: [new TextRun({ text, font: "Arial", size: 22, color: GRAY_DARK, ...opts })]
  });
}

function bodyMixed(runs) {
  return new Paragraph({
    spacing: { before: 60, after: 60 },
    children: runs.map(r => new TextRun({ font: "Arial", size: 22, color: GRAY_DARK, ...r }))
  });
}

function bullet(text, level = 0) {
  return new Paragraph({
    numbering: { reference: "bullets", level },
    spacing: { before: 40, after: 40 },
    children: [new TextRun({ text, font: "Arial", size: 22, color: GRAY_DARK })]
  });
}

function bulletMixed(runs, level = 0) {
  return new Paragraph({
    numbering: { reference: "bullets", level },
    spacing: { before: 40, after: 40 },
    children: runs.map(r => new TextRun({ font: "Arial", size: 22, color: GRAY_DARK, ...r }))
  });
}

function numbered(text, level = 0) {
  return new Paragraph({
    numbering: { reference: "numbers", level },
    spacing: { before: 40, after: 40 },
    children: [new TextRun({ text, font: "Arial", size: 22, color: GRAY_DARK })]
  });
}

function spacer(pts = 120) {
  return new Paragraph({ spacing: { before: 0, after: pts }, children: [new TextRun("")] });
}

function inlineCode(text) {
  return new TextRun({ text, font: "Courier New", size: 20, color: ORANGE });
}

function codeBlock(lines) {
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [9360],
    rows: [new TableRow({
      children: [new TableCell({
        borders: noBorders,
        shading: { fill: "1E1E1E", type: ShadingType.CLEAR },
        margins: { top: 160, bottom: 160, left: 200, right: 200 },
        width: { size: 9360, type: WidthType.DXA },
        children: lines.map(line => new Paragraph({
          spacing: { before: 0, after: 0 },
          children: [new TextRun({ text: line, font: "Courier New", size: 18, color: "D4D4D4" })]
        }))
      })]
    })]
  });
}

function noteBox(label, text, fillColor, labelColor) {
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [9360],
    rows: [new TableRow({
      children: [new TableCell({
        borders: { top: { style: BorderStyle.SINGLE, size: 8, color: labelColor },
                   bottom: border1, left: { style: BorderStyle.SINGLE, size: 8, color: labelColor }, right: border1 },
        shading: { fill: fillColor, type: ShadingType.CLEAR },
        margins: { top: 120, bottom: 120, left: 160, right: 160 },
        width: { size: 9360, type: WidthType.DXA },
        children: [
          new Paragraph({ spacing: { before: 0, after: 40 }, children: [new TextRun({ text: label, font: "Arial", size: 20, bold: true, color: labelColor })] }),
          new Paragraph({ spacing: { before: 0, after: 0 }, children: [new TextRun({ text, font: "Arial", size: 20, color: GRAY_DARK })] })
        ]
      })]
    })]
  });
}

// Feature table with priority badge column
function featureTable(rows) {
  const COL = [260, 2300, 4300, 2500]; // priority, feature, description, notes
  const headerBg = BLUE_DARK;

  function priorityColor(p) {
    if (p === "P1 – Must") return { fill: RED_LIGHT, text: RED_DARK };
    if (p === "P2 – Should") return { fill: BLUE_LIGHT, text: BLUE_DARK };
    if (p === "P3 – Nice") return { fill: GREEN_LIGHT, text: GREEN_DARK };
    return { fill: PURPLE_LIGHT, text: PURPLE_DARK };
  }

  function hCell(text, w) {
    return new TableCell({
      borders: noBorders,
      shading: { fill: headerBg, type: ShadingType.CLEAR },
      width: { size: w, type: WidthType.DXA },
      margins: { top: 80, bottom: 80, left: 120, right: 80 },
      children: [new Paragraph({ children: [new TextRun({ text, font: "Arial", size: 20, bold: true, color: WHITE })] })]
    });
  }

  const headerRow = new TableRow({
    tableHeader: true,
    children: [
      hCell("Pri", COL[0]),
      hCell("Feature", COL[1]),
      hCell("Description", COL[2]),
      hCell("Notes / CLI Example", COL[3]),
    ]
  });

  const dataRows = rows.map((r, i) => {
    const pc = priorityColor(r[0]);
    const isEven = i % 2 === 0;
    const rowBg = isEven ? WHITE : GRAY_LIGHT;

    function dCell(text, w, opts = {}) {
      return new TableCell({
        borders: { top: border1, bottom: border1, left: noBorder, right: noBorder },
        shading: { fill: opts.fill || rowBg, type: ShadingType.CLEAR },
        width: { size: w, type: WidthType.DXA },
        margins: { top: 80, bottom: 80, left: 120, right: 80 },
        children: [new Paragraph({ children: [
          new TextRun({ text, font: opts.mono ? "Courier New" : "Arial",
            size: opts.mono ? 18 : 20, color: opts.color || GRAY_DARK, bold: opts.bold || false })
        ]})]
      });
    }

    return new TableRow({ children: [
      new TableCell({
        borders: { top: border1, bottom: border1, left: noBorder, right: noBorder },
        shading: { fill: pc.fill, type: ShadingType.CLEAR },
        width: { size: COL[0], type: WidthType.DXA },
        margins: { top: 80, bottom: 80, left: 60, right: 60 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
          new TextRun({ text: r[0].split(" ")[0], font: "Arial", size: 16, bold: true, color: pc.text })
        ]})]
      }),
      dCell(r[1], COL[1], { bold: true }),
      dCell(r[2], COL[2]),
      dCell(r[3], COL[3], { mono: r[3].startsWith("alarm") || r[3].startsWith("~") }),
    ]});
  });

  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: COL, rows: [headerRow, ...dataRows] });
}

// Two-column table: left label, right value
function kvTable(pairs) {
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [2400, 6960],
    rows: pairs.map((p, i) => new TableRow({ children: [
      new TableCell({
        borders: allBorders,
        shading: { fill: BLUE_LIGHT, type: ShadingType.CLEAR },
        width: { size: 2400, type: WidthType.DXA },
        margins: { top: 80, bottom: 80, left: 120, right: 80 },
        children: [new Paragraph({ children: [new TextRun({ text: p[0], font: "Arial", size: 20, bold: true, color: BLUE_DARK })] })]
      }),
      new TableCell({
        borders: allBorders,
        shading: { fill: i % 2 === 0 ? WHITE : GRAY_LIGHT, type: ShadingType.CLEAR },
        width: { size: 6960, type: WidthType.DXA },
        margins: { top: 80, bottom: 80, left: 120, right: 80 },
        children: [new Paragraph({ children: [new TextRun({ text: p[1], font: "Courier New", size: 19, color: ORANGE })] })]
      })
    ]}))
  });
}

// ─── cover page ──────────────────────────────────────────────────
function coverPage() {
  return [
    spacer(1440),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 80 },
      children: [new TextRun({ text: "⏰  Alarm Clock CLI", font: "Arial", size: 64, bold: true, color: BLUE_DARK })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 120 },
      children: [new TextRun({ text: "Feature Document", font: "Arial", size: 36, color: BLUE_MID })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 0 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: BLUE_MID, space: 1 } },
      children: [new TextRun({ text: "", font: "Arial", size: 22 })]
    }),
    spacer(200),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 60 },
      children: [new TextRun({ text: "Python · CLI Only · No Database · No Web UI", font: "Arial", size: 24, color: GRAY_MID, italics: true })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 0 },
      children: [new TextRun({ text: "Version 1.0  ·  Take-Home Technical Assessment", font: "Arial", size: 20, color: GRAY_MID })]
    }),
    spacer(1200),
    new Table({
      width: { size: 6000, type: WidthType.DXA },
      columnWidths: [2000, 4000],
      rows: [
        ["Document Type",  "Feature Specification"],
        ["Language",       "Python 3.11+"],
        ["Interface",      "Command-Line (CLI) only"],
        ["Storage",        "JSON file — no database"],
        ["Key Libraries",  "typer · rich · plyer · readchar"],
        ["Target",         "Polished, production-quality demo"],
      ].map((p, i) => new TableRow({ children: [
        new TableCell({ borders: allBorders, shading: { fill: BLUE_PALE, type: ShadingType.CLEAR },
          width: { size: 2000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
          children: [new Paragraph({ children: [new TextRun({ text: p[0], font: "Arial", size: 20, bold: true, color: BLUE_DARK })] })] }),
        new TableCell({ borders: allBorders, shading: { fill: i % 2 === 0 ? WHITE : GRAY_LIGHT, type: ShadingType.CLEAR },
          width: { size: 4000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
          children: [new Paragraph({ children: [new TextRun({ text: p[1], font: "Arial", size: 20, color: GRAY_DARK })] })] }),
      ]}))
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

// ─── DOCUMENT ─────────────────────────────────────────────────────
const doc = new Document({
  numbering: {
    config: [
      { reference: "bullets", levels: [{
        level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } }
      }, {
        level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 1080, hanging: 360 } } }
      }]},
      { reference: "numbers", levels: [{
        level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } }
      }]},
    ]
  },
  styles: {
    default: { document: { run: { font: "Arial", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: "Arial" },
        paragraph: { spacing: { before: 360, after: 120 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: "Arial" },
        paragraph: { spacing: { before: 280, after: 80 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 22, bold: true, font: "Arial" },
        paragraph: { spacing: { before: 200, after: 60 }, outlineLevel: 2 } },
    ]
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 }
      }
    },
    headers: {
      default: new Header({ children: [
        new Paragraph({
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: BLUE_MID, space: 4 } },
          children: [
            new TextRun({ text: "Alarm Clock CLI  ·  Feature Document", font: "Arial", size: 18, color: GRAY_MID }),
            new TextRun({ text: "  |  Confidential — v1.0", font: "Arial", size: 18, color: GRAY_MID, italics: true })
          ]
        })
      ]})
    },
    footers: {
      default: new Footer({ children: [
        new Paragraph({
          border: { top: { style: BorderStyle.SINGLE, size: 4, color: BLUE_MID, space: 4 } },
          tabStops: [{ type: TabStopType.RIGHT, position: 9360 }],
          children: [
            new TextRun({ text: "Python CLI · No Database · No Web UI", font: "Arial", size: 18, color: GRAY_MID }),
            new TextRun({ text: "\tPage ", font: "Arial", size: 18, color: GRAY_MID }),
            new TextRun({ children: [new PageNumber()], font: "Arial", size: 18, color: GRAY_MID }),
          ]
        })
      ]})
    },
    children: [

      // ══════════════════════════════════════════════════════════════
      // COVER
      // ══════════════════════════════════════════════════════════════
      ...coverPage(),

      // ══════════════════════════════════════════════════════════════
      // 1. PURPOSE & SCOPE
      // ══════════════════════════════════════════════════════════════
      h1("1. Purpose & Scope"),
      body("This document defines every feature, design decision, and implementation detail for the Alarm Clock CLI — a take-home technical assessment project. It serves as the single reference during coding, screen recording, and README writing."),
      spacer(80),
      noteBox(
        "Goal",
        "Build a polished command-line alarm clock in Python that demonstrates thoughtful UX, clean architecture, and smart AI-assisted design thinking — standing out from a naive 'sleep loop in a script' implementation.",
        BLUE_PALE, BLUE_MID
      ),
      spacer(120),
      h2("1.1  What this project IS"),
      bullet("A real, installable Python CLI tool (pip install .)"),
      bullet("A foreground scheduler with a live terminal countdown"),
      bullet("A background daemon that fires alarms even when the terminal is closed"),
      bullet("A polished UX using the rich library — tables, colours, live updates"),
      bullet("A persistence layer using atomic JSON file writes (no database)"),
      spacer(80),
      h2("1.2  What this project is NOT"),
      bullet("A web app, REST API, or anything HTTP-based"),
      bullet("A GUI application (no Tkinter, Qt, Electron)"),
      bullet("A database-backed application (no SQLite, PostgreSQL, Redis)"),
      bullet("A calendar integration (no Google Calendar, iCal)"),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 2. FEATURE LIST
      // ══════════════════════════════════════════════════════════════
      h1("2. Complete Feature List"),
      body("Every feature is tagged with a priority:"),
      spacer(40),
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [1200, 8160],
        rows: [
          ["P1 – Must", "Core functionality. Project fails without this.", RED_LIGHT, RED_DARK],
          ["P2 – Should", "Strong differentiator. Makes the project stand out.", BLUE_LIGHT, BLUE_DARK],
          ["P3 – Nice", "Polish. Included if time allows.", GREEN_LIGHT, GREEN_DARK],
        ].map(r => new TableRow({ children: [
          new TableCell({ borders: allBorders, shading: { fill: r[2], type: ShadingType.CLEAR },
            width: { size: 1200, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
            children: [new Paragraph({ children: [new TextRun({ text: r[0], font: "Arial", size: 20, bold: true, color: r[3] })] })] }),
          new TableCell({ borders: allBorders, shading: { fill: WHITE, type: ShadingType.CLEAR },
            width: { size: 8160, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
            children: [new Paragraph({ children: [new TextRun({ text: r[1], font: "Arial", size: 20, color: GRAY_DARK })] })] }),
        ]}))
      }),
      spacer(160),

      h2("2.1  Alarm Management"),
      featureTable([
        ["P1 – Must", "Set alarm (one-time)", "Create an alarm at a given time. Auto-infers next occurrence if the time has already passed today.", "alarm set 07:30 --label \"Standup\""],
        ["P1 – Must", "Named alarms", "Every alarm has an optional human-readable label shown in the list and on the fire screen.", "alarm set 07:30 --label \"Morning run\""],
        ["P1 – Must", "12h and 24h time input", "Parser accepts '07:30', '7:30 AM', '19:00', '7pm'. Produces a clear error on invalid input with suggested format.", "alarm set 7:30am --label \"Tea\""],
        ["P2 – Should", "Recurring alarms", "Repeat options: daily, weekdays, weekends, or specific days like 'mon,wed,fri'. Re-armed automatically after firing.", "alarm set 06:00 --repeat weekdays"],
        ["P1 – Must", "List all alarms", "Formatted table: ID, label, next fire time, recurrence pattern, status, countdown.", "alarm list"],
        ["P1 – Must", "Delete alarm by ID", "Remove one or multiple alarms by ID. Confirm before deleting all.", "alarm delete 3 / alarm delete --all"],
        ["P2 – Should", "Toggle alarm on/off", "Disable an alarm without deleting it. Re-enable later. Status shown as 'paused' in list.", "alarm toggle 2"],
        ["P3 – Nice", "Edit alarm", "Update label, time, or recurrence of an existing alarm without recreating it.", "alarm edit 3 --label \"New label\""],
      ]),
      spacer(160),

      h2("2.2  Alarm Firing & Notification"),
      featureTable([
        ["P1 – Must", "Terminal alarm screen", "On fire: clear screen, display large ASCII alarm banner with label, ring terminal bell (\\a) every second until dismissed.", "Full-screen terminal takeover"],
        ["P1 – Must", "Dismiss alarm", "Press Enter or D to dismiss. One-shot alarms marked as fired. Recurring alarms re-arm for next occurrence.", "Keypress — no Enter required"],
        ["P2 – Should", "Snooze", "Press S to snooze. Default 5 minutes. Snooze re-arms without creating a new alarm entry. Duration shown in countdown.", "alarm set ... / press S on fire"],
        ["P2 – Should", "Adjustable snooze duration", "Press + / - on the alarm screen to increase or decrease snooze duration before pressing S.", "Press +/- then S on fire screen"],
        ["P2 – Should", "OS desktop notification", "Pushes a native notification (macOS, Windows, Linux) via plyer alongside the terminal screen. Gracefully skipped if plyer unavailable.", "Automatic — no extra config"],
        ["P2 – Should", "Sound alert", "Plays a beep sequence. Uses afplay (macOS), winsound (Windows), or aplay (Linux). Falls back to terminal bell silently.", "Automatic — platform-detected"],
        ["P3 – Nice", "Alarm history", "Fired alarms logged with timestamp to JSON history file. Viewable with alarm history.", "alarm history"],
      ]),
      spacer(160),

      h2("2.3  Persistence"),
      featureTable([
        ["P1 – Must", "JSON file storage", "Alarms stored in ~/.config/alarm-clock/alarms.json. Human-readable, no external dependencies.", "~/.config/alarm-clock/alarms.json"],
        ["P1 – Must", "Atomic writes", "Write to a temp file then os.replace() atomically. Prevents corruption if the process is killed mid-write.", "Internal — transparent to user"],
        ["P2 – Should", "Survive daemon restart", "On startup, one-shot alarms in the past are skipped with a warning. Recurring alarms are rescheduled to the next valid slot.", "Reported at alarm start"],
        ["P3 – Nice", "Config file", "~/.config/alarm-clock/config.toml for default snooze time, sound toggle, timezone. Validated on load with friendly errors.", "~/.config/alarm-clock/config.toml"],
      ]),
      spacer(160),

      h2("2.4  Daemon / Process Management"),
      featureTable([
        ["P1 – Must", "Foreground mode", "alarm run keeps the scheduler alive in the terminal. Shows a live countdown. Best for demos and screen recordings.", "alarm run"],
        ["P2 – Should", "Background daemon", "alarm start launches a background process via subprocess + Popen. PID written to alarm-clock/daemon.pid.", "alarm start"],
        ["P2 – Should", "Stop daemon", "alarm stop reads the PID file and sends SIGTERM. Confirms daemon was running.", "alarm stop"],
        ["P2 – Should", "Status command", "Shows: daemon running/stopped, active alarm count, next alarm label + countdown.", "alarm status"],
        ["P3 – Nice", "Auto-start on login", "Optional: alarm install writes a launchd/systemd/cron entry to start the daemon on login.", "alarm install (optional)"],
      ]),
      spacer(160),

      h2("2.5  Terminal UX & Polish"),
      featureTable([
        ["P2 – Should", "Rich table output", "alarm list renders a coloured, formatted table using the rich library — not a plain print.", "Automatic in alarm list"],
        ["P2 – Should", "Live countdown", "In foreground mode, a live-updating status line: 'Next: Morning standup in 2h 14m 03s'. Uses rich.live.", "Visible in alarm run"],
        ["P2 – Should", "Timezone awareness", "All times stored as UTC ISO-8601 internally. Displayed in local timezone. --tz flag for explicit override.", "alarm set 09:00 --tz US/Eastern"],
        ["P3 – Nice", "Friendly error messages", "Invalid time: shows expected format. Unknown ID: lists available IDs. Daemon not running: tells user how to start.", "Shown on any bad input"],
        ["P3 – Nice", "Coloured status badges", "In alarm list: ACTIVE in green, PAUSED in yellow, FIRED in grey, SNOOZED in blue.", "Visible in alarm list"],
        ["P3 – Nice", "Auto-complete hints", "--help on every subcommand. typer generates docs automatically.", "alarm --help / alarm set --help"],
      ]),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 3. CLI INTERFACE
      // ══════════════════════════════════════════════════════════════
      h1("3. CLI Interface Design"),
      body("All commands follow the pattern: alarm <subcommand> [arguments] [--options]"),
      spacer(80),

      h2("3.1  Full Command Reference"),
      kvTable([
        ["alarm set <time>",       "--label TEXT  --repeat [daily|weekdays|weekends|mon,wed,fri]  --tz TZ"],
        ["alarm list",             "--all  (include fired/disabled alarms)"],
        ["alarm delete <id>",      "--all  (delete all, with confirmation prompt)"],
        ["alarm toggle <id>",      "(no options — flips active/paused state)"],
        ["alarm edit <id>",        "--label TEXT  --time TIME  --repeat PATTERN"],
        ["alarm run",              "(foreground scheduler with live countdown)"],
        ["alarm start",            "(background daemon — writes PID file)"],
        ["alarm stop",             "(terminate background daemon)"],
        ["alarm status",           "(daemon state + next alarm summary)"],
        ["alarm history",          "--limit N  (last N fired alarms, default 10)"],
        ["alarm snooze <id>",      "--minutes N  (snooze a currently-active alarm)"],
      ]),
      spacer(160),

      h2("3.2  Terminal Session Walkthrough"),
      body("The following is a realistic terminal session showing the full user journey:"),
      spacer(80),
      codeBlock([
        "# Install the tool",
        "$ pip install -e .",
        "",
        "# Set a one-time alarm",
        "$ alarm set 07:30 --label \"Morning standup\"",
        "  ✓  Alarm #1 created — Morning standup @ 07:30 tomorrow (in 8h 22m)",
        "",
        "# Set a recurring weekday alarm",
        "$ alarm set 06:00 --label \"Wake up\" --repeat weekdays",
        "  ✓  Alarm #2 created — Wake up @ 06:00 Mon-Fri (next: tomorrow in 7h 52m)",
        "",
        "# List all active alarms",
        "$ alarm list",
        "  ┌────┬──────────────────┬───────┬───────────┬────────┬──────────────┐",
        "  │ ID │ Label            │ Time  │ Repeat    │ Status │ Next in      │",
        "  ├────┼──────────────────┼───────┼───────────┼────────┼──────────────┤",
        "  │  1 │ Morning standup  │ 07:30 │ once      │ ACTIVE │ 8h 22m       │",
        "  │  2 │ Wake up          │ 06:00 │ weekdays  │ ACTIVE │ 7h 52m       │",
        "  └────┴──────────────────┴───────┴───────────┴────────┴──────────────┘",
        "",
        "# Start the scheduler in the foreground (for demo/screen recording)",
        "$ alarm run",
        "  ⏰  Alarm Clock running  ·  2 alarm(s) active",
        "  Next: Wake up in 7h 51m 42s  [Ctrl+C to quit]",
        "",
        "# --- When an alarm fires ---",
        "  ╔══════════════════════════════════════════╗",
        "  ║                                          ║",
        "  ║   🔔  ALARM FIRED                        ║",
        "  ║   Wake up  —  06:00                      ║",
        "  ║                                          ║",
        "  ║   [S] Snooze 5 min   [D] Dismiss         ║",
        "  ║   [+/-] Adjust snooze duration           ║",
        "  ║                                          ║",
        "  ╚══════════════════════════════════════════╝",
        "",
        "# Delete alarm by ID",
        "$ alarm delete 1",
        "  ✓  Alarm #1 (Morning standup) deleted",
        "",
        "# Check daemon status",
        "$ alarm status",
        "  Daemon:      running (PID 48321)",
        "  Active alarms: 1",
        "  Next alarm:  Wake up @ 06:00 tomorrow (in 15h 08m)",
      ]),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 4. ARCHITECTURE
      // ══════════════════════════════════════════════════════════════
      h1("4. Architecture & Module Design"),
      body("The project is split into four clean layers. Each layer has one job and can be tested independently."),
      spacer(80),

      codeBlock([
        "alarm_clock/",
        "├── __main__.py          # Entry point: python -m alarm_clock",
        "├── cli/",
        "│   ├── __init__.py      # typer app + subcommand registration",
        "│   ├── commands.py      # set, list, delete, toggle, edit, history",
        "│   └── daemon.py        # start, stop, status, run",
        "├── core/",
        "│   ├── models.py        # Alarm dataclass (frozen, serialisable)",
        "│   ├── manager.py       # AlarmManager: CRUD + next-fire calculation",
        "│   └── scheduler.py     # AlarmScheduler: event loop + threading.Timer",
        "├── storage/",
        "│   └── json_store.py    # Atomic JSON read/write to ~/.config/alarm-clock/",
        "├── notification/",
        "│   ├── base.py          # Notifier ABC",
        "│   ├── terminal.py      # ASCII banner + terminal bell",
        "│   ├── system.py        # plyer OS notification (optional)",
        "│   └── sound.py         # Platform-detected audio (optional)",
        "├── ui/",
        "│   ├── tables.py        # rich table renderers for alarm list",
        "│   ├── live.py          # rich.Live countdown panel",
        "│   └── alarm_screen.py  # Full-screen fire screen + readchar input",
        "└── utils/",
        "    ├── time_parser.py   # 12h/24h string → datetime (with tz)",
        "    └── recurrence.py    # Next-occurrence calculator for repeat patterns",
      ]),
      spacer(120),

      h2("4.1  Data Model"),
      body("The core Alarm dataclass is the single source of truth. It is serialised directly to/from JSON."),
      spacer(80),
      codeBlock([
        "from dataclasses import dataclass, field",
        "from datetime import datetime",
        "from typing import Optional, Literal",
        "",
        "@dataclass",
        "class Alarm:",
        "    id: int                   # auto-incremented integer",
        "    label: str                # human-readable name",
        "    fire_at_utc: datetime     # ALWAYS stored as UTC",
        "    repeat: Optional[str]     # None | 'daily' | 'weekdays' | 'weekends'",
        "                              #       | 'mon,wed,fri' (comma-separated days)",
        "    status: Literal[          # current state of the alarm",
        "        'active',             # waiting to fire",
        "        'paused',             # user-disabled, will not fire",
        "        'snoozed',            # fired, re-armed for snooze time",
        "        'fired'               # one-shot alarm that has already fired",
        "    ] = 'active'",
        "    snooze_minutes: int = 5   # default snooze duration",
        "    created_at_utc: datetime = field(default_factory=datetime.utcnow)",
      ]),
      spacer(160),

      h2("4.2  Key Design Decisions"),
      spacer(60),

      noteBox("Decision 1 — stdlib scheduler, not APScheduler",
        "APScheduler is feature-rich but heavyweight. An alarm clock needs at most tens of alarms. stdlib sched + threading.Timer is sufficient, has zero extra dependencies, and produces simpler, more readable code that evaluators can follow easily.",
        BLUE_PALE, BLUE_MID),
      spacer(80),
      noteBox("Decision 2 — typer for the CLI, not click or argparse",
        "Typer uses Python type annotations to auto-generate commands, argument validation, and --help pages with zero boilerplate. Evaluators will read the source — typer code is clean and self-documenting. argparse by comparison is verbose and error-prone.",
        GREEN_LIGHT, GREEN_DARK),
      spacer(80),
      noteBox("Decision 3 — JSON file, not SQLite",
        "The task spec says 'no database'. JSON is the natural choice: human-readable, git-trackable, zero setup, and directly inspectable by the evaluator. Atomic writes (write temp → os.replace) handle the one real risk: corruption on kill.",
        PURPLE_LIGHT, PURPLE_DARK),
      spacer(80),
      noteBox("Decision 4 — UTC storage, local display",
        "Storing local times causes DST bugs. Storing UTC and converting to local on display with zoneinfo (Python stdlib ≥ 3.9) is the correct approach. This is a deliberate signal of engineering maturity — most toy alarm clocks get this wrong.",
        RED_LIGHT, RED_DARK),
      spacer(80),
      noteBox("Decision 5 — Daemon uses PID file + polling, not sockets",
        "CLI mutation commands (set/delete/toggle) write directly to the JSON file. The daemon re-reads the file on a short polling interval (1s). This avoids building a socket server entirely, makes the system trivially debuggable, and has no race conditions in practice.",
        GREEN_LIGHT, GREEN_DARK),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 5. TECH STACK
      // ══════════════════════════════════════════════════════════════
      h1("5. Tech Stack & Dependencies"),
      spacer(60),
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [1800, 1400, 4360, 1800],
        rows: [
          // header
          new TableRow({ tableHeader: true, children: [
            ["Library", 1800], ["Version", 1400], ["Purpose", 4360], ["Required?", 1800]
          ].map(([t, w]) => new TableCell({
            borders: noBorders, shading: { fill: BLUE_DARK, type: ShadingType.CLEAR },
            width: { size: w, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
            children: [new Paragraph({ children: [new TextRun({ text: t, font: "Arial", size: 20, bold: true, color: WHITE })] })]
          }))}),
          // data
          ...([
            ["typer",        "≥ 0.12",  "CLI command parsing, auto --help, argument validation",  "Yes",      WHITE],
            ["rich",         "≥ 13",    "Coloured tables, panels, live countdown display",         "Yes",      GRAY_LIGHT],
            ["plyer",        "≥ 2.1",   "Cross-platform OS desktop notifications",                 "Optional", WHITE],
            ["readchar",     "≥ 4.0",   "Single-keypress input for snooze/dismiss screen",         "Optional", GRAY_LIGHT],
            ["zoneinfo",     "stdlib",  "Timezone-aware datetime conversion (Python ≥ 3.9)",       "Yes",      WHITE],
            ["tomllib",      "stdlib",  "Config file parsing (Python ≥ 3.11)",                     "Yes",      GRAY_LIGHT],
            ["dataclasses",  "stdlib",  "Alarm model definition",                                  "Yes",      WHITE],
            ["sched",        "stdlib",  "Event scheduling loop",                                   "Yes",      GRAY_LIGHT],
            ["pytest",       "≥ 7",     "Unit tests for scheduler and time-parsing logic",          "Dev only", WHITE],
          ].map(([lib, ver, purpose, req, bg], i) =>
            new TableRow({ children: [
              new TableCell({ borders: allBorders, shading: { fill: bg, type: ShadingType.CLEAR },
                width: { size: 1800, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
                children: [new Paragraph({ children: [new TextRun({ text: lib, font: "Courier New", size: 20, bold: true, color: ORANGE })] })] }),
              new TableCell({ borders: allBorders, shading: { fill: bg, type: ShadingType.CLEAR },
                width: { size: 1400, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
                children: [new Paragraph({ children: [new TextRun({ text: ver, font: "Courier New", size: 19, color: GRAY_MID })] })] }),
              new TableCell({ borders: allBorders, shading: { fill: bg, type: ShadingType.CLEAR },
                width: { size: 4360, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
                children: [new Paragraph({ children: [new TextRun({ text: purpose, font: "Arial", size: 20, color: GRAY_DARK })] })] }),
              new TableCell({ borders: allBorders, shading: { fill: req === "Yes" ? GREEN_LIGHT : req === "Optional" ? BLUE_PALE : GRAY_LIGHT, type: ShadingType.CLEAR },
                width: { size: 1800, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
                children: [new Paragraph({ children: [new TextRun({ text: req, font: "Arial", size: 19, bold: req === "Yes", color: req === "Yes" ? GREEN_DARK : GRAY_MID })] })] }),
            ]})
          ))
        ]
      }),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 6. IMPLEMENTATION PLAN
      // ══════════════════════════════════════════════════════════════
      h1("6. Implementation Plan"),
      body("Build in strict order — each step is fully working before moving to the next. Never stub."),
      spacer(80),
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [480, 2400, 4080, 2400],
        rows: [
          new TableRow({ tableHeader: true, children: [
            ["#", 480], ["Step", 2400], ["What to build", 4080], ["Deliverable / test", 2400]
          ].map(([t, w]) => new TableCell({
            borders: noBorders, shading: { fill: BLUE_DARK, type: ShadingType.CLEAR },
            width: { size: w, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 80, right: 80 },
            children: [new Paragraph({ children: [new TextRun({ text: t, font: "Arial", size: 19, bold: true, color: WHITE })] })]
          }))}),
          ...([
            ["1", "Project scaffold",         "pyproject.toml, package layout, alarm entry point",          "alarm --help works"],
            ["2", "Alarm dataclass + storage", "models.py, json_store.py, atomic write, load on start",     "Python REPL: save and reload alarms"],
            ["3", "Core CLI: set/list/delete", "cli/commands.py, time_parser.py, alarm list table",          "Create, list, delete alarms from terminal"],
            ["4", "Foreground scheduler",      "scheduler.py using sched, terminal bell on fire",            "alarm run fires alarms on time"],
            ["5", "Rich UI",                   "Coloured list table, live countdown panel (rich.live)",      "alarm list looks polished"],
            ["6", "Alarm fire screen",         "alarm_screen.py, readchar snooze/dismiss, ASCII banner",     "Full fire screen with S/D keys"],
            ["7", "Recurring alarms",          "recurrence.py next-occurrence logic, re-arm after fire",     "Weekday alarm fires daily correctly"],
            ["8", "Timezone support",          "UTC storage, zoneinfo display conversion, --tz flag",         "alarm set works across timezones"],
            ["9", "Background daemon",         "alarm start/stop/status, PID file, JSON polling",            "Alarms fire in background"],
            ["10", "Notifications + sound",    "plyer notifier, platform sound detection, graceful degrade", "OS notification shown on Mac/Linux"],
            ["11", "Config file",              "config.toml loader, default snooze, timezone override",      "User can customise defaults"],
            ["12", "Tests + README",           "pytest for time_parser and scheduler, full README",          "pytest passes; repo is submission-ready"],
          ].map(([n, step, what, test], i) => new TableRow({ children: [
            new TableCell({ borders: allBorders, shading: { fill: BLUE_PALE, type: ShadingType.CLEAR },
              width: { size: 480, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 80, right: 80 },
              children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: n, font: "Arial", size: 20, bold: true, color: BLUE_DARK })] })] }),
            new TableCell({ borders: allBorders, shading: { fill: i % 2 === 0 ? WHITE : GRAY_LIGHT, type: ShadingType.CLEAR },
              width: { size: 2400, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
              children: [new Paragraph({ children: [new TextRun({ text: step, font: "Arial", size: 20, bold: true, color: GRAY_DARK })] })] }),
            new TableCell({ borders: allBorders, shading: { fill: i % 2 === 0 ? WHITE : GRAY_LIGHT, type: ShadingType.CLEAR },
              width: { size: 4080, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
              children: [new Paragraph({ children: [new TextRun({ text: what, font: "Arial", size: 20, color: GRAY_DARK })] })] }),
            new TableCell({ borders: allBorders, shading: { fill: i % 2 === 0 ? GREEN_LIGHT : BLUE_PALE, type: ShadingType.CLEAR },
              width: { size: 2400, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
              children: [new Paragraph({ children: [new TextRun({ text: test, font: "Arial", size: 19, italics: true, color: GRAY_MID })] })] }),
          ]})))
        ]
      }),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 7. DIFFERENTIATORS
      // ══════════════════════════════════════════════════════════════
      h1("7. What Makes This Stand Out"),
      body("A naive implementation is a while loop that calls time.sleep(1). This project goes further in seven specific ways:"),
      spacer(80),
      new Table({
        width: { size: 9360, type: WidthType.DXA },
        columnWidths: [2800, 6560],
        rows: [
          new TableRow({ tableHeader: true, children: [
            ["Differentiator", 2800], ["Why it matters to the evaluator", 6560]
          ].map(([t, w]) => new TableCell({
            borders: noBorders, shading: { fill: BLUE_DARK, type: ShadingType.CLEAR },
            width: { size: w, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
            children: [new Paragraph({ children: [new TextRun({ text: t, font: "Arial", size: 20, bold: true, color: WHITE })] })]
          }))}),
          ...([
            ["Rich terminal UX",          "Coloured tables, live countdown, formatted alarm screen. Shows taste and that the candidate thinks about the end-user experience, not just correctness."],
            ["UTC storage + zoneinfo",    "Most toy alarm clocks have silent DST bugs. Storing UTC and converting to local time on display is the correct approach. Signals engineering maturity."],
            ["Atomic JSON writes",        "Writing to a temp file and renaming atomically prevents data corruption if the process is killed mid-write. Most candidates skip this entirely."],
            ["Daemon + foreground modes", "Shows knowledge of process management beyond 'block until the alarm fires'. A real tool needs to run in the background."],
            ["Graceful degradation",      "Sound and desktop notifications are optional. The tool works on a headless Linux server, a Mac desktop, or a Windows machine — without crashing or requiring config."],
            ["Recurring alarm rescheduling", "Re-arms the alarm after firing. Handles missed alarms on daemon restart (skip vs reschedule logic). Shows consideration of real-world edge cases."],
            ["Tests included",            "Even basic pytest coverage on the time parser and scheduler signals that the candidate writes production code, not just scripts."],
          ].map(([d, why], i) => new TableRow({ children: [
            new TableCell({ borders: allBorders, shading: { fill: i % 2 === 0 ? BLUE_PALE : WHITE, type: ShadingType.CLEAR },
              width: { size: 2800, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
              children: [new Paragraph({ children: [new TextRun({ text: d, font: "Arial", size: 20, bold: true, color: BLUE_DARK })] })] }),
            new TableCell({ borders: allBorders, shading: { fill: i % 2 === 0 ? WHITE : GRAY_LIGHT, type: ShadingType.CLEAR },
              width: { size: 6560, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 80 },
              children: [new Paragraph({ children: [new TextRun({ text: why, font: "Arial", size: 20, color: GRAY_DARK })] })] }),
          ]})))
        ]
      }),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 8. FILE STRUCTURE
      // ══════════════════════════════════════════════════════════════
      h1("8. Project File Structure"),
      body("Complete repository layout for the GitHub submission:"),
      spacer(80),
      codeBlock([
        "alarm-clock/",
        "├── README.md                     # Setup, usage, architecture overview, AI process notes",
        "├── pyproject.toml                # Project metadata, dependencies, entry points",
        "├── alarm_clock/",
        "│   ├── __init__.py",
        "│   ├── __main__.py               # python -m alarm_clock",
        "│   ├── cli/",
        "│   │   ├── __init__.py           # typer app root",
        "│   │   ├── commands.py           # set, list, delete, toggle, edit, history",
        "│   │   └── daemon.py             # start, stop, run, status",
        "│   ├── core/",
        "│   │   ├── models.py             # Alarm dataclass",
        "│   │   ├── manager.py            # AlarmManager (CRUD + scheduling logic)",
        "│   │   └── scheduler.py          # AlarmScheduler (threading.Timer event loop)",
        "│   ├── storage/",
        "│   │   └── json_store.py         # Atomic read/write to ~/.config/alarm-clock/",
        "│   ├── notification/",
        "│   │   ├── base.py               # Notifier ABC",
        "│   │   ├── terminal.py           # ASCII banner + terminal bell",
        "│   │   ├── system.py             # plyer OS notification",
        "│   │   └── sound.py              # Platform audio (afplay/aplay/winsound)",
        "│   ├── ui/",
        "│   │   ├── tables.py             # rich table renderer for alarm list",
        "│   │   ├── live.py               # rich.Live countdown panel",
        "│   │   └── alarm_screen.py       # Full-screen fire/snooze/dismiss screen",
        "│   └── utils/",
        "│       ├── time_parser.py        # 12h/24h string → UTC datetime",
        "│       └── recurrence.py         # Next-occurrence calculator",
        "└── tests/",
        "    ├── test_time_parser.py",
        "    ├── test_recurrence.py",
        "    └── test_scheduler.py",
      ]),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 9. OUT OF SCOPE
      // ══════════════════════════════════════════════════════════════
      h1("9. Out of Scope"),
      body("The following will NOT be built. They are listed explicitly to prevent scope creep during the build session:"),
      spacer(80),
      bullet("Web UI, REST API, or any HTTP server"),
      bullet("Database of any kind (SQLite, PostgreSQL, Redis, etc.)"),
      bullet("GUI application (Tkinter, Qt, Electron, etc.)"),
      bullet("Cloud sync or multi-device alarm sharing"),
      bullet("Google Calendar / iCal / CalDAV integration"),
      bullet("Full cron expression support (weekday combinations are sufficient)"),
      bullet("Email or SMS notifications"),
      bullet("Docker containerisation"),
      bullet("CI/CD pipeline"),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // 10. README OUTLINE
      // ══════════════════════════════════════════════════════════════
      h1("10. README Outline (for GitHub submission)"),
      body("The README is part of the deliverable. It should cover:"),
      spacer(80),
      numbered("Project title + one-sentence description"),
      numbered("Quick start: pip install -e . then alarm set 07:30 --label \"Test\""),
      numbered("Full command reference table"),
      numbered("Architecture overview: the four layers and why each decision was made"),
      numbered("AI-assisted design process: what was discussed with the AI tool and how it shaped the design"),
      numbered("Requirements: Python 3.11+, optional dependencies for sound/notifications"),
      numbered("Running tests: pytest tests/"),
      numbered("Known limitations and future work"),
      spacer(200),

      // ══════════════════════════════════════════════════════════════
      // APPENDIX
      // ══════════════════════════════════════════════════════════════
      h1("Appendix — Edge Cases to Handle"),
      body("These are the specific edge cases that should be covered in the implementation and tests:"),
      spacer(80),
      h3("Time parsing"),
      bullet("'7:30' — assume AM or 24h?  → treat as 24h if no AM/PM suffix"),
      bullet("'12:00 AM' — is midnight, not noon"),
      bullet("'12:00 PM' — is noon, not midnight"),
      bullet("Time already passed today → schedule for tomorrow"),
      bullet("Invalid string ('25:00', 'abc') → clear error message"),
      spacer(80),
      h3("Recurring alarms"),
      bullet("Daemon was offline when alarm should have fired → skip one-shots, reschedule recurring to next slot"),
      bullet("'weekdays' alarm set on Friday evening → next fire is Monday"),
      bullet("Alarm snoozed past midnight → next fire time is technically the next day"),
      spacer(80),
      h3("Storage"),
      bullet("JSON file does not exist yet → create it with empty list"),
      bullet("JSON file is malformed (corrupted) → warn and start fresh, do not crash"),
      bullet("Concurrent write from CLI while daemon is reading → atomic rename prevents partial reads"),
      spacer(80),
      h3("Daemon"),
      bullet("alarm start called when daemon already running → warn, do not start a second instance"),
      bullet("alarm stop called when daemon is not running → inform user, do not crash"),
      bullet("PID file exists but process is dead → clean up stale PID file automatically"),
      spacer(80),
      h3("Notifications"),
      bullet("plyer not installed → skip OS notification silently, log a debug message"),
      bullet("No audio device available → fall back to terminal bell, do not crash"),
      bullet("readchar not installed → fall back to input() for snooze/dismiss, lose single-keypress UX"),

    ]
  }]
});

Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync("/mnt/user-data/outputs/alarm_clock_feature_doc.docx", buffer);
  console.log("Done!");
});
