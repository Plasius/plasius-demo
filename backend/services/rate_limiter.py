import asyncio
import time
from datetime import date

from sqlalchemy.orm import Session
from sqlalchemy import text


class TokenBucket:
    """Async token bucket for per-minute rate limiting."""

    def __init__(self, rate: float, capacity: int):
        self._rate = rate          # tokens added per second
        self._capacity = capacity
        self._tokens = float(capacity)
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: int = 1) -> None:
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_refill
            self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
            self._last_refill = now

            if self._tokens < tokens:
                wait = (tokens - self._tokens) / self._rate
                await asyncio.sleep(wait)
                self._tokens = 0
            else:
                self._tokens -= tokens


class DailyBudget:
    """Tracks daily API call budget persisted in SQLite."""

    def __init__(self, daily_limit: int, api_name: str):
        self._limit = daily_limit
        self._api = api_name
        self._lock = asyncio.Lock()

    def _today(self) -> str:
        return date.today().isoformat()

    def get_used(self, db: Session) -> int:
        row = db.execute(
            text("SELECT count FROM api_call_log WHERE api = :api AND log_date = :d"),
            {"api": self._api, "d": self._today()},
        ).fetchone()
        return row[0] if row else 0

    def remaining(self, db: Session) -> int:
        return max(0, self._limit - self.get_used(db))

    async def acquire(self, db: Session, tokens: int = 1) -> bool:
        async with self._lock:
            used = self.get_used(db)
            if used + tokens > self._limit:
                return False
            db.execute(
                text("""
                    INSERT INTO api_call_log (api, log_date, count)
                    VALUES (:api, :d, :n)
                    ON CONFLICT(api, log_date) DO UPDATE SET count = count + :n
                """),
                {"api": self._api, "d": self._today(), "n": tokens},
            )
            db.commit()
            return True


def ensure_call_log_table(engine) -> None:
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS api_call_log (
                api TEXT NOT NULL,
                log_date TEXT NOT NULL,
                count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (api, log_date)
            )
        """))
        conn.commit()


# Singleton limiters (initialized at startup)
finnhub_limiter: TokenBucket | None = None
edgar_limiter: TokenBucket | None = None


def init_limiters() -> None:
    global finnhub_limiter, edgar_limiter
    finnhub_limiter = TokenBucket(rate=55 / 60, capacity=55)
    edgar_limiter = TokenBucket(rate=8.0, capacity=8)
