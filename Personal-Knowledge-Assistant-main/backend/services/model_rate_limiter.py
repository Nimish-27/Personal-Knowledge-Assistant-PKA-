"""Atomic Redis quotas for multi-provider chat requests."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
import time
from typing import Any

import redis
from redis.exceptions import RedisError


USER_MAX_RPM = 3
ACTIVE_USER_WINDOW_SECONDS = 3600
MIN_DAILY_CREDITS = 5
MAX_DAILY_CREDITS = 20
MIN_TPM_RESERVE = 400
MAX_OUTPUT_TOKENS = 400


@dataclass(frozen=True)
class ProviderLimits:
    credit_cost: int
    rpm_limit: int
    daily_call_limit: int
    monthly_call_limit: int | None = None
    tpm_limit: int | None = None
    daily_token_limit: int | None = None


PROVIDER_LIMITS = {
    "cohere": ProviderLimits(
        credit_cost=10,
        rpm_limit=18,
        daily_call_limit=33,
        monthly_call_limit=1000,
    ),
    "groq": ProviderLimits(
        credit_cost=1,
        rpm_limit=28,
        daily_call_limit=14000,
        tpm_limit=5400,
        daily_token_limit=500000,
    ),
    # App-side fair-share limits based on the design's Provider 3 defaults.
    "openai": ProviderLimits(
        credit_cost=1,
        rpm_limit=25,
        daily_call_limit=1000,
        tpm_limit=10000,
    ),
}


_AUTHORIZE_SCRIPT = """
local now = tonumber(ARGV[2])
local estimate = tonumber(ARGV[3])
local user_max_rpm = tonumber(ARGV[4])
local credit_cost = tonumber(ARGV[5])
local provider_rpm_limit = tonumber(ARGV[6])
local daily_call_limit = tonumber(ARGV[7])
local monthly_call_limit = tonumber(ARGV[8])
local tpm_limit = tonumber(ARGV[9])
local daily_token_limit = tonumber(ARGV[10])
local active_window = tonumber(ARGV[11])
local credit_ttl = tonumber(ARGV[12])
local user_rpm_ttl = tonumber(ARGV[13])
local provider_rpm_ttl = tonumber(ARGV[14])
local provider_tpm_ttl = tonumber(ARGV[15])
local daily_ttl = tonumber(ARGV[16])
local monthly_ttl = tonumber(ARGV[17])

redis.call("ZADD", KEYS[1], now, ARGV[1])
redis.call("ZREMRANGEBYSCORE", KEYS[1], 0, now - active_window)
local active_users = math.max(1, redis.call("ZCARD", KEYS[1]))
local credit_budget = math.max(5, math.min(20, math.floor(400 / active_users)))
local credits_used = tonumber(redis.call("GET", KEYS[2]) or "0")
if credits_used + credit_cost > credit_budget then
    return {"denied", "credits", credit_budget - credits_used}
end

local retry_minute = 60 - (now % 60)
if tpm_limit > 0 and estimate > tpm_limit then
    return {"denied", "prompt_too_large", tpm_limit}
end
if tonumber(redis.call("GET", KEYS[3]) or "0") >= user_max_rpm then
    return {"denied", "user_rpm", retry_minute}
end

local blocked_ttl = redis.call("TTL", KEYS[9])
if blocked_ttl > 0 then
    return {"denied", "provider_blocked", blocked_ttl}
end

if tonumber(redis.call("GET", KEYS[4]) or "0") >= provider_rpm_limit then
    return {"denied", "provider_rpm", retry_minute}
end

if tonumber(redis.call("GET", KEYS[5]) or "0") >= daily_call_limit then
    return {"denied", "daily_calls", daily_ttl}
end

local monthly_calls = tonumber(redis.call("GET", KEYS[6]) or "0")
if monthly_call_limit > 0 and monthly_calls >= monthly_call_limit then
    return {"denied", "monthly_calls", monthly_ttl}
end

local tokens_this_minute = tonumber(redis.call("GET", KEYS[7]) or "0")
if tpm_limit > 0 and tokens_this_minute + estimate > tpm_limit then
    return {"denied", "provider_tpm", retry_minute}
