import os
import subprocess
import sys
import unittest
from unittest.mock import patch

import httpx

from backend.app.ai import provider


class ProviderTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.multiple(provider.config, AI_PROVIDER="groq", GROQ_API_KEY="synthetic", AI_ERROR=""))
        self.enterContext(patch.object(provider, "_retry_at", 0))
        self.post = self.enterContext(patch.object(httpx.AsyncClient, "post"))

    async def test_configuration(self):
        env = dict(os.environ, AI_PROVIDER="groq", GROQ_API_KEY="")
        subprocess.run([sys.executable, "-c", "from backend.app.core.config import AI_ERROR; "
                        "assert 'GROQ_API_KEY' in AI_ERROR"], env=env, check=True)
        with patch.object(provider.config, "GROQ_API_KEY", ""):
            self.assertFalse((await provider.query_advice("test"))[0])
        self.post.assert_not_called()

    async def test_static(self):
        with patch.object(provider.config, "AI_ERROR", "AI disabled"):
            self.assertFalse((await provider.query_advice("test"))[0])
        self.post.assert_not_called()

    async def test_structured(self):
        for content, reason, valid in [
            ('{"advice":"Pin images"}', "stop", True),
            ("", "stop", False), ("{}", "stop", False), ("bad", "stop", False),
            ('{"advice":"synthetic"}', "stop", False), ('{"advice":"ok"}', "length", False),
            ('{"advice":""}', "stop", False), ('{"advice":[]}', "stop", False),
        ]:
            self.post.return_value = httpx.Response(200, json={"choices": [
                {"message": {"content": content}, "finish_reason": reason}]})
            self.assertEqual((await provider.query_advice("test"))[0], valid)
        self.assertEqual(self.post.call_args.args[0], "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(self.post.call_args.kwargs["headers"]["Authorization"], "Bearer synthetic")

    async def test_errors(self):
        for status in (401, 403, 500, 429):
            self.post.return_value = httpx.Response(status, text="synthetic")
            self.assertEqual(await provider.query_advice("test"), (False, f"HTTP {status}"))
        self.assertEqual(await provider.query_advice("test"), (False, "HTTP 429"))
        self.assertEqual(self.post.call_count, 4)

    async def test_network(self):
        for exc in (httpx.ConnectError, httpx.ReadTimeout):
            self.post.side_effect = exc("synthetic")
            ok, msg = await provider.query_advice("test")
            self.assertFalse(ok)
            self.assertNotIn("synthetic", msg)
