import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from engine import analyze

def load(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8"))

# Each label enumerates the upstream changed entries that can reach one work item.
LABELS = {
    "vendor-delay": {"eta": [], "launch": ["eta"], "copy": []},
    "rollout": {"quota": [], "cost": ["quota"], "staff": ["quota"], "rollout": ["quota"]},
    "fieldwork": {"route": [], "vehicle": [], "pickup": ["route", "vehicle"],
                  "brief": ["route", "vehicle"], "archive": []},
}


def main():
    totals = {"cases": 0, "direct_only_correct": 0, "analyzer_correct": 0}
    for name, labels in LABELS.items():
        data = load(name)
        changed = {n["id"] for n in data["nodes"] if n["before"] != n["after"]}
        actual = {n["id"]: n["upstream_changes"] for n in analyze(data)["nodes"]}
        for node in data["nodes"]:
            key = node["id"]
            expected = labels[key]
            baseline = sorted(changed.intersection(node["depends_on"]))
            totals["direct_only_correct"] += int(baseline == expected)
            totals["analyzer_correct"] += int(actual[key] == expected)
            totals["cases"] += 1
    print(json.dumps(totals, sort_keys=True))
    return int(totals["analyzer_correct"] != totals["cases"])


if __name__ == "__main__":
    raise SystemExit(main())
