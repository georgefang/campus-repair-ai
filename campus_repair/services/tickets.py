import re

class BusinessError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message
        super().__init__(message)

class TicketService:
    def __init__(self, repository):
        self.repository = repository

    @staticmethod
    def require_user(user):
        if not user:
            raise BusinessError(401, "请先登录后查询本人工单")

    def _read(self, read, user):
        try:
            row = read()
        except (TimeoutError, ConnectionError) as exc:
            raise BusinessError(503, "工单服务暂不可用，请稍后重试") from exc
        if not row or row["owner"] != user:
            raise BusinessError(404, "找不到可查看的工单")
        return {k: row[k] for k in ("number", "status", "description", "updated_at")}

    def get(self, number, user):
        self.require_user(user)
        if not isinstance(number, str) or not re.fullmatch(r"R[0-9]{3}", number):
            raise BusinessError(400, "工单号格式应为 R 加三位数字，例如 R042")
        return self._read(lambda: self.repository.find(number, user), user)

    def latest(self, user):
        self.require_user(user)
        return self._read(lambda: self.repository.latest(user), user)
