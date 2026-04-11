# Claude Code Timestamp Log

Adds precise timestamps to every Claude Code conversation — retroactively for all past sessions, and live for every future one. Includes sleep/wake detection so gaps from closing your laptop lid are explicitly documented.

## What it does

Claude Code already stores every conversation as `.jsonl` files with UTC timestamps baked into each message. This tool makes those timestamps **accessible and searchable** by generating clean logs:

- **Per session:** `.timestamp.md` (human-readable) + `.timestamp.json` (machine-readable)
- **Master index:** `MASTER-TIMELINE.md` + `MASTER-TIMELINE.json` across all sessions
- **Sleep/wake detection:** logs when the laptop sleeps and wakes, so gaps are explicit

Example output:
```
-- TIMESTAMP LOG --
Session: 012b6ad2-f63a-493b-b56d-3ab2f492a258
Start:   2026-04-08 19:21:31 EEST
End:     2026-04-08 21:48:22 EEST
User messages: 47 | Claude messages: 41

T1    19:21:31  ce stii despre mine?
R1    19:21:40  Pe baza memoriei salvate...
T2    19:22:35  vreau sa iti introduc business-ul meu
R2    19:22:46  Perfect. Hai sa construim profilul pas cu pas...
```

And in live conversations, sleep gaps show up like this:
```
R8   00:11:51  recap final
--- SLEEP  00:59:54 ---
--- WAKE   08:07:34 ---
T19  08:14:00  user returns
```

## What's in the box

| File | What it does |
|------|-------------|
| `timestamp-sync.py` | Parses `.jsonl` session files, generates timestamp logs and master timeline |
| `claude-md-block.md` | CLAUDE.md instructions — paste into your global CLAUDE.md to enable live logging |
| `log-sleep-wake.ps1` | PowerShell script that logs a single SLEEP or WAKE event to a file |
| `setup-sleep-detection.ps1` | One-time setup — creates Windows Scheduled Tasks for sleep/wake detection |

## Setup

### Step 1: Copy the sync script

```bash
mkdir -p ~/.claude/scripts
cp timestamp-sync.py ~/.claude/scripts/
```

### Step 2: Add the CLAUDE.md block

Open (or create) your global `~/.claude/CLAUDE.md` and paste the contents of `claude-md-block.md` into it.

This tells Claude to:
- Show a live timestamp log in every conversation
- Check for sleep/wake events and display them
- Run the sync script at start and end of each session
- Never lose a conversation, even if you Ctrl+C or crash

### Step 3: Set up sleep/wake detection (Windows only)

Open PowerShell and run:

```powershell
cd path\to\claude-timestamp-log
.\setup-sleep-detection.ps1
```

This creates two Windows Scheduled Tasks:
- **Claude-LogSleep** — fires when the laptop enters sleep (EventID 42)
- **Claude-LogWake** — fires when the laptop wakes up (EventID 131)

Both write to `~/.claude/sleep-wake.log`, which Claude reads during conversations.

To uninstall:
```powershell
.\setup-sleep-detection.ps1 -Uninstall
```

### Configuration

Edit these two lines at the top of `timestamp-sync.py` to match your timezone:

```python
TZ_OFFSET_HOURS = 3        # UTC+3 for Romania (EEST, summer)
TZ_LABEL = "EEST"          # Label shown in logs
```

## Usage

```bash
# Sync all new sessions (incremental — fast, safe to run often)
python ~/.claude/scripts/timestamp-sync.py

# Regenerate all sessions (use after changing timezone or fixing a bug)
python ~/.claude/scripts/timestamp-sync.py --force

# Sync one specific session
python ~/.claude/scripts/timestamp-sync.py --single <session-id>
```

The script auto-discovers all Claude Code projects in `~/.claude/projects/` and processes each one.

## Output location

```
~/.claude/projects/<project>/timestamp-logs/
  ├── <session-id>.timestamp.md       # human-readable
  ├── <session-id>.timestamp.json     # machine-readable
  ├── MASTER-TIMELINE.md              # index (human)
  └── MASTER-TIMELINE.json            # index (machine)
```

## How timestamps work

- **Claude messages:** exact to the millisecond (from the `.jsonl` UTC timestamps)
- **User messages:** captured when Claude starts processing (typically 1-3 seconds after you hit Enter)
- **Live log (in conversation):** Claude runs a system `date` command to capture current time before each response
- **Sleep/wake events:** captured by Windows Scheduled Tasks via Kernel-Power events, logged to `~/.claude/sleep-wake.log`

## Platform notes

- **Windows:** Full support (timestamp sync + sleep/wake detection)
- **macOS/Linux:** Timestamp sync works. Sleep/wake detection script is Windows-only (uses Task Scheduler + Kernel-Power events). Contributions welcome for `pmset`/`systemd` equivalents.

## Requirements

- Python 3.8+
- Claude Code CLI (the `.jsonl` session files it generates)
- Windows 10/11 (for sleep/wake detection)
- No additional dependencies (stdlib only)
