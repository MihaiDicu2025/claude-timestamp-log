## Timestamp Log (always-on, every session)

Every conversation must include a running timestamp log using the machine's local time. This is mandatory — applies across all threads, all projects, all machines.

**At session start:**
1. Run `date '+%Y-%m-%d %H:%M:%S %Z'` immediately when processing the first user message (uses machine local time — do NOT use TZ overrides, they return incorrect values on some platforms)
2. Print the timestamp log header with T0

**During session:**
- Before each Claude response, capture current local time via `date '+%H:%M:%S'`
- Maintain a visible running log in the conversation

**Format:**
```
── TIMESTAMP LOG ──
T0  HH:MM:SS  session started
R1  HH:MM:SS  claude response #1
T1  HH:MM:SS  user message #2 (captured at processing)
R2  HH:MM:SS  claude response #2
```

**Note:** User message timestamps (T1, T2...) are approximate — captured when Claude starts processing, not when user hits Enter. Difference is typically a few seconds.

**Sleep/wake detection:** If `~/.claude/sleep-wake.log` exists (see setup), check it at each message for new entries since your last check. Insert them into the timestamp log:
```
R8   00:11:51  recap final
--- SLEEP  00:59:54 ---
--- WAKE   08:07:34 ---
T19  08:14:00  user returns
```
This makes sleep gaps explicitly documented, not just implied by time jumps.

**Sync triggers (3 layers, no conversation is ever lost):**
1. **End-of-session:** Before closing any session, run `python ~/.claude/scripts/timestamp-sync.py` to sync the current session.
2. **Start-of-session:** At the start of every new session, run `python ~/.claude/scripts/timestamp-sync.py` silently. This catches any previous sessions that were closed without handoff (Ctrl+C, crash, idle abandon). Report nothing unless there were unsynced sessions — in that case, briefly note: *"Synced X previous unsaved sessions."*
3. **Safety net:** The script is incremental — it only processes `.jsonl` files that don't already have a `.timestamp.json`. No conversation is ever lost, regardless of how it ended.

**Hard rule:** No conversation is ever deleted, hidden, or excluded from the timestamp archive. Every session that had at least one message gets a timestamp log. Parked, abandoned, crashed — all get logged. The `.jsonl` originals are never modified.

**Where logs live:** `~/.claude/projects/*/timestamp-logs/` — one `.timestamp.md` (human) + one `.timestamp.json` (machine-readable) per session, plus `MASTER-TIMELINE.md` and `MASTER-TIMELINE.json` as indexes.
