"""Generate a visual progress report for Carbon's memory safety effort.

Combines local proposal roadmap and soundness-gap state with live read-only
GitHub PR status (`gh api graphql`) into a box-based progress summary across:
  1. Non-safety prerequisite proposals (drafted, sent for review, active in
     review vs. needs update, merged).
  2. Soundness gaps grouped by required resolution layer (resolved, partially
     resolved, open).
  3. Safety proposals, including #8118, #8363, P1-P21b, and the optional
     post-P13 variance proposal (excluding the non-proposal plain PR TC).
"""

__copyright__ = """
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
PROCESS_DIR = REPO_ROOT / "docs/design/safety/process"
GAPS_DIR = PROCESS_DIR / "gaps"
NON_SAFETY_PATH = PROCESS_DIR / "non_safety_proposals.md"
ROADMAP_PATH = PROCESS_DIR / "proposal_roadmap.md"

GH_OWNER = "carbon-language"
GH_REPO = "carbon-lang"

# Non-safety prerequisite PRs not yet in the Prerequisites table of
# non_safety_proposals.md (for example, draft PRs tracked as safety
# dependencies). Deduplicated automatically if later added to the table.
EXTRA_NON_SAFETY_PRS: tuple[int, ...] = (8336, 8161)

# PRs listed in non_safety_proposals.md that belong under Safety proposals in
# this report.
SAFETY_PR_OVERRIDES: frozenset[int] = frozenset({8363})

# Bot logins ignored when checking whether a review thread awaits author edits.
BOT_LOGINS: frozenset[str] = frozenset({"CarbonInfraBot", "github-actions"})

FILLED = "■"
HALF = "◧"
EMPTY = "□"


@dataclass(frozen=True)
class PrState:
    number: int
    title: str
    state: str
    is_draft: bool
    review_decision: str | None
    needs_update: bool

    @property
    def drafted(self) -> bool:
        return self.state in ("OPEN", "MERGED")

    @property
    def sent_for_review(self) -> bool:
        return self.state == "MERGED" or (
            self.state == "OPEN" and not self.is_draft
        )

    @property
    def active_in_review(self) -> bool:
        return self.state == "OPEN" and not self.is_draft

    @property
    def merged(self) -> bool:
        return self.state == "MERGED"


@dataclass(frozen=True)
class ProposalEntry:
    label: str
    pr_number: int | None


def parse_non_safety_prerequisites() -> list[ProposalEntry]:
    text = NON_SAFETY_PATH.read_text(encoding="utf-8")
    section = text.split("## Prerequisites to the safety DAG")[1].split(
        "### Prerequisite details"
    )[0]
    entries: list[ProposalEntry] = []
    seen_prs: set[int] = set()
    for line in section.splitlines():
        m = re.match(r"^\|\s*`([^`]+)`\s*\|", line)
        if not m:
            continue
        ident = m.group(1).strip()
        pr_m = re.fullmatch(r"#(\d+)", ident)
        if pr_m:
            num = int(pr_m.group(1))
            if num in SAFETY_PR_OVERRIDES:
                continue
            seen_prs.add(num)
            entries.append(ProposalEntry(label=ident, pr_number=num))
        else:
            entries.append(ProposalEntry(label=ident, pr_number=None))
    for num in EXTRA_NON_SAFETY_PRS:
        if num not in seen_prs and num not in SAFETY_PR_OVERRIDES:
            seen_prs.add(num)
            entries.append(ProposalEntry(label=f"#{num}", pr_number=num))
    return entries


def parse_safety_proposals() -> list[ProposalEntry]:
    text = ROADMAP_PATH.read_text(encoding="utf-8")
    section = text.split("## Proposal summary table")[1].split(
        "## Cross-cutting incremental-landing plan"
    )[0]
    entries: list[ProposalEntry] = []
    seen_prs: set[int] = set()
    pattern = re.compile(
        r"^\|\s*`([^`]+)`\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|"
    )
    for line in section.splitlines():
        m = pattern.match(line)
        if not m:
            continue
        pid = m.group(1).strip()
        layer = m.group(2).strip()
        title = m.group(4).strip()
        if layer not in ("L0", "L1", "L2", "L3", "L4"):
            continue
        pr_m = re.search(r"#(\d+)", title)
        pr_num = int(pr_m.group(1)) if pr_m else None
        if pr_num is not None:
            seen_prs.add(pr_num)
        entries.append(ProposalEntry(label=pid, pr_number=pr_num))
    for num in sorted(SAFETY_PR_OVERRIDES):
        if num not in seen_prs:
            entries.append(ProposalEntry(label=f"#{num}", pr_number=num))
    if "Optional post-`P13` proposal" in text:
        entries.append(ProposalEntry(label="Post-P13 variance", pr_number=None))
    return entries


def query_github_prs(
    pr_numbers: list[int],
) -> tuple[dict[int, PrState], str | None]:
    if not pr_numbers:
        return {}, None
    fields = "\n".join(
        f"    p{n}: pullRequest(number: {n}) {{ ...prFields }}"
        for n in sorted(set(pr_numbers))
    )
    query = f"""
