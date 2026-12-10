#!/usr/bin/env python3
"""dev-loop TUI MVP — stdlib only, no deps.

Monitors the dev-loop work in flight by joining 4 sources of truth that
opensymphony's native TUI conflates:

  1. Linear state (API query, authoritative for "what is the ticket?")
  2. Workspace state (filesystem ~/.opensymphony/workspaces/PROJ-N/, "is there a
     workspace + when was it last touched?")
  3. Worker state (HTTP query to control-plane :2468 if running, "is opensymphony
     actively servicing this ticket?")
  4. Origin branch state (gh API, "is there a branch + commits ahead of main?")

The opensymphony native TUI shows only #3 (workers) which is why "In Progress
disappears" mid-run — Linear (#1) keeps the ticket flagged In Progress but #3
flickers as workers cycle.

Usage:
    LINEAR_API_KEY=lin_api_... python3 ~/.claude/skills/dev-loop/tools/tui.py \\
        --project-id abc123def456 \\
        [--refresh-seconds 5] \\
        [--filter "Todo,In Progress,In Review"]

Press Ctrl+C to exit.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

LINEAR_API = "https://api.linear.app/graphql"
CONTROL_PLANE_URL = "http://127.0.0.1:2468"
WORKSPACES_DIR = Path.home() / ".opensymphony" / "workspaces"
DEFAULT_REPO_DIR = Path.cwd()
DEVLOOP_DIR_NAME = ".dev-loop"


# ── ANSI helpers ─────────────────────────────────────────────────────────────

ANSI_CLEAR = "\033[2J\033[H"
ANSI_HIDE_CURSOR = "\033[?25l"
ANSI_SHOW_CURSOR = "\033[?25h"

C_BOLD = "\033[1m"
C_RESET = "\033[0m"
C_DIM = "\033[2m"
C_GREEN = "\033[32m"
C_YELLOW = "\033[33m"
C_RED = "\033[31m"
C_BLUE = "\033[34m"
C_MAGENTA = "\033[35m"
C_CYAN = "\033[36m"

STATE_COLORS = {
    "Backlog": C_DIM,
    "Todo": C_BLUE,
    "In Progress": C_YELLOW,
    "In Review": C_GREEN,
    "Done": C_DIM + C_GREEN,
    "Canceled": C_DIM,
    "Duplicate": C_DIM,
}


def color_state(state: str) -> str:
    return f"{STATE_COLORS.get(state, '')}{state:<12}{C_RESET}"


# ── Data sources ─────────────────────────────────────────────────────────────


def fetch_linear_tickets(api_key: str, project_id: str, filter_states: list[str]) -> list[dict]:
    states_filter = "[" + ",".join(f'"{s}"' for s in filter_states) + "]"
    query = (
        f'query{{project(id:"{project_id}"){{issues(filter:{{state:{{name:{{in:{states_filter}}}}}}}){{nodes{{'
        f"identifier title state{{name}} updatedAt}}}}}}}}"
    )
    req = urllib.request.Request(
        LINEAR_API,
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": api_key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
        return data["data"]["project"]["issues"]["nodes"]
    except (urllib.error.URLError, KeyError, json.JSONDecodeError) as e:
        return [{"_error": f"Linear API: {type(e).__name__}: {e}"}]


def workspace_state(identifier: str) -> dict:
    """Returns {'exists': bool, 'mtime': float or None, 'file_count': int or None}."""
    p = WORKSPACES_DIR / identifier
    if not p.exists():
        return {"exists": False, "mtime": None, "file_count": None}
    try:
        files = list(p.rglob("*"))
        most_recent = max((f.stat().st_mtime for f in files if f.is_file()), default=0)
        return {"exists": True, "mtime": most_recent, "file_count": len(files)}
    except (PermissionError, OSError):
        return {"exists": True, "mtime": None, "file_count": None}


def worker_active(identifier: str) -> str:
    """Pings opensymphony control-plane; returns one of 'up', 'down', '?'."""
    try:
        req = urllib.request.Request(f"{CONTROL_PLANE_URL}/openapi.json")
        with urllib.request.urlopen(req, timeout=2) as r:
            return "up" if r.status == 200 else "?"
    except urllib.error.URLError:
        return "down"


# ── dev-loop iteration tracker (Phase 5b/5c/6b artifacts) ────────────────────


_AC_HEADING_RE = re.compile(r"^## (AC\d+)\b\s*[—–-]?\s*(.*)$", re.MULTILINE)
# Iterations: match both header form ("Iteration N at ...") and inline form
# that real sub-agents use ("Test result iteration N", "Edit N:", "Hypothesis N:")
_ITER_RE = re.compile(
    r"(?:^Iteration\s+(\d+)\b|\biteration\s+(\d+)\b|^\s*Edit\s+(\d+)\b|^\s*Hypothesis\s+(\d+)\b)",
    re.MULTILINE | re.IGNORECASE,
)
# Results: match both "Test result: PASS" (header form) and
# "Test result iteration N (PASS)" (inline form with parens)
_RESULT_RE = re.compile(
    r"\bTest result(?:\s+iteration\s+\d+)?\s*[:—]?\s*\(?(PASS|FAIL)\b",
    re.MULTILINE | re.IGNORECASE,
)
# Hypothesis: sub-agents sometimes use "Diagnosed root cause:" (Phase 5c template)
# but more often just "Hypothesis:" or "Hypothesis N:"
_HYP_RE = re.compile(
    r"^\s*(?:Diagnosed root cause|Hypothesis(?:\s+\d+)?):\s*(.+?)$",
    re.MULTILINE,
)
# Strong PASS signal: "Total iterations to green: N" — AC closed
_CLOSED_RE = re.compile(r"^\s*Total iterations to green:\s*(\d+)", re.MULTILINE)
_OUTER_MARKER_RE = re.compile(r"\bouter-loop\b", re.IGNORECASE)


def _max_iter_from_matches(matches) -> int | None:
    """Extract max iteration number from _ITER_RE matches (which has 4 alt groups)."""
    nums = []
    for m in matches:
        for g in m.groups():
            if g is not None:
                nums.append(int(g))
                break
    return max(nums) if nums else None


def devloop_iteration_state(identifier: str, repo_dir: Path) -> dict:
    """Read .dev-loop/<ID>-iteration-log.md + stuck.md from repo_dir.

    Returns dict with: active, ac, iteration, last_result, hypothesis,
    closed (bool — AC reported "Total iterations to green"), stuck (bool),
    stuck_msg, mtime, outer_loop (bool).
    """
    dl_dir = repo_dir / DEVLOOP_DIR_NAME
    log = dl_dir / f"{identifier}-iteration-log.md"
    stuck = dl_dir / f"{identifier}-stuck.md"

    state = {
        "active": False,
        "ac": None,
        "iteration": None,
        "last_result": None,
        "hypothesis": None,
        "closed": False,
        "stuck": False,
        "stuck_msg": None,
        "mtime": None,
        "outer_loop": False,
    }

    if stuck.exists():
        state["stuck"] = True
        try:
            stuck_text = stuck.read_text(encoding="utf-8")
            first_heading = next(
                (l for l in stuck_text.splitlines() if l.startswith("## ")), "STUCK"
            )
            state["stuck_msg"] = first_heading.lstrip("# ").strip()[:80]
            state["mtime"] = stuck.stat().st_mtime
        except OSError:
            pass

    if log.exists():
        state["active"] = True
        try:
            text = log.read_text(encoding="utf-8")
            log_mtime = log.stat().st_mtime
            state["mtime"] = max(state["mtime"] or 0, log_mtime)

            ac_matches = list(_AC_HEADING_RE.finditer(text))
            if ac_matches:
                last_ac = ac_matches[-1]
                state["ac"] = last_ac.group(1)
                section_text = text[last_ac.end() :]

                # Closed signal takes precedence — explicit final marker
                closed_match = _CLOSED_RE.search(section_text)
                if closed_match:
                    state["closed"] = True
                    state["iteration"] = int(closed_match.group(1))
                    state["last_result"] = "PASS"
                else:
                    iter_matches = list(_ITER_RE.finditer(section_text))
                    state["iteration"] = _max_iter_from_matches(iter_matches)

                    result_matches = list(_RESULT_RE.finditer(section_text))
                    if result_matches:
                        state["last_result"] = result_matches[-1].group(1).upper()

                hyp_matches = list(_HYP_RE.finditer(section_text))
                if hyp_matches:
                    state["hypothesis"] = hyp_matches[-1].group(1).strip()[:60]

                if _OUTER_MARKER_RE.search(section_text):
                    state["outer_loop"] = True
        except OSError:
            pass

    return state


def render_devloop_panel(active_devloop: list[tuple[str, dict]]) -> str:
    """Render dev-loop iteration tracker rows. Returns '' if no activity."""
    if not active_devloop:
        return ""
    out = []
    out.append(f"\n{C_BOLD}── dev-loop iteration tracker ──{C_RESET}\n")
    out.append(
        f"{C_BOLD}{'ID':<9}{'AC':<8}{'Loop':<6}{'Iter':<8}{'Status':<10}"
        f"{'Hypothesis (last)':<50}{'Updated':<12}{C_RESET}\n"
    )
    out.append(C_DIM + "─" * 110 + C_RESET + "\n")
    for ident, st in active_devloop:
        if st["stuck"]:
            color = C_RED
            status = "STUCK"
        elif st["closed"] or st["last_result"] == "PASS":
            color = C_GREEN
            status = "PASS"
        elif st["last_result"] == "FAIL" and st["iteration"] and st["iteration"] >= 7:
            color = C_YELLOW
            status = "FAIL≥7"
        elif st["last_result"] == "FAIL":
            color = C_RESET
            status = "FAIL"
        else:
            color = C_DIM
            status = "?"
        loop_kind = "outer" if st["outer_loop"] else "inner"
        budget = "/5" if st["outer_loop"] else "/10"
        iter_str = f"{st['iteration'] if st['iteration'] is not None else '-'}{budget}"
        ac_str = st["ac"] or "-"
        hyp = (st["hypothesis"] or "-")[:48]
        upd = format_mtime(st["mtime"])
        line = (
            f"{ident:<9}{ac_str:<8}{loop_kind:<6}{iter_str:<8}"
            f"{color}{status:<10}{C_RESET}{hyp:<50}{upd:<12}\n"
        )
        out.append(line)
        if st["stuck"]:
            out.append(f"  {C_RED}⚠ {st['stuck_msg']}{C_RESET}\n")
    return "".join(out)


# ── Rendering ────────────────────────────────────────────────────────────────


def format_mtime(mtime: float | None) -> str:
    if mtime is None:
        return "-"
    age = time.time() - mtime
    if age < 60:
        return f"{int(age)}s ago"
    if age < 3600:
        return f"{int(age / 60)}m ago"
    if age < 86400:
        return f"{int(age / 3600)}h ago"
    return f"{int(age / 86400)}d ago"


def render_screen(
    tickets: list[dict],
    worker_state: str,
    refresh: int,
    repo_dir: Path,
) -> str:
    out = []
    out.append(ANSI_CLEAR)
    now = time.strftime("%H:%M:%S")
    out.append(
        f"{C_BOLD}dev-loop monitor{C_RESET}  {C_DIM}refresh={refresh}s{C_RESET}  "
        f"{C_DIM}{now}{C_RESET}  {C_DIM}repo={repo_dir}{C_RESET}\n"
    )
    out.append(f"control-plane :2468 = {C_GREEN if worker_state == 'up' else C_RED}{worker_state}{C_RESET}\n")
    out.append("\n")

    if tickets and "_error" in tickets[0]:
        out.append(f"{C_RED}{tickets[0]['_error']}{C_RESET}\n")
        return "".join(out)

    header = (
        f"{C_BOLD}{'ID':<9}{'Linear':<13}{'Workspace':<10}{'Last touch':<12}{'Files':<7}{'Title':<60}{C_RESET}"
    )
    out.append(header + "\n")
    out.append(C_DIM + "─" * 110 + C_RESET + "\n")

    tickets_sorted = sorted(tickets, key=lambda t: (t["state"]["name"], t["identifier"]))
    active_devloop: list[tuple[str, dict]] = []
    for t in tickets_sorted:
        ws = workspace_state(t["identifier"])
        ws_str = (
            f"{C_GREEN}exists{C_RESET}   "
            if ws["exists"]
            else f"{C_DIM}-{C_RESET}        "
        )
        files_str = str(ws["file_count"]) if ws["file_count"] is not None else "-"
        line = (
            f"{t['identifier']:<9}{color_state(t['state']['name'])}{ws_str}"
            f"{format_mtime(ws['mtime']):<12}{files_str:<7}{t['title'][:60]}\n"
        )
        out.append(line)

        dl = devloop_iteration_state(t["identifier"], repo_dir)
        if dl["active"] or dl["stuck"]:
            active_devloop.append((t["identifier"], dl))

    out.append(render_devloop_panel(active_devloop))

    out.append("\n")
    out.append(
        f"{C_DIM}{len(tickets)} tickets · {len(active_devloop)} dev-loop active · "
        f"Ctrl+C to exit{C_RESET}\n"
    )
    return "".join(out)


# ── Main loop ────────────────────────────────────────────────────────────────


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project-id", required=True, help="Linear project short id (e.g., abc123def456)")
    ap.add_argument("--refresh-seconds", type=int, default=5, help="Poll interval (default: 5)")
    ap.add_argument(
        "--filter",
        default="Todo,In Progress,In Review",
        help="Comma-separated Linear states to display (default: 'Todo,In Progress,In Review')",
    )
    ap.add_argument(
        "--repo-dir",
        type=Path,
        default=DEFAULT_REPO_DIR,
        help="Path to project repo for .dev-loop/ tracker (default: cwd)",
    )
    args = ap.parse_args()

    api_key = os.environ.get("LINEAR_API_KEY")
    if not api_key:
        print("ERROR: set LINEAR_API_KEY env var (e.g., source ~/.zshrc)", file=sys.stderr)
        sys.exit(1)

    filter_states = [s.strip() for s in args.filter.split(",")]

    sys.stdout.write(ANSI_HIDE_CURSOR)
    sys.stdout.flush()
    try:
        while True:
            tickets = fetch_linear_tickets(api_key, args.project_id, filter_states)
            worker = worker_active("")
            sys.stdout.write(render_screen(tickets, worker, args.refresh_seconds, args.repo_dir))
            sys.stdout.flush()
            time.sleep(args.refresh_seconds)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(ANSI_SHOW_CURSOR + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
