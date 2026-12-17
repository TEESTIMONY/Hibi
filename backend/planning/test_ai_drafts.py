import json
from unittest.mock import patch

import httpx
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from .ai_drafts import ENDPOINT, FREE_MODELS


@override_settings(OPENROUTER_API_KEY="synthetic-test-key")
class AIDraftTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.client.force_authenticate(get_user_model().objects.create_user("draft-tester"))

    def draft(self):
        return self.client.post("/api/tasks/draft", {"text": "Ask for the final quote", "today": "2026-12-17"}, format="json")

    @patch("planning.ai_drafts.httpx.post")
    def test_free_routing_and_fallback_model_response(self, post):
        plan = {"title": "Request the final quote", "notes": "", "date": "", "time": "", "duration": 15}
        post.return_value = httpx.Response(200, request=httpx.Request("POST", ENDPOINT), json={
            "model": "fallback/example:free",
            "choices": [{"message": {"content": json.dumps({"plans": [plan]})}}],
        })
        response = self.draft()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"plans": [plan]})
        post.assert_called_once()
        body = post.call_args.kwargs["json"]
        self.assertEqual(body["models"], list(FREE_MODELS))
        self.assertTrue(all(model.endswith(":free") for model in body["models"]))
        self.assertEqual(body["provider"]["max_price"], {"prompt": 0, "completion": 0})

    @patch("planning.ai_drafts.httpx.post")
    def test_quota_error_uses_one_request_and_does_not_expose_provider(self, post):
        post.return_value = httpx.Response(429, json={"error": "provider diagnostic"})
        response = self.draft()
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("provider diagnostic", response.content.decode())
        post.assert_called_once()

    @patch("planning.ai_drafts.httpx.post")
    def test_invalid_provider_result_is_rejected(self, post):
        plan = {"title": "Bad schedule", "notes": "", "date": "", "time": "12:30", "duration": 15}
        post.return_value = httpx.Response(200, request=httpx.Request("POST", ENDPOINT), json={
            "choices": [{"message": {"content": json.dumps({"plans": [plan]})}}],
        })
        self.assertEqual(self.draft().status_code, 502)

    @override_settings(OPENROUTER_API_KEY="")
    @patch("planning.ai_drafts.httpx.post")
    def test_unconfigured_provider_is_unavailable_without_network_call(self, post):
        self.assertEqual(self.draft().status_code, 503)
        post.assert_not_called()
