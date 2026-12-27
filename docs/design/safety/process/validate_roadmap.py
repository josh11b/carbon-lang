"""Mechanical validator for docs/design/safety/process/proposal_roadmap.md.

Checks DAG acyclicity, transitive reduction, prerequisite alignment, decisions/
packet coverage, soundness-gap symmetry across cards/tables/tiers, and proposal
line/decision arithmetic before invoking a semantic DAG reviewer.
"""

__copyright__ = """
Part of the Carbon Language project, under the Apache License v2.0 with LLVM
Exceptions. See /LICENSE for license information.
SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""

import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
SAFETY_DIR = REPO_ROOT / "docs/design/safety"
DECISIONS_DIR = SAFETY_DIR / "decisions"
ROADMAP_PATH = SAFETY_DIR / "process/proposal_roadmap.md"


@dataclass(frozen=True)
class TriageRow:
    readiness: str
    primary: str
    triage: str
    secondary: tuple[str, ...]
    retro: str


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


def parse_summary_table(text: str) -> dict[str, dict[str, str]]:
    section = text.split("## Proposal summary table")[1].split(
        "## Cross-cutting incremental-landing plan"
    )[0]
    rows: dict[str, dict[str, str]] = {}
    pattern = re.compile(
        r"^\|\s*`([^`]+)`\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|"
        r"\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|$"
    )
    for line in section.splitlines():
        match = pattern.match(line)
        if match:
            pid = match.group(1).strip()
            rows[pid] = {
                "layer": match.group(2).strip(),
                "prereqs": match.group(3).strip(),
                "title": match.group(4).strip(),
                "spec_prose": match.group(5).strip(),
                "decisions": match.group(6).strip(),
                "total": match.group(7).strip(),
                "primary_gaps": match.group(8).strip(),
            }
    return rows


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


def main() -> int:
    text = ROADMAP_PATH.read_text(encoding="utf-8")
    errors: list[str] = []
    warnings: list[str] = []

    safety_files = sorted(SAFETY_DIR.glob("*.md"))
    actual_lines = sum(
        len(p.read_text(encoding="utf-8").splitlines()) for p in safety_files
    )
    h23 = h4 = toc = 0
    for path in safety_files:
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.match(r"^#{2,3}\s", line):
                h23 += 1
                if line.strip() == "## Table of contents":
                    toc += 1
            elif re.match(r"^####\s", line):
                h4 += 1
    ov_match = re.search(
        r"\(`docs/design/safety/\*\.md`,\s*(\d+)\s+files,\s*([\d,]+)\s+lines\)",
        text,
    )
    if ov_match:
        listed_files = int(ov_match.group(1))
        listed_lines = int(ov_match.group(2).replace(",", ""))
        if listed_files != len(safety_files):
            errors.append(
                f"Overview lists {listed_files} safety docs, "
                f"actual is {len(safety_files)}"
            )
        if listed_lines != actual_lines:
            warnings.append(
                f"Overview line count ({listed_lines:,}) differs from disk "
                f"({actual_lines:,}); refresh at phase checkpoints"
            )

    nodes, solid, dashed = parse_mermaid(text)
    check_dag(nodes, solid, dashed, errors)
    dag_prereqs: dict[str, set[str]] = defaultdict(set)
    for u, v in solid:
        dag_prereqs[v].add(u)
    for u, v in dashed:
        if v == "TC":
            dag_prereqs[v].add(u)

    summary_rows = parse_summary_table(text)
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
    card_packets: dict[str, list[tuple[str, int]]] = defaultdict(list)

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

        dp_m = re.search(
            r"-\s+\*\*Owned `decisions/` packets[^:]*:\*\*"
            r"(.*?)(?=\n-\s+\*\*Primary|\Z)",
            body,
            re.S,
        )
        if dp_m:
            for pm in re.finditer(
                r"^\s+-\s+\[([^\]]+)\]\([^)]+\):.*?\((\d+)L;",
                dp_m.group(1),
                re.M | re.S,
            ):
                card_packets[pid].append(
                    (pm.group(1).strip(), int(pm.group(2)))
                )

        doc_m = re.search(
            r"-\s+\*\*Living design-doc sections owned:\*\*"
            r"(.*?)(?=\n-\s+\*\*|\Z)",
            body,
            re.S,
        )
        if doc_m:
            for sm in re.finditer(
                r"^\s+-\s+\[([^\]]+)\]\([^)]+\)\s*\((\d+)L\):\s*"
                r"(.*?)(?=\n\s+-\s+\[|\Z)",
                doc_m.group(1),
                re.M | re.S,
            ):
                doc_name = sm.group(1).strip()
                declared_l = int(sm.group(2))
                rest = re.sub(r"\[[^\]]*\]", "", sm.group(3))
                parts = [int(x) for x in re.findall(r"\((\d+)L\b", rest)]
                if parts and sum(parts) != declared_l:
                    errors.append(
                        f"Card `{pid}` doc `{doc_name}` subtotal "
                        f"{declared_l}L != sum {sum(parts)}L"
                    )

        sz_m = re.search(
            r"\*\*~?(\d+)\s+spec\+prose lines\*\*\s*"
            r"\(135 proposal \+\s*(\d+) owned doc sections? \+\s*"
            r"~?(\d+) incremental diffs?\);\s*"
            r"\*\*~?(\d+)\s+total lines\*\* est\. /\s*"
            r"\*\*~?(\d+)\s+lines\*\* high",
            body,
        )
        if sz_m:
            sp, docl, inc, tot_e, tot_h = (
                int(sz_m.group(i)) for i in range(1, 6)
            )
            if 135 + docl + inc != sp:
                errors.append(
                    f"Card `{pid}` spec+prose: 135+{docl}+{inc} != {sp}"
                )
            if pid in summary_rows:
                row = summary_rows[pid]
                sp_nums = [
                    int(x) for x in re.findall(r"\d+", row["spec_prose"])
                ]
                tot_nums = [int(x) for x in re.findall(r"\d+", row["total"])]
                if sp_nums[:3] != [sp, docl, inc]:
                    errors.append(
                        f"Summary spec+prose mismatch for `{pid}`: "
                        f"table={sp_nums[:3]}, card={[sp, docl, inc]}"
                    )
                if tot_nums[:2] != [tot_e, tot_h]:
                    errors.append(
                        f"Summary total mismatch for `{pid}`: "
                        f"table={tot_nums[:2]}, card={[tot_e, tot_h]}"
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

    cov_sec = text.split("## Complete `decisions/` packet coverage map")[
        1
    ].split("## Complete `soundness_gaps.md`")[0]
    cov_by_owner: dict[str, list[tuple[str, int]]] = defaultdict(list)
    cov_total = cov_real = cov_stubs = cov_aa = 0
    for line in cov_sec.splitlines():
        match = re.match(
            r"^\|\s*\[([^\]]+)\]\([^)]+\)\s*\|\s*([^|]+)\|\s*(\d+)\s*\|"
            r"\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|$",
            line,
        )
        if match:
            cov_total += 1
            fname = match.group(1).strip()
            raw_l = int(match.group(3))
            aa = match.group(5).strip()
            owner = match.group(6).strip().strip("`")
            if owner == "N/A (stub)":
                cov_stubs += 1
            else:
                cov_real += 1
                if aa == "Yes":
                    cov_aa += 1
                cov_by_owner[owner].append((fname, raw_l))

    decision_files = [
        p for p in sorted(DECISIONS_DIR.glob("*.md")) if p.name != "README.md"
    ]
    disk_total = disk_aa = 0
    for path in decision_files:
        dlines = path.read_text(encoding="utf-8").splitlines()
        h2s = [
            i
            for i, line in enumerate(dlines)
            if line.startswith("## ")
            and line[3:].strip() != "Table of contents"
        ]
        for idx, start in enumerate(h2s):
            end = h2s[idx + 1] if idx + 1 < len(h2s) else len(dlines)
            disk_total += 1
            if "### Agent analysis" in "\n".join(dlines[start:end]):
                disk_aa += 1

    if cov_total != disk_total:
        errors.append(
            f"decisions/ H2 count mismatch: "
            f"coverage map={cov_total}, disk={disk_total}"
        )
    if cov_aa != disk_aa:
        errors.append(
            f"Agent analysis count mismatch: "
            f"coverage map={cov_aa}, disk={disk_aa}"
        )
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
    for pid in sorted(set(cov_by_owner) | set(card_packets)):
        cov_list = sorted(cov_by_owner.get(pid, []))
        card_list = sorted(card_packets.get(pid, []))
        if cov_list != card_list:
            errors.append(
                f"decisions/ packets mismatch on `{pid}`: "
                f"cov={cov_list}, card={card_list}"
            )

    rel_roadmap = ROADMAP_PATH.relative_to(REPO_ROOT)
    print(
        f"Validated {rel_roadmap}: "
        f"{len(nodes)} DAG nodes, {len(solid)} solid edges, "
        f"{len(dashed)} dashed edges; "
        f"{len(safety_files)} safety docs ({actual_lines:,} lines, "
        f"{h23 - toc} content H2/H3, {h4} H4); "
        f"{cov_real} decision packets + {cov_stubs} stubs "
        f"({cov_aa} Agent analysis); "
        f"{len(triage)} soundness gaps ({len(retro_table)} retroactive-risk)."
    )
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
