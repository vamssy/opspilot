"""Run the evaluation set and print a report. Exits non-zero if a metric is below
its baseline threshold (used as the CI quality gate).

  PYTHONPATH=apps/api/src .venv/bin/python apps/api/scripts/run_eval.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from sme_api.eval import THRESHOLDS, run_eval

DATASET = Path(__file__).resolve().parents[1] / "eval" / "dataset.json"


async def main() -> int:
    cases = json.loads(DATASET.read_text())["cases"]
    report = await run_eval(cases)

    print(f"\nEvaluation over {len(cases)} cases\n" + "-" * 52)
    for k, v in report.metrics.items():
        thr = THRESHOLDS[k]
        ok = "PASS" if v >= thr else "FAIL"
        print(f"  {k:<32} {v:>7}   (>= {thr})  {ok}")
    print("-" * 52)

    if report.passed:
        print("RESULT: PASS — all metrics meet baseline.\n")
        return 0
    print("RESULT: FAIL\n  " + "\n  ".join(report.failures) + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
