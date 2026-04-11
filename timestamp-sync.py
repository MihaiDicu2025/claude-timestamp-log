"""
Claude Code Timestamp Sync
==========================
Extracts timestamps from Claude Code session logs (.jsonl) and generates
human-readable (.md) and machine-readable (.json) timestamp logs.

Every message you or Claude exchanged is logged with exact timestamps.
This script makes those timestamps accessible and searchable.

How it works:
  - Claude Code stores every conversation as a .jsonl file in ~/.claude/projects/
  - Each message already has a UTC timestamp baked in
  - This script reads those, converts to your local timezone, and outputs
    clean logs per session + a master timeline index

Usage:
  python timestamp-sync.py                        # sync new sessions only
  python timestamp-sync.py --force                 # regenerate all
  python timestamp-sync.py --single <session-id>   # one session only

Output (inside each project's timestamp-logs/ folder):
  <session-id>.timestamp.md    — human-readable log
  <session-id>.timestamp.json  — machine-readable (for agents/tools)
  MASTER-TIMELINE.md           — index of all sessions
  MASTER-TIMELINE.json         — machine-readable index
"""

import json, os, glob, re, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

# ── CONFIG ──────────────────────────────────────────────────────────
# Timezone for timestamp conversion. Uses IANA timezone names.
# Automatically handles DST (e.g., EET in winter, EEST in summer).
# Requires `pip install tzdata` on Windows.
# Examples: "Europe/Bucharest", "Europe/Berlin", "America/New_York"
LOCAL_TZ = ZoneInfo("Europe/Bucharest")

# Base directory where Claude Code stores projects.
# Each subdirectory contains .jsonl session files.
CLAUDE_PROJECTS_DIR = os.path.expanduser("~/.claude/projects")
# ────────────────────────────────────────────────────────────────────


def find_project_dirs():
    """Find all project directories that contain .jsonl session files."""
    dirs = []
    if not os.path.exists(CLAUDE_PROJECTS_DIR):
        return dirs
    for entry in os.listdir(CLAUDE_PROJECTS_DIR):
        full = os.path.join(CLAUDE_PROJECTS_DIR, entry)
        if os.path.isdir(full):
            if glob.glob(os.path.join(full, "*.jsonl")):
                dirs.append(full)
    return dirs


def utc_to_local(ts_str):
    """Convert UTC ISO timestamp string to local time with automatic DST."""
    try:
        ts_str = ts_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(ts_str)
        dt_local = dt.astimezone(LOCAL_TZ)
        return dt_local.strftime("%Y-%m-%d %H:%M:%S"), dt_local
    except:
        return "??:??:??", None


def extract_text_content(msg):
    """Extract real text from a message, filtering out tool calls and thinking."""
    if not isinstance(msg, dict):
        return None, None
    content = msg.get("content", "")
    if isinstance(content, str):
        text = content.strip()
        return (text, None) if text else (None, None)
    if isinstance(content, list):
        texts = []
        tool_names = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    t = block.get("text", "").strip()
                    if t:
                        texts.append(t)
                elif block.get("type") == "tool_use":
                    tool_names.append(block.get("name", "unknown"))
        if texts:
            return "\n".join(texts), tool_names if tool_names else None
        elif tool_names:
            return None, tool_names
    return None, None


