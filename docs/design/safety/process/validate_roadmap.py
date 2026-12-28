"""Mechanical validator and live size calculator for proposal_roadmap.md.

Checks DAG acyclicity, transitive reduction, prerequisite alignment, exact
100% H2/H3 heading-ownership partition across docs/design/safety/*.md, exact
decisions/ packet coverage (title, anchor, per-packet Agent analysis, and
decision counts), absence of brittle L### line locators or hardcoded line
counts, and soundness-gap symmetry across cards/tables/tiers.

Pass --sizes to print live per-proposal line counts, estimated PR sizes, and
advisory sizing/decision-density flags computed directly from disk.
"""

__copyright__ = """
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""

import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
SAFETY_DIR = REPO_ROOT / "docs/design/safety"
DECISIONS_DIR = SAFETY_DIR / "decisions"
ROADMAP_PATH = SAFETY_DIR / "process/proposal_roadmap.md"

PROPOSAL_SKELETON_LINES = 135
DEFAULT_INCREMENTAL_DIFF_ESTIMATE = 25

# Approximate incremental cross-doc diff budgets (lines added/edited in
# earlier safety docs and non-safety /docs/design/ docs).
INCREMENTAL_DIFF_ESTIMATES: dict[str, int] = {
    "P0": 0,
    "P1": 40,
    "P2": 25,
    "P3": 25,
    "P4": 25,
    "P5": 35,
    "P6a": 20,
    "P6b": 20,
    "P6c": 145,
    "P7": 35,
    "P8": 25,
    "P9": 15,
    "P10": 25,
    "P11a": 55,
    "P11b": 155,
    "P11c": 140,
    "P12a": 35,
    "P12b": 20,
    "P13": 55,
    "P14": 40,
    "P15": 30,
    "P16": 30,
    "P21a": 165,
    "P17": 45,
    "P18": 30,
    "P19": 55,
    "P20": 30,
    "P21b": 15,
    "TC": 5,
}

# Proposals publishing standalone Alternatives considered sub-slices from an
# earlier proposal's decision packet: (estimated_lines, high_lines).
SLICED_ALTERNATIVES_ESTIMATES: dict[str, tuple[int, int]] = {
    "P21a": (50, 65),
}

# Patterns banned in proposal_roadmap.md so it stays purely declarative.
# L0..L4 are layer tags and remain allowed.
LINE_LOCATOR_RE = re.compile(r"\bL(?:[5-9]|[1-9]\d+)(?:-\d+)?\b")
MD_LINE_COLON_RE = re.compile(r"\b[A-Za-z0-9_.-]+\.md:\d+\b")
HARDCODED_LINE_COUNT_RE = re.compile(r"\b\d+L\b")


@dataclass(frozen=True)
class TriageRow:
    readiness: str
    primary: str
    triage: str
    secondary: tuple[str, ...]
    retro: str


@dataclass(frozen=True)
class SectionInfo:
    level: int
    title: str
    anchor: str
    lines: int


@dataclass(frozen=True)
class DocInfo:
    name: str
    total_lines: int
    preamble_lines: int
    sections: tuple[SectionInfo, ...]
    h4_count: int


@dataclass(frozen=True)
class DecisionPacket:
    file: str
    title: str
    anchor: str
    lines: int
    has_agent_analysis: bool


@dataclass(frozen=True)
class CoverageRow:
    file: str
    title: str
    anchor: str
    ledger_status: str
    agent_analysis: str
    owner: str
    handling: str


def strip_markdown_formatting(heading: str) -> str:
    """Convert Markdown heading text to plain text matching GitHub anchors."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
    parts = re.split(r"(`[^`]*`)", text)
    out: list[str] = []
    for part in parts:
        if part.startswith("`") and part.endswith("`"):
            out.append(part[1:-1])
        else:
            part = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", part)
            part = re.sub(r"\*+([^*]+)\*+", r"\1", part)
            out.append(part)
    return "".join(out)


def slugify_headings(headings: list[str]) -> list[tuple[str, str]]:
    """Compute GitHub-style anchor slugs, disambiguating duplicate headings."""
    counts: dict[str, int] = {}
    result: list[tuple[str, str]] = []
    for heading in headings:
        plain = strip_markdown_formatting(heading).strip().lower()
        cleaned = re.sub(r"[^a-z0-9 _-]", "", plain)
        base = cleaned.replace(" ", "-")
        if base in counts:
            counts[base] += 1
            anchor = f"{base}-{counts[base]}"
        else:
            counts[base] = 0
            anchor = base
        result.append((heading, anchor))
    return result


def iter_non_code_lines(lines: list[str]) -> list[tuple[int, str]]:
    """Return 0-based (index, line) pairs outside fenced code blocks."""
    result: list[tuple[int, str]] = []
    fence_char: str | None = None
    fence_len = 0
    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        if fence_char is None:
            m = re.match(r"^(`{3,}|~{3,})", stripped)
            if m:
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                continue
            result.append((idx, line))
        else:
            if re.match(
                rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped
            ):
                fence_char = None
                fence_len = 0
    return result