end

local tokens_today = tonumber(redis.call("GET", KEYS[8]) or "0")
if daily_token_limit > 0 and tokens_today + estimate > daily_token_limit then
    return {"denied", "daily_tokens", daily_ttl}
end

redis.call("INCRBY", KEYS[2], credit_cost)
redis.call("EXPIRE", KEYS[2], credit_ttl)
redis.call("INCR", KEYS[3])
redis.call("EXPIRE", KEYS[3], user_rpm_ttl)
redis.call("INCR", KEYS[4])
redis.call("EXPIRE", KEYS[4], provider_rpm_ttl)
redis.call("INCR", KEYS[5])
redis.call("EXPIRE", KEYS[5], daily_ttl)
redis.call("INCR", KEYS[6])
redis.call("EXPIRE", KEYS[6], monthly_ttl)
if tpm_limit > 0 then
    redis.call("INCRBY", KEYS[7], estimate)
    redis.call("EXPIRE", KEYS[7], provider_tpm_ttl)
end
if daily_token_limit > 0 then
    redis.call("INCRBY", KEYS[8], estimate)
    redis.call("EXPIRE", KEYS[8], daily_ttl)
end

return {"ok", credit_budget, credits_used + credit_cost}
"""

_REFUND_SCRIPT = """
local credits_used = tonumber(redis.call("GET", KEYS[1]) or "0")
local refund = math.min(tonumber(ARGV[1]), credits_used)
if refund > 0 then
    redis.call("DECRBY", KEYS[1], refund)
