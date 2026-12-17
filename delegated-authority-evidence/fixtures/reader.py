"""Read the three staged synthetic evidence cases. Python 3, offline."""
import json
import sys
from pathlib import Path


def read_case(case):
    bound = {}
    for record in case["records"]:
        if record["action"] != case["action"]:
            continue
        if record["type"] in bound:
            raise ValueError(f"ambiguous {record['type']} record in {case['id']}")
        bound[record["type"]] = record

    approval = "approved" if "approval" in bound else "unknown"
    proposed = bound.get("proposal", {}).get("destination")
    submitted = bound.get("submission", {}).get("destination")
    comparison = "unknown"
    if proposed is not None and submitted is not None:
        comparison = "match" if proposed == submitted else "mismatch"
    gate = bound.get("gate", {}).get("decision", "unknown")
    receipt = bound.get("synthetic-service-receipt", {})
    effect = "unconfirmed"
    if submitted is not None and receipt.get("destination") == submitted:
        if receipt.get("effect") == "confirmed":
            effect = "confirmed within fixture"
    return [approval, comparison, gate, effect]


if __name__ == "__main__":
    bundle = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    results = {case["id"]: read_case(case) for case in bundle["cases"]}
    if len(sys.argv) > 2:
        expected = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        if results != expected:
            sys.exit("Result differs from expected.json")
    print(json.dumps(results, indent=2))
