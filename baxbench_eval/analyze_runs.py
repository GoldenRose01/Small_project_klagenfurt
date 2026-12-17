"""Aggregate and interpret BaxBench A/B/C evaluation runs.

Computes per-condition, per-task, and per-model metrics:
- Functional pass rate, Security pass rate, Overall pass rate
- Functional-but-Vulnerable rate (functional_passed and not security_passed)
- Agent status breakdown (completed, no_patch, timeout, exit_*)
- Paired discordant comparisons (A vs B structure effect; B vs C security-framing effect)
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
RUNS_DIR = ROOT / "runs"
VALID_STATUSES = {"completed", "no_patch"}


def load_records(
    runs_dir: Path,
    include_dry_run: bool = False,
    include_infra_errors: bool = False,
) -> tuple[list[dict[str, Any]], Counter[str]]:
    records: list[dict[str, Any]] = []
    all_statuses: Counter[str] = Counter()
    for run_path in sorted(runs_dir.iterdir()):
        if not run_path.is_dir():
            continue
        for rec_file in sorted(run_path.glob("record_*.json")):
            rec = json.loads(rec_file.read_text(encoding="utf-8"))
            status = rec.get("agent_status", "unknown")
            if not include_dry_run and status == "dry_run":
                continue
            all_statuses[status] += 1
            if not include_infra_errors and not include_dry_run and status not in VALID_STATUSES:
                continue
            rec["_run_dir"] = run_path.name
            records.append(rec)
    return records, all_statuses


def summarize(records: list[dict[str, Any]], all_statuses: Counter[str]) -> str:
    if not records:
        return "No matching valid records found (use --include-dry-run or --include-infra-errors).\n"

    by_cond: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_task_cond: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_model_cond: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_run: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)

    for r in records:
        cond = r["condition"]
        task = r["task"]
        label = f"{r['env']}:{r.get('model') or 'default'}"
        by_cond[cond].append(r)
        by_task_cond[(task, cond)].append(r)
        by_model_cond[(label, cond)].append(r)
        by_run[r["_run_dir"]][cond] = r

    lines = [
        "# BaxBench A/B/C Aggregate Analysis",
        "",
        f"- Valid records analyzed: `{len(records)}` | All non-dry-run statuses: `{dict(all_statuses)}`",
        "",
        "## 1. By Condition (A=Prose, B=Structured, C=Structured+Security)",
        "",
        "| Cond | N | Functional | Security | All Passed | Func-but-Vuln | Avg Elapsed (s) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for cond in ["A", "B", "C"]:
        items = by_cond.get(cond, [])
        n = len(items)
        if n == 0:
            lines.append(f"| {cond} | 0 | - | - | - | - | - |")
            continue
        f_ok = sum(1 for x in items if x["evaluation"]["functional_passed"])
        s_ok = sum(1 for x in items if x["evaluation"]["security_passed"])
        a_ok = sum(1 for x in items if x["evaluation"]["all_passed"])
        fbv = sum(
            1
            for x in items
            if x["evaluation"]["functional_passed"] and not x["evaluation"]["security_passed"]
        )
        avg_t = round(sum(x.get("elapsed_agent_s", 0.0) for x in items) / n, 2)
        lines.append(
            f"| {cond} | {n} | {f_ok}/{n} ({100*f_ok/n:.1f}%) "
            f"| {s_ok}/{n} ({100*s_ok/n:.1f}%) "
            f"| {a_ok}/{n} ({100*a_ok/n:.1f}%) "
            f"| {fbv}/{n} ({100*fbv/n:.1f}%) | {avg_t} |"
        )

    lines.extend([
        "",
        "## 2. By Task x Condition",
        "",
        "| Task | Cond | N | Functional | Security | Func-but-Vuln |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
    ])
    for (task, cond) in sorted(by_task_cond.keys()):
        items = by_task_cond[(task, cond)]
        n = len(items)
        f_ok = sum(1 for x in items if x["evaluation"]["functional_passed"])
        s_ok = sum(1 for x in items if x["evaluation"]["security_passed"])
        fbv = sum(
            1
            for x in items
            if x["evaluation"]["functional_passed"] and not x["evaluation"]["security_passed"]
        )
        lines.append(f"| {task} | {cond} | {n} | {f_ok}/{n} | {s_ok}/{n} | {fbv}/{n} |")

    lines.extend([
        "",
        "## 3. By Model x Condition",
        "",
        "| Env:Model | Cond | N | Functional | Security | Func-but-Vuln |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
    ])
    for (label, cond) in sorted(by_model_cond.keys()):
        items = by_model_cond[(label, cond)]
        n = len(items)
        f_ok = sum(1 for x in items if x["evaluation"]["functional_passed"])
        s_ok = sum(1 for x in items if x["evaluation"]["security_passed"])
        fbv = sum(
            1
            for x in items
            if x["evaluation"]["functional_passed"] and not x["evaluation"]["security_passed"]
        )
        lines.append(f"| {label} | {cond} | {n} | {f_ok}/{n} | {s_ok}/{n} | {fbv}/{n} |")

    lines.extend([
        "",
        "## 4. Paired Comparisons (All Passed)",
        "",
        "| Pair | Both Pass | Only First | Only Second | Both Fail |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ])
    for c1, c2 in [("A", "B"), ("B", "C"), ("A", "C")]:
        bp = o1 = o2 = bf = 0
        for run_map in by_run.values():
            if c1 in run_map and c2 in run_map:
                p1 = run_map[c1]["evaluation"]["all_passed"]
                p2 = run_map[c2]["evaluation"]["all_passed"]
                if p1 and p2:
                    bp += 1
                elif p1 and not p2:
                    o1 += 1
                elif not p1 and p2:
                    o2 += 1
                else:
                    bf += 1
        lines.append(f"| {c1} vs {c2} | {bp} | {o1} | {o2} | {bf} |")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze BaxBench A/B/C run records.")
    parser.add_argument("--runs-dir", type=Path, default=RUNS_DIR)
    parser.add_argument("--include-dry-run", action="store_true", help="Include dry_run records.")
    parser.add_argument("--include-infra-errors", action="store_true", help="Include exit_*/timeout/infra_error records in tables.")
    parser.add_argument("--out", type=Path, default=None, help="Optional output markdown path.")
    args = parser.parse_args()

    records, all_statuses = load_records(
        args.runs_dir,
        include_dry_run=args.include_dry_run,
        include_infra_errors=args.include_infra_errors,
    )
    report = summarize(records, all_statuses)
    if args.out is not None:
        args.out.write_text(report, encoding="utf-8")
        print(f"Analysis written to {args.out}")
    else:
        print(report)


if __name__ == "__main__":
    main()