query {{
  repository(owner: "{GH_OWNER}", name: "{GH_REPO}") {{
{fields}
  }}
}}
fragment prFields on PullRequest {{
  number
  title
  state
  isDraft
  reviewDecision
  author {{ login }}
  commits(last: 1) {{ nodes {{ commit {{ committedDate }} }} }}
  reviewThreads(first: 100) {{
    nodes {{
      isResolved
      isOutdated
      comments(last: 1) {{
        nodes {{
          author {{ login }}
          createdAt
        }}
      }}
    }}
  }}
}}
"""
    try:
        proc = subprocess.run(
            ["gh", "api", "graphql", "-f", f"query={query}"],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {}, f"gh invocation failed: {exc}"

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip().splitlines()
        msg = err[0] if err else f"exit code {proc.returncode}"
        return {}, f"gh api failed: {msg}"

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return {}, f"gh returned invalid JSON: {exc}"

    repo_data = payload.get("data", {}).get("repository", {})
    results: dict[int, PrState] = {}
    for pr in repo_data.values():
        if not pr:
            continue
        author = (pr.get("author") or {}).get("login", "")
        commits = pr.get("commits", {}).get("nodes", [])
        last_commit = commits[-1]["commit"]["committedDate"] if commits else ""
        threads = pr.get("reviewThreads", {}).get("nodes", [])
        needs_update = pr.get("reviewDecision") == "CHANGES_REQUESTED"
        if not needs_update:
            for th in threads:
                if th.get("isResolved"):
                    continue
                comments = th.get("comments", {}).get("nodes", [])
                if not comments:
                    continue
                last = comments[-1]
                commenter = (last.get("author") or {}).get("login", "")
                if commenter == author or commenter in BOT_LOGINS:
                    continue
                if (
                    not th.get("isOutdated")
                    or last.get("createdAt", "") > last_commit
                ):
                    needs_update = True
                    break
        results[pr["number"]] = PrState(
            number=pr["number"],
            title=pr["title"],
            state=pr["state"],
            is_draft=bool(pr["isDraft"]),
            review_decision=pr.get("reviewDecision"),
            needs_update=needs_update,
        )
    return results, None


def detect_gap_statuses() -> tuple[set[int], set[int]]:
    resolved: set[int] = set()
    partial: set[int] = set()
    partial_patterns = (
        re.compile(r"\*\*Progress\s*\("),
        re.compile(r"\*\*Status\b[^\n]*resolved", re.I),
        re.compile(r"\(resolved\b", re.I),
        re.compile(r"\(Gap\s+#\d+,\s*landed\b", re.I),
    )
    for path in sorted(GAPS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        for sec in re.split(r"(?m)^## ", text)[1:]:
            hdr = sec.splitlines()[0]
            m = re.match(r"(\d+)\.\s+", hdr)
            if not m:
                continue
            num = int(m.group(1))
            if path.name == "resolved.md":
                resolved.add(num)
            elif any(pat.search(sec) for pat in partial_patterns):
                partial.add(num)
    return resolved, partial


def parse_gaps_by_layer() -> list[tuple[str, list[int], list[int], list[int]]]:
    text = ROADMAP_PATH.read_text(encoding="utf-8")
    summary_sec = text.split("## Proposal summary table")[1].split(
        "## Cross-cutting incremental-landing plan"
    )[0]
    prop_layer: dict[str, str] = {}
    for line in summary_sec.splitlines():
        m = re.match(r"^\|\s*`([^`]+)`\s*\|\s*([^|]+)\|", line)
        if m:
            prop_layer[m.group(1).strip()] = m.group(2).strip()

    retro_sec = text.split("## Complete `soundness_gaps.md` triage")[1].split(
        "### Full triage table"
    )[0]
    tier_map: dict[int, str] = {}
    cur_tier: str | None = None
    for line in retro_sec.splitlines():
        if line.startswith("### Tier 1"):
            cur_tier = "L1"
        elif line.startswith("### Tier 2"):
            cur_tier = "L2"
        elif line.startswith("### Tier 3"):
            cur_tier = None
        m = re.match(r"^\|\s*(#[^|]+)\|", line)
        if m and cur_tier:
            for g in re.findall(r"#(\d+)", m.group(1)):
                tier_map[int(g)] = cur_tier

    resolved_set, partial_set = detect_gap_statuses()
    layer_order = {"L1": 1, "L2": 2, "L3": 3, "L4": 4}
    buckets: dict[str, dict[str, list[int]]] = defaultdict(
        lambda: {"R": [], "P": [], "U": []}
    )

    triage_sec = text.split("### Full triage table")[1]
    triage_re = re.compile(
        r"^\|\s*#(\d+)\s*\|\s*([^|]+)\|\s*`([^`]+)`\s*\|\s*([^|]+)\|"
    )
    for line in triage_sec.splitlines():
        m = triage_re.match(line)
        if not m:
            continue
        gnum = int(m.group(1))
        primary = m.group(3).strip()
        triage = m.group(4).strip()
        if triage == "Resolved" or gnum in resolved_set:
            st = "R"
        elif gnum in partial_set:
            st = "P"
        else:
            st = "U"

        if triage == "Documented Open":
            bucket = "Deferred"
        else:
            pl = prop_layer[primary]
            tl = tier_map.get(gnum)
            if tl and layer_order[tl] < layer_order[pl]:
                bucket = tl
            else:
                bucket = pl
        buckets[bucket][st].append(gnum)

    ordered = [
        ("Layer 1 (P1-P6b)", "L1"),
        ("Layer 2 (P7-P14)", "L2"),
        ("Layer 3 (P15-P18, P21a)", "L3"),
        ("Layer 4 (P19-P20, P21b)", "L4"),
        ("Deferred (documented open)", "Deferred"),
    ]
    return [
        (
            label,
            sorted(buckets[key]["R"]),
            sorted(buckets[key]["P"]),
            sorted(buckets[key]["U"]),
        )
        for label, key in ordered
    ]


def format_proposal_block(
    title: str,
    entries: list[ProposalEntry],
    pr_states: dict[int, PrState],
    offline: bool,
) -> tuple[list[str], list[str]]:
    total = len(entries)
    if offline:
        drafted = [e for e in entries if e.pr_number is not None]
        lines = [
            f"{title} ({total} planned; "
            "offline -- PR review/merge state skipped)",
            f"  {'Drafted (PR exists)':<27} ({len(drafted)}/{total})"
            f"  {FILLED * len(drafted)}{EMPTY * (total - len(drafted))}",
        ]
        return lines, []

    drafted = [
        e
        for e in entries
        if e.pr_number in pr_states and pr_states[e.pr_number].drafted
    ]
    sent = [
        e
        for e in entries
        if e.pr_number in pr_states and pr_states[e.pr_number].sent_for_review
    ]
    active = [
        e
        for e in entries
        if e.pr_number in pr_states and pr_states[e.pr_number].active_in_review
    ]
    in_review = [
        e
        for e in active
        if e.pr_number is not None and not pr_states[e.pr_number].needs_update
    ]
    needs_update = [
        e
        for e in active
        if e.pr_number is not None and pr_states[e.pr_number].needs_update
    ]
    merged = [
        e
        for e in entries
        if e.pr_number in pr_states and pr_states[e.pr_number].merged
    ]

    def row(label: str, done: int, denom: int) -> str:
        count = f"({done}/{denom})"
        boxes = f"{FILLED * done}{EMPTY * (denom - done)}"
        return f"  {label:<27} {count:<8} {boxes}"

    lines = [
        f"{title} ({total} planned)",
        row("Drafted", len(drafted), total),
        row("Sent for review", len(sent), total),
        row("Active in review / update", len(in_review), len(active)),
        row("Merged", len(merged), total),
    ]
    notes: list[str] = []
    if needs_update:
        labels = ", ".join(e.label for e in needs_update)
        notes.append(f"{title} needing feedback update: {labels}")
    return lines, notes


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print Carbon memory safety progress report."
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Skip GitHub queries and report local roadmap/gap counts only.",
    )
    parser.add_argument(
        "--details",
        action="store_true",
        help="Include per-proposal and per-layer gap lists below the summary.",
    )
    args = parser.parse_args()

    non_safety = parse_non_safety_prerequisites()
    safety = parse_safety_proposals()
    gap_layers = parse_gaps_by_layer()

    all_pr_nums = [
        e.pr_number for e in non_safety + safety if e.pr_number is not None
    ]
    offline = args.offline
    gh_err: str | None = None
    pr_states: dict[int, PrState] = {}
    if not offline:
        pr_states, gh_err = query_github_prs(all_pr_nums)
        if gh_err:
            offline = True

    print(
        f"Legend: {FILLED} done / in review, {HALF} partial, "
        f"{EMPTY} remaining / needs update"
    )
    if gh_err:
        print(f"Warning: {gh_err}; falling back to --offline mode.")
    print()

    ns_lines, ns_notes = format_proposal_block(
        "Non-safety prerequisite proposals", non_safety, pr_states, offline
    )
    for line in ns_lines:
        print(line)
    print()

    tot_r = sum(len(r) for _, r, _, _ in gap_layers)
    tot_p = sum(len(p) for _, _, p, _ in gap_layers)
    tot_u = sum(len(u) for _, _, _, u in gap_layers)
    tot_g = tot_r + tot_p + tot_u
    print(
        f"Soundness gaps by required resolution layer "
        f"({tot_g} total: {tot_r} resolved, {tot_p} partial, {tot_u} open)"
    )
    for label, r, p, u in gap_layers:
        tot = len(r) + len(p) + len(u)
        count = f"({len(r)}+{len(p)}/{tot})"
        boxes = f"{FILLED * len(r)}{HALF * len(p)}{EMPTY * len(u)}"
        print(f"  {label:<27} {count:<8} {boxes}")
    print()

    s_lines, s_notes = format_proposal_block(
        "Safety proposals", safety, pr_states, offline
    )
    for line in s_lines:
        print(line)

    notes = ns_notes + s_notes
    if notes:
        print()
        for note in notes:
            print(f"Note: {note}")

    if args.details:
        print("\n--- Details ---")
        print(
            "Non-safety:",
            ", ".join(e.label for e in non_safety),
        )
        print(
            "Safety:",
            ", ".join(e.label for e in safety),
        )
        for label, r, p, u in gap_layers:
            print(f"{label}: R={r} P={p} U={u}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
