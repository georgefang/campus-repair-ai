import secrets
import time
import threading
import hmac

TTL = 3600
class Sessions:
    def __init__(self, passwords, ttl=TTL):
        self.passwords, self.ttl = passwords, ttl
        self.records = {}
        self.lock = threading.Lock()

    def login(self, user, password):
        expected = self.passwords.get(user)
        if expected is None or not hmac.compare_digest(expected.encode(), password.encode()):
            return None
        with self.lock:
            now = time.time()
            self.records = {k:v for k,v in self.records.items() if v[1] > now}
            if len(self.records) >= 1000:
                self.records.pop(next(iter(self.records)))
            token = secrets.token_urlsafe(32)
            self.records[token] = (user, now + self.ttl)
        return token

    def user(self, token):
        with self.lock:
            record = self.records.get(token)
            if record and record[1] > time.time():
                return record[0]
            self.records.pop(token, None)
        return None

    def logout(self, token):
        with self.lock:
            self.records.pop(token, None)