def parse_doc_sections(path: Path) -> DocInfo:
    """Parse a safety doc into preamble + non-TOC H2/H3 section spans."""
    lines = path.read_text(encoding="utf-8").splitlines()
    all_headings: list[str] = []
    meta: list[tuple[int, int, str]] = []
    h4_count = 0
    for idx, line in iter_non_code_lines(lines):
        m = re.match(r"^(#{2,6})\s+(.*)$", line)
        if not m:
            continue
        level = len(m.group(1))
        title = m.group(2).strip()
        all_headings.append(title)
        meta.append((level, idx, title))
        if level == 4:
            h4_count += 1

    slugged = slugify_headings(all_headings)
    h23: list[tuple[int, int, str, str]] = [
        (level, idx, title, anchor)
        for (level, idx, title), (_, anchor) in zip(meta, slugged)
        if level in (2, 3) and title != "Table of contents"
    ]
    if not h23:
        return DocInfo(
            name=path.name,
            total_lines=len(lines),
            preamble_lines=len(lines),
            sections=(),
            h4_count=h4_count,
        )

    preamble_lines = h23[0][1]
    sections: list[SectionInfo] = []
    for i, (level, start, title, anchor) in enumerate(h23):
        end = h23[i + 1][1] if i + 1 < len(h23) else len(lines)
        sections.append(
            SectionInfo(
                level=level,
                title=title,
                anchor=anchor,
                lines=end - start,
            )
        )
    return DocInfo(
        name=path.name,
        total_lines=len(lines),
        preamble_lines=preamble_lines,
        sections=tuple(sections),
        h4_count=h4_count,
    )


def parse_decision_packets(
    decision_files: list[Path],
) -> dict[tuple[str, str], DecisionPacket]:
    """Parse every non-TOC H2 packet from docs/design/safety/decisions/*.md."""
    packets: dict[tuple[str, str], DecisionPacket] = {}
    for path in decision_files:
        lines = path.read_text(encoding="utf-8").splitlines()
        all_headings: list[str] = []
        meta: list[tuple[int, int, str]] = []
        for idx, line in iter_non_code_lines(lines):
            m = re.match(r"^(#{2,6})\s+(.*)$", line)
            if not m:
                continue
            all_headings.append(m.group(2).strip())
            meta.append((len(m.group(1)), idx, m.group(2).strip()))

        slugged = slugify_headings(all_headings)
        h2s = [
            (idx, title, anchor)
            for (level, idx, title), (_, anchor) in zip(meta, slugged)
            if level == 2 and title != "Table of contents"
        ]
        for i, (start, title, anchor) in enumerate(h2s):
            end = h2s[i + 1][0] if i + 1 < len(h2s) else len(lines)
            body = "\n".join(lines[start:end])
            packets[(path.name, title)] = DecisionPacket(
                file=path.name,
                title=title,
                anchor=anchor,
                lines=end - start,
                has_agent_analysis="### Agent analysis" in body,
            )
    return packets


def check_no_line_numbers(text: str, errors: list[str]) -> None:
    """Reject L### line locators, .md:NNN citations, and hardcoded NNNL."""
    lines = text.splitlines()
    for idx, line in iter_non_code_lines(lines):
        lineno = idx + 1
        for m in LINE_LOCATOR_RE.finditer(line):
            errors.append(
                f"Brittle line locator `{m.group(0)}` at roadmap L{lineno}"
            )
        for m in MD_LINE_COLON_RE.finditer(line):
            errors.append(
                f"Brittle .md:line locator `{m.group(0)}` at roadmap L{lineno}"
            )
        for m in HARDCODED_LINE_COUNT_RE.finditer(line):
            errors.append(
                f"Hardcoded line count `{m.group(0)}` at roadmap L{lineno}"
            )


def parse_mermaid(
    text: str,
) -> tuple[set[str], list[tuple[str, str]], list[tuple[str, str]]]:
    match = re.search(r"```mermaid\n(.*?)\n```", text, re.S)
    if not match:
        raise ValueError("Missing ```mermaid``` block in proposal_roadmap.md")
    block = match.group(1)
    nodes = set(re.findall(r"^\s+([A-Za-z0-9_]+)\[", block, re.M))
    solid = re.findall(
        r"^\s+([A-Za-z0-9_]+)\s+-->\s+([A-Za-z0-9_]+)", block, re.M
    )
    dashed = re.findall(
        r"^\s+([A-Za-z0-9_]+)\s+-\.->\s+([A-Za-z0-9_]+)", block, re.M
    )
    return nodes, solid, dashed


def check_dag(
    nodes: set[str],
    solid: list[tuple[str, str]],
    dashed: list[tuple[str, str]],
    errors: list[str],
) -> dict[str, set[str]]:
    adj: dict[str, set[str]] = defaultdict(set)
    for u, v in solid:
        if u not in nodes or v not in nodes:
            errors.append(f"DAG solid edge uses unknown node: {u} --> {v}")
        adj[u].add(v)
    all_adj: dict[str, set[str]] = defaultdict(set)
    for u, v in solid + dashed:
        if u not in nodes or v not in nodes:
            errors.append(f"DAG edge uses unknown node: {u} -> {v}")
        all_adj[u].add(v)

    color: dict[str, int] = {}

    def dfs(node: str) -> None:
        color[node] = 1
        for nxt in all_adj[node]:
            state = color.get(nxt, 0)
            if state == 1:
                errors.append(f"DAG cycle detected on edge {node} -> {nxt}")
            elif state == 0:
                dfs(nxt)
        color[node] = 2

    for node in sorted(nodes):
        if color.get(node, 0) == 0:
            dfs(node)

    for u, v in solid:
        seen: set[str] = set()
        stack = [u]
        while stack:
            cur = stack.pop()
            for nxt in adj[cur]:
                if (cur, nxt) == (u, v):
                    continue
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        if v in seen:
            errors.append(
                f"Redundant solid DAG edge (not reduced): {u} --> {v}"
            )

    return adj


