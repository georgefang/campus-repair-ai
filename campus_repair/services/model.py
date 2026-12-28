import json
import logging
import urllib.request
from campus_repair.prompts import INTENT_PROMPT

class IntentModel:
    """可选模型只辅助分类；身份、工具参数与最终业务状态由程序决定。"""
    def __init__(self, settings):
        self.settings = settings

    def classify(self, question):
        s = self.settings
        if not s.llm_url:
            return "unknown"
        payload = json.dumps({"model": s.llm_model, "temperature": 0,
                              "messages": [{"role": "system", "content": INTENT_PROMPT},
                                           {"role": "user", "content": question}]}).encode()
        request = urllib.request.Request(s.llm_url, data=payload, headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + s.llm_key})
        try:
            with urllib.request.urlopen(request, timeout=s.llm_timeout) as response:
                result = json.loads(response.read(65536))
            value = json.loads(result["choices"][0]["message"]["content"])["intent"]
            return value if value in ("ticket", "latest", "guide", "unknown") else "unknown"
        except Exception:
            logging.getLogger(__name__).warning("model_fallback")
            return "unknown"