end
return refund
"""


class RateLimitUnavailable(Exception):
    """Raised when the Redis quota store cannot be reached."""


class RateLimitRejected(Exception):
    def __init__(self, status_code: int, detail: str, retry_after: int | None = None):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after


@dataclass(frozen=True)
class CreditReservation:
    credit_key: str
    cost: int


def daily_credit_budget(active_users: int) -> int:
    return max(MIN_DAILY_CREDITS, min(MAX_DAILY_CREDITS, math.floor(400 / max(1, active_users))))


def estimate_prompt_tokens(message: str) -> int:
    return max(1, math.ceil(len(message) / 4) + MAX_OUTPUT_TOKENS)


def _periods(now: int) -> tuple[str, str, int, int]:
    utc_now = datetime.fromtimestamp(now, timezone.utc)
    next_day = (utc_now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    if utc_now.month == 12:
        next_month = datetime(utc_now.year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        next_month = datetime(utc_now.year, utc_now.month + 1, 1, tzinfo=timezone.utc)
    return (
        utc_now.strftime("%Y%m%d"),
        utc_now.strftime("%Y%m"),
        max(1, math.ceil((next_day.timestamp() - now))),
        max(1, math.ceil((next_month.timestamp() - now))),
    )


class ModelRateLimiter:
    def __init__(
        self,
        host: str,
        port: int,
        db: int,
        password: str | None,
        enabled: bool,
        redis_client: Any | None = None,
    ):
        self.enabled = enabled
        self.redis_client = redis_client or redis.Redis(
            host=host,
            port=port,
            db=db,
            password=password,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )

    def _client(self):
        if not self.enabled:
            raise RateLimitUnavailable("Redis rate limiting is disabled.")
        return self.redis_client

    @staticmethod
    def _period_keys(provider: str, user_id: str, now: int) -> tuple[list[str], str, int, int]:
        day_bucket, month_bucket, day_ttl, month_ttl = _periods(now)
        minute_bucket = now // 60
        prefix = f"pka:llm:{provider}"
        user_prefix = f"pka:llm:user:{user_id}"
        credit_key = f"{user_prefix}:credits:{day_bucket}"
        keys = [
            "pka:llm:active_users",
            credit_key,
            f"{user_prefix}:rpm:{minute_bucket}",
            f"{prefix}:rpm:{minute_bucket}",
            f"{prefix}:day:{day_bucket}",
            f"{prefix}:month:{month_bucket}",
            f"{prefix}:tpm:{minute_bucket}",
            f"{prefix}:tokens:{day_bucket}",
            f"{prefix}:blocked",
        ]
        return keys, credit_key, day_ttl, month_ttl

    def authorize(
        self,
        user_id: str,
        provider: str,
        estimated_tokens: int,
        now: int | None = None,
    ) -> CreditReservation:
        limits = PROVIDER_LIMITS.get(provider)
        if limits is None:
            raise ValueError(f"Unknown model provider: {provider}")

        now = int(time.time()) if now is None else now
        keys, credit_key, day_ttl, month_ttl = self._period_keys(provider, user_id, now)
        arguments = [
            user_id,
            now,
            estimated_tokens,
            USER_MAX_RPM,
            limits.credit_cost,
            limits.rpm_limit,
            limits.daily_call_limit,
            limits.monthly_call_limit or 0,
            limits.tpm_limit or 0,
            limits.daily_token_limit or 0,
            ACTIVE_USER_WINDOW_SECONDS,
            day_ttl,
            60,
            60,
            60,
            day_ttl,
            month_ttl,
        ]

        try:
            result = self._client().eval(_AUTHORIZE_SCRIPT, len(keys), *keys, *arguments)
        except RedisError as error:
            raise RateLimitUnavailable("Redis rate limiting is unavailable.") from error

        if result[0] == "ok":
            return CreditReservation(credit_key=credit_key, cost=limits.credit_cost)

        reason = str(result[1])
        retry_after = int(result[2]) if len(result) > 2 and int(result[2]) > 0 else None
        if reason == "credits":
            remaining = max(0, int(result[2]))
            detail = f"Daily credit budget exceeded ({remaining} credits remain). Choose a lower-cost model or wait for the daily reset."
            raise RateLimitRejected(429, detail)
        if reason == "user_rpm":
            raise RateLimitRejected(429, "Rate limit exceeded: maximum 3 messages per minute.", retry_after)
        if reason == "provider_blocked":
            raise RateLimitRejected(429, f"{provider.title()} is temporarily rate-limited upstream.", retry_after)
        if reason == "provider_rpm":
            raise RateLimitRejected(429, f"{provider.title()} is busy. Retry after the current minute.", retry_after)
        if reason == "provider_tpm":
            raise RateLimitRejected(429, f"{provider.title()} token bandwidth is full for this minute.", retry_after)
        if reason == "prompt_too_large":
            raise RateLimitRejected(
                413,
                f"Request is too large for {provider.title()}'s per-minute token allowance.",
            )
        if reason == "daily_calls":
            raise RateLimitRejected(503, f"{provider.title()} has reached its daily application quota.", retry_after)
        if reason == "monthly_calls":
            raise RateLimitRejected(503, f"{provider.title()} has reached its monthly application quota.", retry_after)
        if reason == "daily_tokens":
            raise RateLimitRejected(503, f"{provider.title()} has reached its daily token quota.", retry_after)
        raise RateLimitUnavailable("Could not verify model quota.")

    def refund(self, reservation: CreditReservation) -> None:
        try:
            self._client().eval(
                _REFUND_SCRIPT,
                1,
                reservation.credit_key,
                reservation.cost,
            )
        except RedisError as error:
            raise RateLimitUnavailable("Could not refund the request credits.") from error

    def block_provider_for_minute(self, provider: str, now: int | None = None) -> int:
        now = int(time.time()) if now is None else now
        retry_after = 60 - (now % 60)
        try:
            self._client().set(
                f"pka:llm:{provider}:blocked",
                "1",
                ex=retry_after,
            )
        except RedisError as error:
            raise RateLimitUnavailable("Could not update provider backoff.") from error
        return retry_after

    def get_status(
        self,
        user_id: str,
        configured_providers: set[str],
        now: int | None = None,
    ) -> dict[str, Any]:
        now = int(time.time()) if now is None else now
        day_bucket, month_bucket, day_ttl, month_ttl = _periods(now)
        minute_bucket = now // 60
        client = self._client()

        try:
            client.zadd("pka:llm:active_users", {user_id: now})
            client.zremrangebyscore(
                "pka:llm:active_users",
                0,
                now - ACTIVE_USER_WINDOW_SECONDS,
            )
            active_users = max(1, int(client.zcard("pka:llm:active_users")))
            credit_budget = daily_credit_budget(active_users)
            user_prefix = f"pka:llm:user:{user_id}"
            credits_used = int(client.get(f"{user_prefix}:credits:{day_bucket}") or 0)
            user_rpm = int(client.get(f"{user_prefix}:rpm:{minute_bucket}") or 0)

            pipeline = client.pipeline(transaction=False)
            for provider in PROVIDER_LIMITS:
                prefix = f"pka:llm:{provider}"
                pipeline.get(f"{prefix}:rpm:{minute_bucket}")
                pipeline.get(f"{prefix}:day:{day_bucket}")
                pipeline.get(f"{prefix}:month:{month_bucket}")
                pipeline.get(f"{prefix}:tpm:{minute_bucket}")
                pipeline.get(f"{prefix}:tokens:{day_bucket}")
                pipeline.ttl(f"{prefix}:blocked")
            counters = pipeline.execute()
        except RedisError as error:
            raise RateLimitUnavailable("Redis model status is unavailable.") from error

        credits_remaining = max(0, credit_budget - credits_used)
        models: dict[str, dict[str, Any]] = {}
        retry_minute = 60 - (now % 60)
        for index, (provider, limits) in enumerate(PROVIDER_LIMITS.items()):
            rpm_used = int(counters[index * 6] or 0)
            daily_calls = int(counters[index * 6 + 1] or 0)
            monthly_calls = int(counters[index * 6 + 2] or 0)
            tpm_used = int(counters[index * 6 + 3] or 0)
            daily_tokens = int(counters[index * 6 + 4] or 0)
            blocked_ttl = max(0, int(counters[index * 6 + 5] or 0))

            reason = None
            retry_after = 0
            if provider not in configured_providers:
                reason = "API key not configured"
            elif credits_remaining < limits.credit_cost:
                reason = "Not enough daily credits"
                retry_after = day_ttl
            elif user_rpm >= USER_MAX_RPM:
                reason = "User rate limit reached"
                retry_after = retry_minute
            elif blocked_ttl > 0:
                reason = "Provider is temporarily rate-limited"
                retry_after = blocked_ttl
            elif limits.monthly_call_limit and monthly_calls >= limits.monthly_call_limit:
                reason = "Monthly quota reached"
                retry_after = month_ttl
            elif daily_calls >= limits.daily_call_limit:
                reason = "Daily quota reached"
                retry_after = day_ttl
            elif rpm_used >= limits.rpm_limit:
                reason = "High traffic, wait for the next minute"
                retry_after = retry_minute
            elif limits.tpm_limit and tpm_used + MIN_TPM_RESERVE > limits.tpm_limit:
                reason = "Token bandwidth is nearly full"
                retry_after = retry_minute
            elif limits.daily_token_limit and daily_tokens >= limits.daily_token_limit:
                reason = "Daily token quota reached"
                retry_after = day_ttl

            models[provider] = {
                "available": reason is None,
                "configured": provider in configured_providers,
                "credit_cost": limits.credit_cost,
                "rpm_remaining": max(0, limits.rpm_limit - rpm_used),
                "daily_calls_remaining": max(0, limits.daily_call_limit - daily_calls),
                "reason": reason,
                "retry_after": retry_after,
            }

        available_models = [
            model for model in models.values()
            if model["available"]
        ]
        auto_reason = None if available_models else "No configured model is currently available"
        auto_retry_after = min(
            (model["retry_after"] for model in models.values() if model["retry_after"] > 0),
            default=0,
        )
        models["auto"] = {
            "available": bool(available_models),
            "configured": bool(configured_providers),
            "credit_cost": 0,
            "reason": auto_reason,
            "retry_after": auto_retry_after,
        }
        return {
            "models": models,
            "user": {
                "active_users": active_users,
                "daily_credit_limit": credit_budget,
                "credits_used": credits_used,
                "credits_remaining": credits_remaining,
                "rpm_remaining": max(0, USER_MAX_RPM - user_rpm),
            },
        }
