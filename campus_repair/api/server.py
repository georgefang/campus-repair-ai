import json
import logging
import time
import uuid
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from campus_repair.config import ROOT
from campus_repair.services.tickets import BusinessError

LOG = logging.getLogger("campus_repair")

SUCCESS_STATUS = 200
SERVER_WRONG = 500
class Server(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, address, agent, sessions):
        self.agent, self.sessions = agent, sessions
        super().__init__(address, Handler)

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass  # 只写结构化日志，不写用户问题、口令与会话

    def token(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
            return cookie["session"].value if "session" in cookie else ""
        except Exception:
            return ""

    def respond(self, status, body, cookie=None, html=False):
        data = body.encode() if html else json.dumps(dict(body, request_id=self.request_id), ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8" if html else "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Request-ID", self.request_id)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(data)
        LOG.info(json.dumps({"request_id": self.request_id, "status": status,
                             "error_type": "service_unavailable" if status == 503 else None,
                             "elapsed_ms": round((time.monotonic()-self.started)*1000)}))

    def body(self):
        if self.headers.get("X-Requested-With") != "campus-repair":
            raise BusinessError(403, "请求来源校验失败")
        if self.headers.get_content_type() != "application/json":
            raise BusinessError(415, "请使用 application/json")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise BusinessError(413, "请求体大小无效")
            value = json.loads(self.rfile.read(size))
            if not isinstance(value, dict):
                raise ValueError()
            return value
        except (ValueError, UnicodeError) as exc:
            raise BusinessError(400, "JSON 请求格式无效") from exc

    def handle_request(self):
        self.request_id, self.started = uuid.uuid4().hex, time.monotonic()
        try:
            self.route()
        except BusinessError as exc:
            self.respond(exc.status, {"answer": exc.message, "error": exc.message})
        except Exception:
            LOG.exception("unexpected_error request_id=%s", self.request_id)
            self.respond(SERVER_WRONG, {"answer": "服务出现异常，请稍后重试"})

    do_GET = handle_request
    do_POST = handle_request

    def route(self):
        path = urlsplit(self.path).path
        user = self.server.sessions.user(self.token())
        if self.command == "GET":
            if path == "/":
                return self.respond(SUCCESS_STATUS, (ROOT / "web/index.html").read_text(encoding="utf-8"), html=True)
            if path == "/health":
                return self.respond(200, {"status": "ok", "version": "1.0.0"})
            if path == "/api/me":
                return self.respond(200, {"user": user})
            if path.startswith("/api/tickets/"):
                number = path.removeprefix("/api/tickets/")
                service = self.server.agent.tickets
                row = service.latest(user) if number == "latest" else service.get(number, user)
                return self.respond(200, {"ticket": row})
        elif self.command == "POST":
            body = self.body()
            if path == "/api/login":
                if set(body) != {"username", "password"} or not all(isinstance(v, str) for v in body.values()):
                    raise BusinessError(400, "请提供 username 与 password")
                token = self.server.sessions.login(body["username"], body["password"])
                if not token:
                    raise BusinessError(401, "账号或密码错误")
                return self.respond(200, {"user": body["username"]}, "session=" + token + "; HttpOnly; SameSite=Strict; Path=/; Max-Age=3600")
            if path == "/api/logout":
                self.server.sessions.logout(self.token())
                return self.respond(200, {"ok": True}, "session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
            if path == "/api/chat":
                question = body.get("message")
                if set(body) != {"message"} or not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
                    raise BusinessError(400, "仅接受 message 字段，长度为 1～1000 字符")
                return self.respond(200, self.server.agent.answer(question.strip(), user))
        raise BusinessError(404, "接口不存在")
