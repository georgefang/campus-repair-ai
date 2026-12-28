import json
from campus_repair.config import ROOT

class GuideService:
    def __init__(self, path=None):
        self.sections = json.loads((path or ROOT / "knowledge/guide.json").read_text(encoding="utf-8"))

    def answer(self, question):
        scored = [(sum(word in question for word in item["keywords"]), item) for item in self.sections]
        matches = [item for score, item in sorted(scored, key=lambda pair: pair[0], reverse=True) if score][:2]
        if not matches:
            return {"answer": "现有指南没有说明，无法确认。请咨询学校后勤服务部门。", "citations": []}
        return {"answer": "\n\n".join(item["text"] + "【" + item["title"] + "】" for item in matches),
                "citations": [{"id": item["id"], "title": item["title"]} for item in matches]}
