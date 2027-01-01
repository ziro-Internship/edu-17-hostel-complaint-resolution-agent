import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import yaml
from langchain_core.messages import HumanMessage

from app.graph import build_graph
from app.tracing import get_langfuse_config


def check(case: dict, out: dict) -> list[str]:
    problems = []
    text = (out["messages"][-1].content if out.get("messages") else "") or ""
    for word in case.get("expect_contains", []):
        if word.lower() not in text.lower():
            problems.append(f"missing '{word}'")
    if case.get("expect_pending") and (out.get("pending_action") or {}).get("name") != case["expect_pending"]:
        problems.append(f"expected pending_action '{case['expect_pending']}'")
    return problems


def main() -> int:
    cases = yaml.safe_load((ROOT / "evals" / "conversations.yaml").read_text(encoding="utf-8"))
    graph = build_graph()
    rows, passed = [], 0
    for case in cases:
        config = get_langfuse_config(
            thread_id=f"eval-{case['id']}",
            trace_name="eval-hostel-complaint",
            metadata={"eval_id": case["id"]},
        )
        out = graph.invoke({"messages": [HumanMessage(content=case["say"])]}, config=config)
        problems = check(case, out)
        passed += not problems
        rows.append(f"| {case['id']} | {'PASS' if not problems else 'FAIL'} | {'; '.join(problems)} |")
    rate = round(100 * passed / max(len(cases), 1))
    report = "\n".join([f"# Eval report\n\nPass rate: **{rate}%** ({passed}/{len(cases)})\n", "| Case | Result | Notes |", "|---|---|---|", *rows, ""])
    (ROOT / "evals" / "report.md").write_text(report, encoding="utf-8")
    print(report)
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())