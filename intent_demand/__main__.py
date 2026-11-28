"""Run transparent, deterministic sample conversations locally."""

import argparse
import json
from dataclasses import asdict, replace

from .context import TaskContext
from .handoff import choose
from .needs import propose_needs
from .priority import compare

CASES = ("self-service", "device-research", "undecided", "revise")


def run_case(case: str) -> dict:
    original = TaskContext(
        task_id="sample-home-scan", revision=1, statement="想把几页签字纸发回单位，考虑买打印机。",
        batch="两页", deadline="今天", phone_available=True, phone_capture_accepted=True,
    )
    context = original
    if case in ("device-research", "revise"):
        context = replace(
            original, revision=2, batch="每周几十份", deadline=None,
            papers_must_stay_home=True, household_scanning_recurs=True,
        )
        comparison = compare(context, "recurring", "research_home_workflow")
        selected = "device"
    else:
        priority = "try_this_batch" if case == "self-service" else None
        comparison = compare(context, "delivery", priority)
        selected = "phone" if case == "self-service" else None
    result = {
        "needs": [asdict(item) for item in propose_needs(context)],
        "comparison": asdict(comparison),
        "decision": asdict(choose(context, comparison, selected)),
    }
    if case == "revise":
        first_comparison = compare(original, "delivery", "try_this_batch")
        result["before"] = asdict(choose(original, first_comparison, "phone"))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    print(json.dumps(run_case(args.case), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
