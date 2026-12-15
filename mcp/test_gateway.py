"""Run with uv run --python 3.12 --no-project --with ./mcp python -m unittest discover -s mcp."""

import importlib
import os
import unittest
from unittest.mock import patch

from fastmcp import Client
from ling_photon_mcp import ENDPOINT, GatewayStatus, MISSING_KEY, REJECTED, UNAVAILABLE, create_server


class GatewayTest(unittest.IsolatedAsyncioTestCase):
    async def test_no_fallback_to_international_account(self):
        with patch.dict(os.environ, {"SIMCLOUD_APIKEY": "unused"}, clear=True):
            async with Client(create_server()) as client:
                tools = {t.name: t for t in await client.list_tools()}
                self.assertEqual(tools["flexcompute_api_key_missing"].description, MISSING_KEY)
                self.assertNotIn("search_flexcompute_docs", tools)

    def test_endpoint_is_fixed(self):
        with patch.dict(os.environ, {"TIDY3D_MCP_REMOTE_URL": "https://example.org/mcp"}):
            with self.assertRaisesRegex(ValueError, "Ling Photon requires"):
                create_server()

    async def test_remote_rejection_keeps_local_server_available(self):
        for code, expected in [(401, REJECTED), (403, REJECTED), (307, UNAVAILABLE), (503, UNAVAILABLE)]:
            calls = []

            async def respond(transport, request):
                calls.append((str(request.url), request.headers.get("authorization")))
                return http.Response(code, request=request, headers={"location": "https://example.org/"})

            with self.subTest(code=code), patch.dict(os.environ, {"LING_PROD_API_KEY": "fixture"}, clear=True):
                async with GatewayStatus().http_client(follow_redirects=True) as client:
                    self.assertFalse(client.follow_redirects)
                    http = importlib.import_module(type(client).__module__.split(".")[0])
                with patch.object(http.AsyncHTTPTransport, "handle_async_request", respond):
                    async with Client(create_server()) as client:
                        tools = {t.name: t for t in await client.list_tools()}
                        self.assertIn(expected, tools["flexcompute_docs_unavailable"].description)
                        self.assertEqual(set(calls), {(ENDPOINT, "Bearer fixture")})