def extract_session(jsonl_path):
    """Read a .jsonl session file and extract timestamped messages."""
    session_id = os.path.basename(jsonl_path).replace(".jsonl", "")
    entries = []
    with open(jsonl_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if entry.get("type") not in ("user", "assistant"):
                continue
            role = entry.get("type")
            timestamp = entry.get("timestamp", "")
            msg = entry.get("message", {})
            text, tools = extract_text_content(msg)
            if text is None:
                continue
            # Clean system/command noise from user messages
            if role == "user":
                if text.startswith("<local-command") or text.startswith("Base directory for this skill"):
                    continue
                if "<command-name>" in text:
                    cmd_match = re.search(r'<command-name>(/[^<]+)</command-name>', text)
                    if cmd_match:
                        text = f"[slash command: {cmd_match.group(1)}]"
                    else:
                        continue
                if text.startswith("<channel source="):
                    msg_match = re.search(r'>(.*)', text, re.DOTALL)
                    if msg_match:
                        text = f"[telegram] {msg_match.group(1).strip()[:500]}"
                    else:
                        continue
            local_str, _ = utc_to_local(timestamp)
            entries.append({
                "role": role,
                "timestamp_utc": timestamp,
                "timestamp_local": local_str,
                "text": text,
                "tools_used": tools
            })
    return session_id, entries


def write_session_logs(output_dir, session_id, entries):
    """Write .timestamp.md and .timestamp.json for one session."""
    if not entries:
        return False

    user_msgs = [e for e in entries if e["role"] == "user"]
    claude_msgs = [e for e in entries if e["role"] == "assistant"]

    # ── Human-readable MD ──
    lines = []
    lines.append("-- TIMESTAMP LOG --")
    lines.append(f"Session: {session_id}")
    tz_label = str(LOCAL_TZ)
    lines.append(f"Start:   {entries[0]['timestamp_local']} {tz_label}")
    lines.append(f"End:     {entries[-1]['timestamp_local']} {tz_label}")
    lines.append(f"User messages: {len(user_msgs)} | Claude messages: {len(claude_msgs)}")
    lines.append("")

    user_count, claude_count = 0, 0
    for entry in entries:
        local_time = entry["timestamp_local"].split(" ")[1] if " " in entry["timestamp_local"] else entry["timestamp_local"]
        if entry["role"] == "user":
            user_count += 1
            label = f"T{user_count}"
        else:
            claude_count += 1
            label = f"R{claude_count}"
        first_line = entry["text"].split("\n")[0][:200]
        if len(entry["text"]) > 200 or "\n" in entry["text"]:
            first_line += "..."
        lines.append(f"{label:<5} {local_time}  {first_line}")

    md_path = os.path.join(output_dir, f"{session_id}.timestamp.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # ── Machine-readable JSON ──
    session_data = {
        "session_id": session_id,
        "start": entries[0]["timestamp_local"],
        "end": entries[-1]["timestamp_local"],
        "start_utc": entries[0]["timestamp_utc"],
        "end_utc": entries[-1]["timestamp_utc"],
        "timezone": str(LOCAL_TZ),
        "user_message_count": len(user_msgs),
        "claude_message_count": len(claude_msgs),
        "messages": []
    }

    user_count, claude_count = 0, 0
    for entry in entries:
        if entry["role"] == "user":
            user_count += 1
            label = f"T{user_count}"
        else:
            claude_count += 1
            label = f"R{claude_count}"
        session_data["messages"].append({
            "label": label,
            "role": entry["role"],
            "timestamp_local": entry["timestamp_local"],
            "timestamp_utc": entry["timestamp_utc"],
            "text": entry["text"],
            "tools_used": entry["tools_used"]
        })

    json_path = os.path.join(output_dir, f"{session_id}.timestamp.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=2)

    return True


def rebuild_master_index(output_dir):
    """Rebuild MASTER-TIMELINE.md and .json from all existing timestamp logs."""
    all_jsons = sorted(glob.glob(os.path.join(output_dir, "*.timestamp.json")))
    master_entries = []

    for jp in all_jsons:
        with open(jp, "r", encoding="utf-8") as f:
            data = json.load(f)
        first_user = ""
        for m in data.get("messages", []):
            if m["role"] == "user":
                first_user = m["text"][:100]
                break
        master_entries.append({
            "session_id": data["session_id"],
            "start": data["start"],
            "end": data["end"],
            "user_messages": data["user_message_count"],
            "claude_messages": data["claude_message_count"],
            "first_message_preview": first_user
        })

    # JSON
    with open(os.path.join(output_dir, "MASTER-TIMELINE.json"), "w", encoding="utf-8") as f:
        json.dump({
            "generated": datetime.now(timezone.utc).isoformat(),
            "total_sessions": len(master_entries),
            "sessions": master_entries
        }, f, ensure_ascii=False, indent=2)

    # MD
    total_user = sum(s["user_messages"] for s in master_entries)
    total_claude = sum(s["claude_messages"] for s in master_entries)
    now_local = datetime.now(LOCAL_TZ)

    with open(os.path.join(output_dir, "MASTER-TIMELINE.md"), "w", encoding="utf-8") as f:
        f.write(f"# Master Timeline - All Sessions ({LOCAL_TZ})\n\n")
        f.write(f"Generated: {now_local:%Y-%m-%d %H:%M:%S %Z}\n")
        f.write(f"Total sessions: {len(master_entries)}\n")
        f.write(f"Total messages: {total_user} user + {total_claude} claude = {total_user + total_claude}\n\n")
        f.write("| Date | Time Range | User | Claude | Session | First Message |\n")
        f.write("|------|------------|------|--------|---------|---------------|\n")
        for s in master_entries:
            date = s["start"].split(" ")[0]
            t_start = s["start"].split(" ")[1] if " " in s["start"] else "?"
            t_end = s["end"].split(" ")[1] if " " in s["end"] else "?"
            preview = s["first_message_preview"][:60].replace("|", "/")
            f.write(f"| {date} | {t_start}-{t_end} | {s['user_messages']} | {s['claude_messages']} | `{s['session_id'][:8]}` | {preview} |\n")

    return len(master_entries), total_user + total_claude


def sync_project(project_dir, force=False, single=None):
    """Sync timestamp logs for one project directory."""
    output_dir = os.path.join(project_dir, "timestamp-logs")
    os.makedirs(output_dir, exist_ok=True)

    if single:
        jsonl_path = os.path.join(project_dir, f"{single}.jsonl")
        if not os.path.exists(jsonl_path):
            print(f"  Session not found: {single}")
            return 0, 0, 0
        sid, entries = extract_session(jsonl_path)
        write_session_logs(output_dir, sid, entries)
        sessions, total = rebuild_master_index(output_dir)
        return 1, sessions, total

    all_jsonl = glob.glob(os.path.join(project_dir, "*.jsonl"))
    new_count = 0
    for jp in all_jsonl:
        sid = os.path.basename(jp).replace(".jsonl", "")
        json_exists = os.path.exists(os.path.join(output_dir, f"{sid}.timestamp.json"))
        if not force and json_exists:
            continue
        _, entries = extract_session(jp)
        if write_session_logs(output_dir, sid, entries):
            new_count += 1

    sessions, total = rebuild_master_index(output_dir)
    return new_count, sessions, total


# ── MAIN ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    force = "--force" in sys.argv
    single = None
    if "--single" in sys.argv:
        idx = sys.argv.index("--single")
        if idx + 1 < len(sys.argv):
            single = sys.argv[idx + 1]

    project_dirs = find_project_dirs()

    if not project_dirs:
        print("No Claude Code projects found. Nothing to sync.")
        sys.exit(0)

    print(f"Found {len(project_dirs)} project(s).\n")

    for pdir in project_dirs:
        project_name = os.path.basename(pdir)
        new_count, sessions, total = sync_project(pdir, force=force, single=single)
        mode = "force" if force else "incremental"
        print(f"  [{project_name}] Sync ({mode}): {new_count} new. Total: {sessions} sessions, {total} messages.")

    print("\nDone.")
