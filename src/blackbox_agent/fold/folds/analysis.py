"""The `analysis` slice (viewer/CONTRACT.md §17): the Analysis tab's rows (the tab Reports became).

Zach, 2026-11-24: "Lets rename Reports to Analysis. And then within there we have reports as one type of analysis but I
can also just have like plain markdown files I write, etc."

One row per file that analyses the box, newest change first. Every `report_files` row (§3.2, the S0 fold's list: the
landing and proposal pages, `reports/*.html`, the site's charts, PROGRESS.md, decision records, `ablations/*.md`), plus
`analysis/**` (.md and .html), the `.md` files beside the reports (`reports/*.md`) and every proposal round
(`proposals/**`, .md and .html; a round folder's README.md is its summary, so it is a row there). Each row adds:

- `type`: `report` (an HTML page or a chart), `study` (a study file, `ablations/*.md`), `proposal` (a file under
  `proposals/`), or `markdown` (any other .md: a note someone wrote, the progress digest, a decision record). The tab's
  facet.

WHY proposals/ (Zach, /rate bad 2026-11-28: "all reports related to the tracks should show up in analysis!"):
like_keras_agent kept two proposal rounds as Markdown in proposals/<topic>/ (README.md + P1..P5) and the tab showed none.
- `_note`: a Markdown file's whole text (the side panel opens it in the Obsidian-parity viewer); `title` from its first
  `# ` heading when the row had only a file name.
- `url`: the file on the box's repo at the commit read (`about.url` + `/blob/<sha>/<path>`), when the box names its repo.

The `reports` count and `report_files` stay as they are (old pages read them). Absent never: a box with no such file
has `[]`, and the tab says how to add one.
"""

from __future__ import annotations

import math
import posixpath
import re
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _notes  # noqa: E402


def type_of(path: str) -> str:
    if path.startswith("proposals/"):
        return "proposal"
    if path.endswith(".md"):
        return "study" if re.match(r"^ablations/[^/]+\.md$", path) else "markdown"
    return "report"


# WHY not these folders: a proposal round's vendored parts and built pages are not proposals (scene_db_agent commits
# proposals/pages/vendor/data-ui/LICENSES.md; its proposals/pages/out/v1..v5 is a build). blackbox check's
# hidden-analysis lint (package lint.py BUILT) skips the same set.
BUILT = {"vendor", "node_modules", "out", "build", "dist"}


def is_proposal(path: str) -> bool:
    """A committed proposal file: proposals/** .md or .html, no dot file, dot folder, vendored part or build on the way."""
    parts = PurePosixPath(path).parts
    return (path.startswith("proposals/") and path.endswith((".md", ".html"))
            and not any(part.startswith(".") for part in parts) and not BUILT.intersection(parts[:-1]))


def html_path(note: str, value: object, files: set[str]) -> str | None:
    """Resolve the authored front matter against the note, inside the committed site."""
    if not isinstance(value, str) or re.search(r"[:\\?#%\x00-\x1f]", value) or value.startswith("/"):
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(note), value))
    return path if path.startswith("site/") and path.endswith(".html") and path in files else None


def fold(facts: dict):
    t = facts["tree"]
    state = facts["state"]
    rows = [dict(r) for r in state.get("report_files") or []]
    have = {r["path"] for r in rows}
    extra = [p for p in t.files if (p.startswith("analysis/") and p.endswith((".md", ".html")) and "/." not in p
                                    and not PurePosixPath(p).name.startswith(".") and PurePosixPath(p).name != "README.md")
             or re.match(r"^reports/[^/]+\.md$", p) or is_proposal(p)]
    added = {}
    for path in sorted(set(extra) - have):
        last = t.last_change(path) or {}
        added[path] = first_addition(t, path)
        kind = (("proposal round" if PurePosixPath(path).name == "README.md" else "proposal") if is_proposal(path)
                else "analysis note" if path.endswith(".md") else "report")
        rows.append({"path": path, "kind": kind,
                     "title": PurePosixPath(path).name, "date": last.get("date"), "sha": last.get("sha"),
                     "format": PurePosixPath(path).suffix.lstrip(".") or None, "added": added[path][0] if added[path] else None})
    repo = (state.get("about") or {}).get("url")
    for r in rows:
        r["id"] = r["path"]
        r["type"] = type_of(r["path"])
        if r["path"].endswith(".md"):
            text = t.text(r["path"]) or ""
            fields, body = _notes.front_matter(text)
            heading = _notes.first_heading(body)
            if r["path"].startswith("analysis/"):
                rich = html_path(r["path"], dict(fields).get("html"), t.fileset)
                if rich:
                    r.update(type="report", kind="report", _report=rich)
            if heading and r.get("title") in (None, PurePosixPath(r["path"]).name):
                r["title"] = heading
            r["_note"] = text
        elif r["format"] in ("html", "svg"):
            r["_report"] = r["path"]
        r["url"] = f"{repo.rstrip('/')}/blob/{t.sha}/{r['path']}" if repo else None
    rows.sort(key=lambda r: (-when(r.get("date")), r["path"]))  # report_files' order: newest change first, then the path
    record_additions(t, state.get("activity"), rows, added)
    return rows


def first_addition(t, path: str) -> list[str] | None:
    history = t.git("log", t.sha, "--diff-filter=A", "--format=%cI%x1f%h%x1f%an", "--", path).splitlines()
    return history[-1].split("\x1f", 2) if history else None


def record_additions(t, activity: dict | None, rows: list[dict], added: dict) -> None:
    if not activity or not isinstance(activity.get("recent"), list):
        return
    events = []
    for row in rows:
        if row["kind"] != "report":
            continue
        path = row["path"]
        first = added[path] if path in added else first_addition(t, path)
        if first is None:
            continue
        date, commit, who = first
        events.append({"t": date, "day": date[:10], "kind": "analysis added", "what": row["title"],
                       "who": who, "commit": commit, "path": path,
                       "solution": None, "verdict": None, "objective": None})
    if events:
        # WHY use the file's addition commit so edits do not create another event or change its date.
        activity["recent"] = sorted(activity["recent"] + events, key=lambda row: -when(row["t"]))
        activity["rows"] += len(events)


def when(iso: str | None) -> float:
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() if iso else -math.inf
    except ValueError:
        return -math.inf