def norm_node(pid: str) -> str:
    return f"PR{pid[1:]}" if pid.startswith("#") else pid


def parse_summary_table(
    text: str,
) -> tuple[list[str], dict[str, dict[str, str]]]:
    section = text.split("## Proposal summary table")[1].split(
        "## Cross-cutting incremental-landing plan"
    )[0]
    order: list[str] = []
    rows: dict[str, dict[str, str]] = {}
    pattern = re.compile(
        r"^\|\s*`([^`]+)`\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|"
        r"\s*([^|]+)\|\s*([^|]+)\|$"
    )
    for line in section.splitlines():
        match = pattern.match(line)
        if match:
            pid = match.group(1).strip()
            order.append(pid)
            rows[pid] = {
                "layer": match.group(2).strip(),
                "prereqs": match.group(3).strip(),
                "title": match.group(4).strip(),
                "decisions": match.group(5).strip(),
                "primary_gaps": match.group(6).strip(),
            }
    return order, rows


def parse_seeding_table(text: str) -> dict[str, str]:
    section = text.split("### Safety design docs (`docs/design/safety/`)")[
        1
    ].split("### Non-safety `/docs/design/` updates")[0]
    seeding: dict[str, str] = {}
    pattern = re.compile(r"^\|\s*\[([^\]]+)\]\([^)]+\)\s*\|\s*`([^`]+)`")
    for line in section.splitlines():
        m = pattern.match(line)
        if m:
            seeding[m.group(1).strip()] = m.group(2).strip()
    return seeding


def parse_triage_table(text: str) -> dict[int, TriageRow]:
    section = text.split("### Full triage table")[1]
    rows: dict[int, TriageRow] = {}
    pattern = re.compile(
        r"^\|\s*#(\d+)\s*\|\s*([^|]+)\|\s*`([^`]+)`\s*\|\s*([^|]+)\|"
        r"\s*([^|]+)\|\s*([^|]+)\|\s*(.*)\|$"
    )
    for line in section.splitlines():
        match = pattern.match(line)
        if match:
            gnum = int(match.group(1))
            rows[gnum] = TriageRow(
                readiness=match.group(2).strip(),
                primary=match.group(3).strip(),
                triage=match.group(4).strip(),
                secondary=tuple(re.findall(r"`([^`]+)`", match.group(5))),
                retro=match.group(6).strip(),
            )
    return rows


def extract_direct_prereqs(prereq_text: str) -> set[str]:
    head = prereq_text.split("(")[0]
    return {norm_node(p) for p in re.findall(r"`([^`]+)`", head)}


def classify_handling(handling: str) -> str | None:
    if handling.startswith("decided"):
        return "new"
    if handling.startswith("direction #8118"):
        return "p8118"
    if handling.startswith("open"):
        return "open"
    if handling.startswith("superseded"):
        return "sup"
    return None


def format_decision_counts(counts: dict[str, int]) -> str:
    base = f"{counts['new']}+{counts['p8118']}/{counts['open']}"
    if counts["sup"]:
        return f"{base}+{counts['sup']}s"
    return base


def parse_coverage_map(
    text: str,
    disk_packets: dict[tuple[str, str], DecisionPacket],
    errors: list[str],
) -> list[CoverageRow]:
    cov_sec = text.split("## Complete `decisions/` packet coverage map")[
        1
    ].split("## Complete `soundness_gaps.md`")[0]
    rows: list[CoverageRow] = []
    seen_keys: set[tuple[str, str]] = set()
    row_re = re.compile(
        r"^\|\s*`([^`]+)`\s*\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|"
        r"\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|$"
    )
    for line in cov_sec.splitlines():
        if not line.startswith("|") or line.startswith(
            ("| Decision file", "| :---")
        ):
            continue
        m = row_re.match(line)
        if not m:
            errors.append(f"Unparsable coverage map row: {line}")
            continue
        fname = m.group(1).strip()
        title = m.group(2).strip()
        target = m.group(3).strip()
        ledger_status = m.group(4).strip()
        aa = m.group(5).strip()
        owner = m.group(6).strip().strip("`")
        handling = m.group(7).strip()

        key = (fname, title)
        if key in seen_keys:
            errors.append(f"Duplicate coverage map entry: {fname} :: {title}")
        seen_keys.add(key)

        pkt = disk_packets.get(key)
        if pkt is None:
            errors.append(
                f"Coverage map packet missing on disk: {fname} :: {title}"
            )
            anchor = ""
        else:
            anchor = pkt.anchor
            expected_target = f"../decisions/{fname}#{pkt.anchor}"
            if target != expected_target:
                errors.append(
                    f"Coverage map link mismatch for {fname} :: {title}: "
                    f"got `{target}`, expected `{expected_target}`"
                )
            if owner != "N/A (stub)":
                expected_aa = "Yes" if pkt.has_agent_analysis else "No"
                if aa != expected_aa:
                    errors.append(
                        f"Coverage map Agent analysis mismatch for "
                        f"{fname} :: {title}: map={aa}, disk={expected_aa}"
                    )

        rows.append(
            CoverageRow(
                file=fname,
                title=title,
                anchor=anchor,
                ledger_status=ledger_status,
                agent_analysis=aa,
                owner=owner,
                handling=handling,
            )
        )

    missing_on_map = sorted(set(disk_packets) - seen_keys)
    for fname, title in missing_on_map:
        errors.append(
            f"Decision packet on disk missing from coverage map: "
            f"{fname} :: {title}"
        )
    return rows


