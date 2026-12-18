import asyncio
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from backend.main import (
    ChatMessage,
    _resolve_model_provider,
    assistants,
    chat,
    settings,
)
from backend.services.assistant_service import HybridAssistant
from backend.services.model_rate_limiter import CreditReservation, RateLimitRejected


class StubCache:
    def __init__(self):
        self.keys = []
        self.values = {}

    def get(self, _key):
        self.keys.append(_key)
        return self.values.get(_key)

    def set(self, key, value):
        self.values[key] = value


class StubAssistant:
    is_initialized = True

    def __init__(self, failing_provider=None):
        self.providers = []
        self.source_modes = []
        self.failing_provider = failing_provider
        self.cache = StubCache()

    def ask(self, question, model_provider=None, source_mode="auto"):
        self.providers.append(model_provider)
        self.source_modes.append(source_mode)
        if model_provider == self.failing_provider:
            return {
                "answer": "Provider rate limit",
                "source_type": "error",
                "sources": [],
                "provider_status_code": 429,
            }
        return {
            "answer": f"Answer to: {question}",
            "source_type": "knowledge_base",
            "sources": [{"source": "notes.pdf"}],
        }


class ChatApiTests(unittest.TestCase):
    def _chat(self, message, resolved_provider="cohere", assistant=None):
        assistant = assistant or StubAssistant()
        with (
            patch.dict(assistants, {"test-user": assistant}),
            patch(
                "backend.main._model_providers_for_request",
                return_value=[resolved_provider],
            ),
            patch(
                "backend.main.model_rate_limiter.authorize",
                return_value=CreditReservation("credit-key", 1),
            ),
        ):
            response = asyncio.run(chat(message, {"id": "test-user"}))
        return response, assistant

    def test_chat_includes_source_label_when_guardrails_are_enabled(self):
        response, _ = self._chat(ChatMessage(message="Question"))

        self.assertEqual(response.message, "Answered from your knowledge base.")
        self.assertTrue(response.guardrails_enabled)

    def test_chat_omits_source_label_when_guardrails_are_disabled(self):
        response, _ = self._chat(
            ChatMessage(message="Question", use_guardrails=False)
        )

        self.assertIsNone(response.message)
        self.assertFalse(response.guardrails_enabled)
        self.assertEqual(response.answer, "Answer to: Question")

    def test_chat_passes_selected_provider_to_assistant(self):
        _, assistant = self._chat(
            ChatMessage(message="Question", provider="openai"),
            resolved_provider="openai",
        )

        self.assertEqual(assistant.providers, ["openai"])

    def test_chat_passes_selected_source_mode_to_assistant(self):
        _, assistant = self._chat(
            ChatMessage(message="Question", source_mode="general")
        )

        self.assertEqual(assistant.source_modes, ["general"])

    def test_general_source_mode_skips_document_retrieval(self):
        assistant = HybridAssistant.__new__(HybridAssistant)
        assistant.is_initialized = True
        assistant.llm_provider = "cohere"
        assistant.cache = StubCache()
        assistant.vector_store = object()

        with (
            patch.object(assistant, "_chains_for_provider", return_value=(None, "general-chain")),
            patch.object(
                assistant,
                "_answer_general_question",
                return_value={
                    "answer": "General answer",
                    "source_type": "general_knowledge",
                    "sources": [],
                },
            ) as answer_general,
        ):
            result = assistant.ask("Question", source_mode="general")

        answer_general.assert_called_once_with("Question", "general-chain")
        self.assertEqual(result["source_type"], "general_knowledge")
        self.assertEqual(assistant.cache.keys, ["cohere:general:Question"])

    def test_documents_mode_returns_helpful_message_without_falling_back(self):
        assistant = HybridAssistant.__new__(HybridAssistant)
        assistant.is_initialized = True
        assistant.llm_provider = "cohere"
        assistant.cache = StubCache()
        assistant.vector_store = type(
            "EmptyVectorStore",
            (),
            {"is_query_relevant": lambda *_args, **_kwargs: (False, [], [])},
        )()

        with (
            patch.object(assistant, "_chains_for_provider", return_value=(None, "general-chain")),
            patch.object(assistant, "_answer_general_question") as answer_general,
        ):
            result = assistant.ask("Question", source_mode="documents")

        answer_general.assert_not_called()
        self.assertIn("uploaded documents", result["answer"])
        self.assertTrue(result["_no_llm_usage"])
        self.assertEqual(assistant.cache.keys, ["cohere:documents:Question"])

    def test_auto_falls_back_when_a_provider_is_quota_limited(self):
        assistant = StubAssistant()
        reservation = CreditReservation("credit-key", 1)
        with (
            patch.dict(assistants, {"test-user": assistant}),
            patch(
                "backend.main._model_providers_for_request",
                return_value=["cohere", "groq"],
            ),
            patch(
                "backend.main.model_rate_limiter.authorize",
                side_effect=[
                    RateLimitRejected(503, "Cohere quota reached.", 120),
                    reservation,
                ],
            ),
        ):
            response = asyncio.run(chat(ChatMessage(message="Question"), {"id": "test-user"}))

        self.assertEqual(assistant.providers, ["groq"])
        self.assertEqual(response.provider, "groq")

    def test_document_search_without_results_refunds_the_model_credit(self):
        assistant = StubAssistant()
        reservation = CreditReservation("credit-key", 1)
        with (
            patch.dict(assistants, {"test-user": assistant}),
            patch(
                "backend.main._model_providers_for_request",
                return_value=["groq"],
            ),
            patch(
                "backend.main.model_rate_limiter.authorize",
                return_value=reservation,
            ),
            patch("backend.main.model_rate_limiter.refund") as refund,
            patch.object(
                assistant,
                "ask",
                return_value={
                    "answer": "No matching documents.",
                    "source_type": "knowledge_base",
                    "sources": [],
                    "_no_llm_usage": True,
                },
            ),
        ):
            response = asyncio.run(
                chat(
                    ChatMessage(message="Question", source_mode="documents"),
                    {"id": "test-user"},
                )
            )

        refund.assert_called_once_with(reservation)
        self.assertEqual(response.answer, "No matching documents.")
        self.assertEqual(response.source_mode, "documents")

    def test_auto_falls_back_on_upstream_429_and_refunds_credits(self):
        assistant = StubAssistant(failing_provider="cohere")
        reservation = CreditReservation("credit-key", 1)
        with (
            patch.dict(assistants, {"test-user": assistant}),
            patch(
                "backend.main._model_providers_for_request",
                return_value=["cohere", "groq"],
            ),
            patch(
                "backend.main.model_rate_limiter.authorize",
                return_value=reservation,
            ),
            patch("backend.main.model_rate_limiter.refund") as refund,
            patch(
                "backend.main.model_rate_limiter.block_provider_for_minute",
                return_value=30,
            ) as block_provider,
        ):
            response = asyncio.run(chat(ChatMessage(message="Question"), {"id": "test-user"}))

        self.assertEqual(assistant.providers, ["cohere", "groq"])
        self.assertEqual(response.provider, "groq")
        refund.assert_called_once_with(reservation)
        block_provider.assert_called_once_with("cohere")

    def test_explicit_provider_does_not_fall_back_when_limited(self):
        assistant = StubAssistant()
        with (
            patch.dict(assistants, {"test-user": assistant}),
            patch(
                "backend.main._model_providers_for_request",
                return_value=["openai"],
            ),
            patch(
                "backend.main.model_rate_limiter.authorize",
                side_effect=RateLimitRejected(429, "OpenAI is busy.", 20),
            ) as authorize,
        ):
            with self.assertRaises(HTTPException) as error:
                asyncio.run(
                    chat(
                        ChatMessage(message="Question", provider="openai"),
                        {"id": "test-user"},
                    )
                )

        self.assertEqual(error.exception.status_code, 429)
        self.assertEqual(error.exception.headers["Retry-After"], "20")
        authorize.assert_called_once()
        self.assertEqual(assistant.providers, [])

    def test_auto_uses_default_provider_or_an_available_fallback(self):
        with (
            patch.object(settings, "LLM_PROVIDER", "cohere"),
            patch.object(settings, "COHERE_API_KEY", None),
            patch.object(settings, "GROQ_API_KEY", "groq-test-key"),
            patch.object(settings, "OPENAI_API_KEY", "openai-test-key"),
        ):
            self.assertEqual(_resolve_model_provider("auto"), "groq")

    def test_explicit_provider_requires_its_api_key(self):
        with patch.object(settings, "OPENAI_API_KEY", None):
            with self.assertRaises(HTTPException) as error:
                _resolve_model_provider("openai")

        self.assertEqual(error.exception.status_code, 400)

    def test_provider_specific_chains_are_cached_without_switching_default(self):
        assistant = HybridAssistant.__new__(HybridAssistant)
        assistant.llm_provider = "cohere"
        assistant.rag_chain = "cohere-rag"
        assistant.general_chain = "cohere-general"
        assistant._provider_chains = {
            "cohere": ("cohere-rag", "cohere-general")
        }

        with (
            patch(
                "backend.services.assistant_service.LLMFactory.create",
                return_value=object(),
            ),
            patch.object(
                assistant,
                "_build_chains",
                return_value=("groq-rag", "groq-general", None),
            ) as build_chains,
        ):
            self.assertEqual(
                assistant._chains_for_provider("groq"),
                ("groq-rag", "groq-general"),
            )
            self.assertEqual(
                assistant._chains_for_provider("groq"),
                ("groq-rag", "groq-general"),
            )

        build_chains.assert_called_once()
        self.assertEqual(assistant.llm_provider, "cohere")


if __name__ == "__main__":
    unittest.main()
