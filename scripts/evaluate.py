"""固定题集离线评测；结果不能代表真实用户分布。"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from campus_repair.services.agent import RepairAgent
from campus_repair.prompts import PROMPT_VERSION

items = json.loads((ROOT / "eval/questions.json").read_text(encoding="utf-8"))
failures, matrix = [], {}
for item in items:
    actual = RepairAgent.classify(item["question"])
    key = item["intent"] + " -> " + actual
    matrix[key] = matrix.get(key, 0) + 1
    if actual != item["intent"]:
        failures.append(dict(item, actual=actual))
print(json.dumps({"version":"1.0.0", "prompt_version":PROMPT_VERSION, "mode":"offline_rules", "total":len(items),
                  "correct":len(items)-len(failures), "confusion_matrix":matrix, "failures":failures}, ensure_ascii=False, indent=2))
sys.exit(bool(failures))
