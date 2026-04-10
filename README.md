# Claude Code Timestamp Log

Adds precise timestamps to every Claude Code conversation — retroactively for all past sessions, and live for every future one.

## What it does

Claude Code already stores every conversation as `.jsonl` files with UTC timestamps baked into each message. This tool makes those timestamps **accessible and searchable** by generating clean logs:

- **Per session:** `.timestamp.md` (human-readable) + `.timestamp.json` (machine-readable)
- **Master index:** `MASTER-TIMELINE.md` + `MASTER-TIMELINE.json` across all sessions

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

## Setup (2 steps)

### Step 1: Copy the script

Put `timestamp-sync.py` somewhere permanent. Recommended:

```bash
mkdir -p ~/.claude/scripts
cp timestamp-sync.py ~/.claude/scripts/
```

### Step 2: Add the CLAUDE.md block

Open (or create) your global `~/.claude/CLAUDE.md` and paste the contents of `claude-md-block.md` into it.

This tells Claude to:
- Show a live timestamp log in every conversation
- Run the sync script at start and end of each session
- Never lose a conversation, even if you Ctrl+C or crash

### Configuration

Edit these two lines at the top of `timestamp-sync.py` to match your timezone:

```python
TZ_OFFSET_HOURS = 3        # UTC+3 for Romania (EEST, summer)
TZ_LABEL = "EEST"          # Label shown in logs
```

Also update the `TZ` value in the CLAUDE.md block:
```
TZ='Europe/Bucharest'  →  TZ='America/New_York' (or your timezone)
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

## Requirements

- Python 3.8+
- Claude Code CLI (the `.jsonl` session files it generates)
- No additional dependencies (stdlib only)