def print_sizes_report(
    summary_order: list[str],
    summary_rows: dict[str, dict[str, str]],
    doc_infos: dict[str, DocInfo],
    doc_lines_by_pid: dict[str, int],
    cov_by_owner: dict[str, list[CoverageRow]],
    disk_packets: dict[tuple[str, str], DecisionPacket],
    prop_counts: dict[str, dict[str, int]],
    total_safety_lines: int,
    total_h23_content: int,
    cov_real: int,
    cov_stubs: int,
) -> None:
    print()
    print("Live PR-size estimates (computed from disk):")
    header = (
        f"{'ID':<6} {'Layer':<8} {'Decisions':<11} {'DocL':>5} {'Inc':>4} "
        f"{'Spec+pr':>7} {'RawDec':>6} {'RawOpn':>6} {'Est/High':>11}  Flags"
    )
    print(header)
    print("-" * len(header))

    total_doc_partition = 0
    for pid in summary_order:
        row = summary_rows[pid]
        if row["layer"] in ("Ext", "Non-safety"):
            continue
        docl = doc_lines_by_pid.get(pid, 0)
        total_doc_partition += docl
        inc = INCREMENTAL_DIFF_ESTIMATES.get(
            pid, DEFAULT_INCREMENTAL_DIFF_ESTIMATE
        )
        base = 0 if pid in ("P0", "TC") else PROPOSAL_SKELETON_LINES
        spec_prose = base + docl + inc

        raw_dec = 0
        raw_open = 0
        n_open = 0
        for cr in cov_by_owner.get(pid, []):
            pkt = disk_packets.get((cr.file, cr.title))
            if pkt is None:
                continue
            cls = classify_handling(cr.handling)
            if cls in ("new", "p8118"):
                raw_dec += pkt.lines
            elif cls == "open":
                raw_open += pkt.lines
                n_open += 1

        sliced_est, sliced_high = SLICED_ALTERNATIVES_ESTIMATES.get(pid, (0, 0))
        alt_est = round(0.65 * raw_dec) + 20 * n_open + sliced_est
        alt_high = round(0.85 * raw_dec) + round(0.50 * raw_open) + sliced_high
        tot_est = spec_prose + alt_est
        tot_high = spec_prose + alt_high

        counts = prop_counts.get(pid)
        dec_str = (
            format_decision_counts(counts)
            if counts is not None
            else ("sub-P11b" if pid == "P21a" else "0")
        )

        flags: list[str] = []
        if pid == "P0":
            est_str = "trunk"
            flags.append("accepted")
        elif pid == "P21b":
            est_str = f"{tot_est}"
            flags.append("catalog")
        elif pid == "TC":
            est_str = f"{tot_est}"
            flags.append("plain PR")
        else:
            est_str = f"{tot_est}/{tot_high}"
            if counts is not None and counts["new"] >= 7:
                flags.append(f">=7 dec ({counts['new']})")
            if spec_prose > 1200:
                flags.append(">1200 spec")
            if tot_est > 1600:
                flags.append(">1600 est")
            elif tot_high > 1600:
                flags.append(">1600 high")

        print(
            f"{pid:<6} {row['layer']:<8} {dec_str:<11} {docl:>5} {inc:>4} "
            f"{spec_prose:>7} {raw_dec:>6} {raw_open:>6} {est_str:>11}  "
            f"{', '.join(flags)}"
        )

    total_raw_dec_lines = sum(
        p.lines
        for (f, t), p in disk_packets.items()
        if any(
            cr.file == f and cr.title == t
            for rows in cov_by_owner.values()
            for cr in rows
        )
    )
    print("-" * len(header))
    print(
        f"Corpus totals: {len(doc_infos)} safety docs, "
        f"{total_safety_lines:,} lines (partition sum={total_doc_partition:,}),"
        f" {total_h23_content} content H2/H3; "
        f"{cov_real} decision packets ({total_raw_dec_lines:,} raw lines) + "
        f"{cov_stubs} stubs."
    )
    print(
        "Formula: Spec+pr = base(135; 0 for P0/TC) + DocL + Inc; "
        "Est = Spec+pr + 0.65*RawDec + 20*open; "
        "High = Spec+pr + 0.85*RawDec + 0.50*RawOpn (P21a adds +50/+65)."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate docs/design/safety/process/proposal_roadmap.md and "
            "optionally print live per-proposal PR-size estimates."
        )
    )
    parser.add_argument(
        "--sizes",
        action="store_true",
        help="Print live per-proposal DocL, Spec+prose, and Total PR sizes.",
    )
    args = parser.parse_args(argv)

    text = ROADMAP_PATH.read_text(encoding="utf-8")
    errors: list[str] = []

    check_no_line_numbers(text, errors)

    safety_files = sorted(SAFETY_DIR.glob("*.md"))
    doc_infos = {p.name: parse_doc_sections(p) for p in safety_files}
    actual_lines = sum(d.total_lines for d in doc_infos.values())
    total_h23_content = sum(len(d.sections) for d in doc_infos.values())
    total_h4 = sum(d.h4_count for d in doc_infos.values())

    ov_match = re.search(
        r"\(`docs/design/safety/\*\.md`,\s*(\d+)\s+files\)", text
    )
    if not ov_match:
        errors.append("Missing Overview safety-doc file count pattern")
    elif int(ov_match.group(1)) != len(safety_files):
        errors.append(
            f"Overview lists {ov_match.group(1)} safety docs, "
            f"actual is {len(safety_files)}"
        )

    nodes, solid, dashed = parse_mermaid(text)
    check_dag(nodes, solid, dashed, errors)
    dag_prereqs: dict[str, set[str]] = defaultdict(set)
    for u, v in solid:
        dag_prereqs[v].add(u)
    for u, v in dashed:
        if v == "TC":
            dag_prereqs[v].add(u)

    summary_order, summary_rows = parse_summary_table(text)
    for pid, row in summary_rows.items():
        node = norm_node(pid)
        if node not in nodes:
            errors.append(f"Summary table ID `{pid}` missing from Mermaid DAG")
            continue
        listed = extract_direct_prereqs(row["prereqs"])
        expected = dag_prereqs.get(node, set())
        if listed != expected:
            errors.append(
                f"Summary prereqs mismatch for `{pid}`: "
                f"table={sorted(listed)}, dag={sorted(expected)}"
            )

    decision_files = [
        p for p in sorted(DECISIONS_DIR.glob("*.md")) if p.name != "README.md"
    ]
    disk_packets = parse_decision_packets(decision_files)
    cov_rows = parse_coverage_map(text, disk_packets, errors)

    cov_by_owner: dict[str, list[CoverageRow]] = defaultdict(list)
    prop_counts: dict[str, dict[str, int]] = defaultdict(
        lambda: {"new": 0, "p8118": 0, "open": 0, "sup": 0, "aa": 0}
    )
    cov_real = cov_stubs = cov_aa = 0
    for cr in cov_rows:
        if cr.owner == "N/A (stub)":
            cov_stubs += 1
            continue
        cov_real += 1
        cov_by_owner[cr.owner].append(cr)
        if cr.agent_analysis == "Yes":
            cov_aa += 1
            prop_counts[cr.owner]["aa"] += 1
        cls = classify_handling(cr.handling)
        if cls is None:
            errors.append(
                f"Unknown roadmap handling `{cr.handling}` for "
                f"{cr.file} :: {cr.title}"
            )
        else:
            prop_counts[cr.owner][cls] += 1

    for label, pattern, expected_vals in (
        (
            "Overview decisions/ summary",
            r"`docs/design/safety/decisions/\*\.md`,\s*(\d+)\s+files,\s*"
            r"(\d+)\s+real\s+decision\s+packets\s+plus\s+(\d+)\s+"
            r"non-packet\s+cross-reference\s+stubs",
            (len(decision_files), cov_real, cov_stubs),
        ),
        (
            "Coverage map decisions/ intro",
            r"all\s+(\d+)\s+files\s+in\s+`docs/design/safety/decisions/`\s*"
            r"\((\d+)\s+real\s+decision\s+packets\s+plus\s+(\d+)\s+"
            r"non-packet\s+cross-reference\s+stubs\)",
            (len(decision_files), cov_real, cov_stubs),
        ),
    ):
        prose_m = re.search(pattern, text)
        if not prose_m:
            errors.append(f"Missing expected prose count pattern: {label}")
        else:
            got_vals = tuple(int(prose_m.group(i)) for i in (1, 2, 3))
            if got_vals != expected_vals:
                errors.append(
                    f"{label} counts {got_vals} != actual {expected_vals}"
                )

    aa_m = re.search(
        r"`Agent analysis\? = Yes`\s+flags\s+the\s+(\d+)\s+packets", text
    )
    if not aa_m:
        errors.append(
            "Missing expected Coverage map Agent analysis count prose"
        )
    elif int(aa_m.group(1)) != cov_aa:
        errors.append(
            f"Coverage map prose Agent analysis count ({aa_m.group(1)}) != "
            f"actual ({cov_aa})"
        )

    ov_aa_m = re.search(
        r"\*\*(\d+)\s+packets\*\*\s+containing\s+`### Agent analysis`", text
    )
    if not ov_aa_m:
        errors.append("Missing expected Overview Agent analysis count prose")
    elif int(ov_aa_m.group(1)) != cov_aa:
        errors.append(
            f"Overview prose Agent analysis count ({ov_aa_m.group(1)}) != "
            f"actual ({cov_aa})"
        )

    cards_sec = text.split("## Detailed proposal specifications")[1].split(
        "## Complete `decisions/` packet coverage map"
    )[0]
    card_matches = list(
        re.finditer(
            r"^####\s+([^\n]+)\n(.*?)(?=^####\s|\Z)", cards_sec, re.M | re.S
        )
    )
    card_primary: dict[str, set[int]] = defaultdict(set)
    card_secondary: dict[str, set[int]] = {}
    card_gap_info: dict[int, tuple[str, str, set[str]]] = {}
    card_packets: dict[str, list[tuple[str, str]]] = defaultdict(list)

    section_owners: dict[tuple[str, str], list[str]] = defaultdict(list)
    doc_lines_by_pid: dict[str, int] = defaultdict(int)
    seeding_owner_by_doc: dict[str, str] = {}

    for cm in card_matches:
        hdr = cm.group(1).strip()
        body = cm.group(2)
        m_id = re.match(r"^(P\d+[a-c]?|TC):", hdr)
        if not m_id:
            continue
        pid = m_id.group(1)
        node = norm_node(pid)

        pr_m = re.search(
            r"-\s+\*\*Prerequisites:\*\*\s*(.*?)(?=\n-\s+\*\*|\Z)", body, re.S
        )
        if pr_m:
            card_pr = extract_direct_prereqs(pr_m.group(1))
            expected = dag_prereqs.get(node, set())
            if card_pr != expected:
                errors.append(
                    f"Card prereqs mismatch for `{pid}`: "
                    f"card={sorted(card_pr)}, dag={sorted(expected)}"
                )

        # Check Decision load line against coverage-map counts.
        dl_m = re.search(
            r"-\s+\*\*Decision load:\*\*\s*(.*?)(?=\n-\s+\*\*|\Z)", body, re.S
        )
        if dl_m and pid in prop_counts:
            dl_text = " ".join(dl_m.group(1).split())
            dm = re.match(
                r"\*\*(\d+)\s+new\s+decided\*\*\s*\+\s*(\d+)\s+`#8118`\s*\+"
                r"\s*(\d+)\s+open(?:\s*\+\s*(\d+)\s+superseded)?\s+packets?",
                dl_text,
            )
            if not dm:
                errors.append(
                    f"Card `{pid}` Decision load format unrecognized: "
                    f"`{dl_text}`"
                )
            else:
                got_dl = (
                    int(dm.group(1)),
                    int(dm.group(2)),
                    int(dm.group(3)),
                    int(dm.group(4) or 0),
                )
                c = prop_counts[pid]
                exp_dl = (c["new"], c["p8118"], c["open"], c["sup"])
                if got_dl != exp_dl:
                    errors.append(
                        f"Card `{pid}` Decision load {got_dl} != "
                        f"coverage map {exp_dl}"
                    )

        # Parse Living design-doc sections owned.
        doc_m = re.search(
            r"-\s+\*\*Living design-doc sections owned:\*\*"
            r"(.*?)(?=\n-\s+\*\*|\Z)",
            body,
            re.S,
        )
        if doc_m:
            dtext = doc_m.group(1)
            for sm in re.finditer(
                r"^\s+-\s+\[([^\]]+)\]\(([^)]+)\)(.*?)(?=\n\s+-\s+\[|\Z)",
                dtext,
                re.M | re.S,
            ):
                doc_name = sm.group(1).strip()
                doc_target = sm.group(2).strip()
                rest = " ".join(sm.group(3).split())
                if doc_name not in doc_infos:
                    errors.append(
                        f"Card `{pid}` references unknown safety doc "
                        f"`{doc_name}`"
                    )
                    continue
                if doc_target != f"../{doc_name}":
                    errors.append(
                        f"Card `{pid}` doc link mismatch for `{doc_name}`: "
                        f"`{doc_target}`"
                    )
                dinfo = doc_infos[doc_name]
                if rest == "(whole file)":
                    for sec in dinfo.sections:
                        section_owners[(doc_name, sec.title)].append(pid)
                    doc_lines_by_pid[pid] += dinfo.total_lines
                    seeding_owner_by_doc[doc_name] = pid
                elif rest.startswith(":"):
                    sec_map = {s.title: s for s in dinfo.sections}
                    first_title = (
                        dinfo.sections[0].title if dinfo.sections else None
                    )
                    items = [
                        part.strip()
                        for part in rest[1:].split(";")
                        if part.strip()
                    ]
                    if not items:
                        errors.append(
                            f"Card `{pid}` lists no sections for `{doc_name}`"
                        )
                    for item in items:
                        lm = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", item)
                        if not lm:
                            errors.append(
                                f"Card `{pid}` unparsable section entry for "
                                f"`{doc_name}`: `{item}`"
                            )
                            continue
                        stitle = lm.group(1).strip()
                        starget = lm.group(2).strip()
                        sec = sec_map.get(stitle)
                        if sec is None:
                            errors.append(
                                f"Card `{pid}` section `{stitle}` not found "
                                f"as H2/H3 in `{doc_name}`"
                            )
                            continue
                        exp_target = f"../{doc_name}#{sec.anchor}"
                        if starget != exp_target:
                            errors.append(
                                f"Card `{pid}` anchor mismatch in "
                                f"`{doc_name}` for `{stitle}`: "
                                f"got `{starget}`, expected `{exp_target}`"
                            )
                        section_owners[(doc_name, stitle)].append(pid)
                        doc_lines_by_pid[pid] += sec.lines
                        if stitle == first_title:
                            doc_lines_by_pid[pid] += dinfo.preamble_lines
                            seeding_owner_by_doc[doc_name] = pid
                else:
                    errors.append(
                        f"Card `{pid}` invalid Living design-doc format for "
                        f"`{doc_name}`: `{rest}`"
                    )

        # Parse Owned decisions/ packets.
        dp_m = re.search(
            r"-\s+\*\*Owned `decisions/` packets([^:]*):\*\*"
            r"(.*?)(?=\n-\s+\*\*Primary|\Z)",
            body,
            re.S,
        )
        if dp_m:
            dp_hdr = " ".join(dp_m.group(1).split())
            dp_body = dp_m.group(2)
            bullet_re = re.compile(
                r"^\s+-\s+`([^`]+)`:\s*(.*?)(?=\n\s+-\s+`|\Z)", re.M | re.S
            )
            for pm in bullet_re.finditer(dp_body):
                fname = pm.group(1).strip()
                rest = " ".join(pm.group(2).split())
                lm = re.fullmatch(
                    r"\[([^\]]+)\]\(([^)]+)\)\s+\(([^)]+)\)", rest
                )
                if not lm:
                    errors.append(
                        f"Card `{pid}` unparsable decision packet bullet for "
                        f"`{fname}`: `{rest}`"
                    )
                    continue
                title = lm.group(1).strip()
                target = lm.group(2).strip()
                meta = lm.group(3).strip()
                card_packets[pid].append((fname, title))
                pkt = disk_packets.get((fname, title))
                if pkt is None:
                    errors.append(
                        f"Card `{pid}` decision packet missing on disk: "
                        f"{fname} :: {title}"
                    )
                else:
                    exp_target = f"../decisions/{fname}#{pkt.anchor}"
                    if target != exp_target:
                        errors.append(
                            f"Card `{pid}` decision link mismatch for "
                            f"{fname} :: {title}: got `{target}`, "
                            f"expected `{exp_target}`"
                        )
                    has_aa_tag = "has `Agent analysis`" in meta
                    if has_aa_tag != pkt.has_agent_analysis:
                        errors.append(
                            f"Card `{pid}` Agent analysis tag mismatch for "
                            f"{fname} :: {title}: card={has_aa_tag}, "
                            f"disk={pkt.has_agent_analysis}"
                        )

            if pid in prop_counts:
                aa_hdr_m = re.search(r"(\d+)\s+with\s+`Agent analysis`", dp_hdr)
                got_aa = int(aa_hdr_m.group(1)) if aa_hdr_m else 0
                if got_aa != prop_counts[pid]["aa"]:
                    errors.append(
                        f"Card `{pid}` Owned decisions header Agent analysis "
                        f"count ({got_aa}) != actual "
                        f"({prop_counts[pid]['aa']})"
                    )

        pg_m = re.search(
            r"-\s+\*\*Primary soundness gaps[^:]*:\*\*"
            r"(.*?)(?=\n-\s+\*\*|\n###|\Z)",
            body,
            re.S,
        )
        if pg_m:
            for gm in re.finditer(
                r"\*\*#(\d+)\s+\[([^\]]+)\]\*\*(.*?)(?=\n\s*-\s+\*\*#|\Z)",
                pg_m.group(1),
                re.S,
            ):
                gnum = int(gm.group(1))
                gtriage = gm.group(2).strip()
                gbody = gm.group(3)
                card_primary[pid].add(gnum)
                tm = re.search(r"also\s+touches\s+([^;)]+)", gbody)
                touches = (
                    set(re.findall(r"`(P\d+[a-c]?|TC)`", tm.group(1)))
                    if tm
                    else set()
                )
                card_gap_info[gnum] = (pid, gtriage, touches)

        sg_m = re.search(
            r"-\s+\*\*Secondary gap touches[^:]*:\*\*(.*?)(?=\n###|\Z)",
            body,
            re.S,
        )
        card_secondary[pid] = (
            {int(x) for x in re.findall(r"#(\d+)", sg_m.group(1))}
            if sg_m
            else set()
        )

    # Verify exact 100% H2/H3 section partition across all safety docs.
    for doc_name, dinfo in sorted(doc_infos.items()):
        for sec in dinfo.sections:
            owners = section_owners.get((doc_name, sec.title), [])
            if not owners:
                errors.append(
                    f"Unowned H{sec.level} section in `{doc_name}`: "
                    f"`{sec.title}`"
                )
            elif len(owners) > 1:
                errors.append(
                    f"Multiply owned H{sec.level} section in `{doc_name}`: "
                    f"`{sec.title}` owned by {owners}"
                )

    # Cross-check Seeding PR column in Cross-cutting table.
    seeding_table = parse_seeding_table(text)
    for doc_name, listed_seed in sorted(seeding_table.items()):
        actual_seed = seeding_owner_by_doc.get(doc_name)
        if actual_seed != listed_seed:
            errors.append(
                f"Seeding PR mismatch for `{doc_name}`: "
                f"table={listed_seed}, cards={actual_seed}"
            )

    # Verify per-proposal decision packets match coverage map and summary table.
    for pid in sorted(set(cov_by_owner) | set(card_packets)):
        cov_list = sorted((cr.file, cr.title) for cr in cov_by_owner[pid])
        card_list = sorted(card_packets[pid])
        if cov_list != card_list:
            errors.append(
                f"decisions/ packets mismatch on `{pid}`: "
                f"cov_only={sorted(set(cov_list) - set(card_list))}, "
                f"card_only={sorted(set(card_list) - set(cov_list))}"
            )

    for pid, row in summary_rows.items():
        if row["layer"] in ("Ext", "Non-safety") or pid in (
            "P0",
            "P21a",
            "P21b",
            "TC",
        ):
            continue
        expected_dec = format_decision_counts(prop_counts[pid])
        if row["decisions"] != expected_dec:
            errors.append(
                f"Summary Decisions mismatch for `{pid}`: "
                f"table=`{row['decisions']}`, actual=`{expected_dec}`"
            )

    triage = parse_triage_table(text)
    if not triage:
        errors.append("Failed to parse Full triage table")
    else:
        max_gap = max(triage)
        missing = sorted(set(range(1, max_gap + 1)) - set(triage))
        if missing:
            errors.append(f"Missing gap numbers in Full triage: {missing}")

    expected_sec: dict[str, set[int]] = defaultdict(set)
    for gnum, info in sorted(triage.items()):
        secs = set(info.secondary)
        for s in secs:
            expected_sec[s].add(gnum)
        if gnum not in card_gap_info:
            errors.append(f"Gap #{gnum} missing from any proposal card")
            continue
        cpid, ctriage, ctouches = card_gap_info[gnum]
        if cpid != info.primary:
            errors.append(
                f"Gap #{gnum} primary mismatch: "
                f"card={cpid}, table={info.primary}"
            )
        if ctriage != info.triage:
            errors.append(
                f"Gap #{gnum} triage mismatch: "
                f"card={ctriage}, table={info.triage}"
            )
        if ctouches != secs:
            errors.append(
                f"Gap #{gnum} touches mismatch: "
                f"card={sorted(ctouches)}, table={sorted(secs)}"
            )

    for pid in sorted(set(card_secondary) | set(expected_sec)):
        got = card_secondary.get(pid, set())
        exp = expected_sec.get(pid, set())
        if got != exp:
            errors.append(
                f"Secondary gaps mismatch on `{pid}`: "
                f"extra={sorted(got - exp)}, missing={sorted(exp - got)}"
            )

    for pid, row in summary_rows.items():
        if pid in ("P0", "TC") or row["layer"] in ("Ext", "Non-safety"):
            continue
        pg_col = row["primary_gaps"]
        listed_g = {int(x) for x in re.findall(r"#(\d+)", pg_col)}
        if listed_g != card_primary.get(pid, set()):
            errors.append(
                f"Summary primary gaps mismatch on `{pid}`: "
                f"table={sorted(listed_g)}, card={sorted(card_primary[pid])}"
            )
        sec_m = re.search(r"(\d+)\s+secondary", pg_col)
        if sec_m and int(sec_m.group(1)) != len(expected_sec.get(pid, set())):
            errors.append(
                f"Summary secondary count on `{pid}` says {sec_m.group(1)}, "
                f"actual is {len(expected_sec.get(pid, set()))}"
            )

    retro_sec = text.split("## Complete `soundness_gaps.md` triage")[1].split(
        "### Full triage table"
    )[0]
    tier_gaps: set[int] = set()
    for line in retro_sec.splitlines():
        match = re.match(
            r"^\|\s*(#[^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*(.*)\|$", line
        )
        if match:
            gnums = [int(x) for x in re.findall(r"#(\d+)", match.group(1))]
            tier_gaps.update(gnums)
            prim = set(re.findall(r"P\d+[a-c]?", match.group(2)))
            aff = set(re.findall(r"P\d+[a-c]?", match.group(3)))
            exp_prim = {triage[g].primary for g in gnums if g in triage}
            exp_aff: set[str] = set()
            for g in gnums:
                if g in triage:
                    exp_aff.update(triage[g].secondary)
            if prim != exp_prim:
                errors.append(
                    f"Tier row {gnums} primary mismatch: "
                    f"tier={sorted(prim)}, table={sorted(exp_prim)}"
                )
            if aff != exp_aff and aff != (exp_aff - exp_prim):
                errors.append(
                    f"Tier row {gnums} affected mismatch: "
                    f"tier={sorted(aff)}, table={sorted(exp_aff)}"
                )
    retro_table = {g for g, info in triage.items() if info.retro == "Yes"}
    if tier_gaps != retro_table:
        errors.append(
            f"Tier 1-3 vs Retroactive=Yes mismatch: "
            f"extra={sorted(tier_gaps - retro_table)}, "
            f"missing={sorted(retro_table - tier_gaps)}"
        )

    rel_roadmap = ROADMAP_PATH.relative_to(REPO_ROOT)
    print(
        f"Validated {rel_roadmap}: "
        f"{len(nodes)} DAG nodes, {len(solid)} solid edges, "
        f"{len(dashed)} dashed edges; "
        f"{len(safety_files)} safety docs ({actual_lines:,} lines, "
        f"{total_h23_content} content H2/H3, {total_h4} H4); "
        f"{cov_real} decision packets + {cov_stubs} stubs "
        f"({cov_aa} Agent analysis); "
        f"{len(triage)} soundness gaps ({len(retro_table)} retroactive-risk)."
    )
    if args.sizes:
        print_sizes_report(
            summary_order=summary_order,
            summary_rows=summary_rows,
            doc_infos=doc_infos,
            doc_lines_by_pid=doc_lines_by_pid,
            cov_by_owner=cov_by_owner,
            disk_packets=disk_packets,
            prop_counts=prop_counts,
            total_safety_lines=actual_lines,
            total_h23_content=total_h23_content,
            cov_real=cov_real,
            cov_stubs=cov_stubs,
        )
    for error in errors:
        print(f"ERROR: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
