import unittest

from backend.services.model_rate_limiter import (
    MAX_OUTPUT_TOKENS,
    CreditReservation,
    ModelRateLimiter,
    RateLimitRejected,
    RateLimitUnavailable,
    daily_credit_budget,
    estimate_prompt_tokens,
)


class FakePipeline:
    def __init__(self, client):
        self.client = client
        self.commands = []

    def get(self, key):
        self.commands.append(("get", key))

    def ttl(self, key):
        self.commands.append(("ttl", key))

    def execute(self):
        return [
            self.client.values.get(key, 0) if command == "get" else -2
            for command, key in self.commands
        ]


class FakeRedis:
    def __init__(self, result=None, active_users=1):
        self.result = result or ["ok", 20, 1]
        self.active_users = active_users
        self.values = {}
        self.eval_calls = []
        self.zadds = []
        self.zremrange_calls = []
        self.zcard_keys = []
        self.pipeline_calls = []

    def eval(self, script, key_count, *arguments):
        self.eval_calls.append((script, key_count, arguments))
        return self.result

    def zadd(self, key, members):
        self.zadds.append((key, members))

    def zremrangebyscore(self, *arguments):
        self.zremrange_calls.append(arguments)
        return 0

    def zcard(self, key):
        self.zcard_keys.append(key)
        return self.active_users

    def get(self, key):
        return self.values.get(key, 0)

    def pipeline(self, transaction=False):
        pipeline = FakePipeline(self)
        self.pipeline_calls.append(transaction)
        return pipeline


class ModelRateLimiterTests(unittest.TestCase):
    def _limiter(self, client):
        return ModelRateLimiter(
            host="localhost",
            port=6379,
            db=0,
            password=None,
            enabled=True,
            redis_client=client,
        )

    def test_daily_credit_budget_scales_with_active_users(self):
        self.assertEqual(daily_credit_budget(1), 20)
        self.assertEqual(daily_credit_budget(40), 10)
        self.assertEqual(daily_credit_budget(100), 5)

    def test_token_estimate_reserves_maximum_output(self):
        self.assertEqual(estimate_prompt_tokens(""), MAX_OUTPUT_TOKENS)
        self.assertEqual(estimate_prompt_tokens("abcd"), MAX_OUTPUT_TOKENS + 1)

    def test_authorize_uses_atomic_redis_script_and_returns_credit_reservation(self):
        client = FakeRedis()
        limiter = self._limiter(client)

        reservation = limiter.authorize(
            "user-1",
            "cohere",
            estimated_tokens=500,
            now=1_700_000_000,
        )

        script, key_count, arguments = client.eval_calls[0]
        self.assertEqual(key_count, 9)
        self.assertIn("ZADD", script)
        self.assertIn("INCRBY", script)
        self.assertEqual(arguments[key_count], "user-1")
        self.assertEqual(reservation.cost, 10)
        self.assertIn(":credits:", reservation.credit_key)

    def test_authorize_returns_retry_after_for_provider_rpm_limit(self):
        limiter = self._limiter(FakeRedis(["denied", "provider_rpm", 19]))

        with self.assertRaises(RateLimitRejected) as error:
            limiter.authorize("user-1", "groq", estimated_tokens=500, now=1_700_000_000)

        self.assertEqual(error.exception.status_code, 429)
        self.assertEqual(error.exception.retry_after, 19)

    def test_refund_uses_atomic_credit_refund_script(self):
        client = FakeRedis()
        limiter = self._limiter(client)

        limiter.refund(CreditReservation("credit-key", 10))

        script, key_count, arguments = client.eval_calls[0]
        self.assertEqual(key_count, 1)
        self.assertIn("DECRBY", script)
        self.assertEqual(arguments, ("credit-key", 10))

    def test_status_uses_current_active_user_fair_share_and_configured_models(self):
        client = FakeRedis(active_users=100)
        client.values["pka:llm:user:user-1:credits:20231114"] = 0
        limiter = self._limiter(client)

        status = limiter.get_status(
            "user-1",
            configured_providers={"groq", "openai"},
            now=1_700_000_000,
        )

        self.assertEqual(status["user"]["daily_credit_limit"], 5)
        self.assertFalse(status["models"]["cohere"]["available"])
        self.assertTrue(status["models"]["groq"]["available"])
        self.assertTrue(status["models"]["auto"]["available"])
        self.assertEqual(client.zadds[0][0], "pka:llm:active_users")

    def test_disabled_redis_rate_limiting_fails_closed(self):
        limiter = ModelRateLimiter(
            host="localhost",
            port=6379,
            db=0,
            password=None,
            enabled=False,
            redis_client=FakeRedis(),
        )

        with self.assertRaises(RateLimitUnavailable):
            limiter.authorize("user-1", "groq", estimated_tokens=500)


if __name__ == "__main__":
    unittest.main()
