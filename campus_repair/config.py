import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load_env(path):
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())

@dataclass(frozen=True)
class Settings:
    database: str
    passwords: dict
    port: int = 8000
    llm_url: str = ""
    llm_model: str = ""
    llm_key: str = ""
    llm_timeout: float = 5

    @classmethod
    def from_env(cls):
        load_env(ROOT / ".env")
        required = ("APP_ENV", "DATABASE_PATH", "DEMO_PASSWORD_A", "DEMO_PASSWORD_B")
        missing = [key for key in required if not os.environ.get(key)]
        if missing:
            raise ValueError("缺少配置: " + ", ".join(missing))
        if os.environ["APP_ENV"] not in ("development", "test"):
            raise ValueError("此教学服务仅支持 development/test；生产环境须接入学校认证系统")
        db = Path(os.environ["DATABASE_PATH"])
        if not db.is_absolute():
            db = ROOT / db
        url = os.getenv("LLM_URL", "")
        if url and (not url.startswith("https://") or not os.getenv("LLM_MODEL") or not os.getenv("LLM_API_KEY")):
            raise ValueError("模型配置需要 HTTPS LLM_URL、LLM_MODEL 和 LLM_API_KEY")
        return cls(str(db), {u: os.environ['DEMO_PASSWORD_' + u] for u in ('A','B')},
                   int(os.getenv("PORT", "8000")), url, os.getenv("LLM_MODEL", ""),
                   os.getenv("LLM_API_KEY", ""), float(os.getenv("LLM_TIMEOUT", "5")))
