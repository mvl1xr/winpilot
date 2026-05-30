import time
from config import SESSION_TIMEOUT


class AuthManager:
    def __init__(self):
        self._sessions: dict[int, float] = {}

    def authorize(self, user_id: int):
        self._sessions[user_id] = time.time()

    def is_authed(self, user_id: int) -> bool:
        ts = self._sessions.get(user_id)
        if ts is None:
            return False
        if time.time() - ts > SESSION_TIMEOUT:
            del self._sessions[user_id]
            return False
        return True

    def logout(self, user_id: int):
        self._sessions.pop(user_id, None)

    def refresh(self, user_id: int):
        """Обновить время сессии при активности."""
        if user_id in self._sessions:
            self._sessions[user_id] = time.time()


auth_manager = AuthManager()