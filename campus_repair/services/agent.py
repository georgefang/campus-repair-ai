import re
from campus_repair.services.tickets import BusinessError

TOOL_VERSION = "1.0.0"
TOOLS = {
    "get_my_ticket": {"description": "查询本人工单，身份来自服务端会话", "parameters": {"number": "R 加三位数字"}},
    "get_my_latest_ticket": {"description": "读取本人最近提交工单的编号", "parameters": {}},
}

class RepairAgent:
    def __init__(self, tickets, guide, model=None, max_calls=2):
        self.tickets, self.guide, self.model, self.max_calls = tickets, guide, model, max_calls

    @staticmethod
    def classify(question):
        if re.search(r"[Rr][0-9]+", question):
            return "ticket"
        if any(w in question for w in ("最近", "最新", "上一单", "最后一单")):
            return "latest"
        if any(w in question for w in ("怎么报修", "如何报修", "流程", "指南", "权限", "怎么查询", "如何查询")):
            return "guide"
        if any(w in question for w in ("进度", "修到哪", "工单状态", "查单", "查工单")):
            return "ticket"
        return "unknown"

    def answer(self, question, user):
        intent = self.classify(question)
        if intent == "unknown" and self.model:
            intent = self.model.classify(question)
        trace = []
        def call(name, arguments):
            if len(trace) >= self.max_calls:
                raise BusinessError(503, "查询步骤已达上限，请稍后重试")
            trace.append({"tool": name, "arguments": arguments})
            if name == "get_my_latest_ticket":
                return self.tickets.latest(user)
            return self.tickets.get(arguments["number"], user)
        if intent in ("ticket", "latest"):
            if intent == "latest":
                latest = call("get_my_latest_ticket", {})
                number = latest["number"]
            else:
                match = re.search(r"(?<![A-Za-z0-9])[Rr][0-9]+(?![A-Za-z0-9])", question)
                if not match:
                    return {"answer": "请提供工单号，例如 R042。", "citations": [], "trace": []}
                number = match.group().upper()
            row = call("get_my_ticket", {"number": number})
            return {"answer": f'工单 {row["number"]} 当前状态：{row["status"]}。更新时间：{row["updated_at"]}。',
                    "ticket": row, "citations": [], "trace": trace}
        return dict(self.guide.answer(question), trace=trace)
