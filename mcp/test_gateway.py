"""Run with uv run --python 3.12 --no-project --with-editable ./mcp python -m unittest discover -s mcp."""

import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastmcp import Client
from ling_photon_mcp import (
    ENDPOINT, GatewayStatus, MISSING_KEY, REJECTED, UNAVAILABLE, cn_api_key, create_server,
)


class GatewayTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.profile = self.base / "config" / "profiles" / "cn.toml"
        self.profile.parent.mkdir(parents=True)
        env = patch.dict(os.environ, {"TIDY3D_BASE_DIR": str(self.base)}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_only_explicit_profile_key(self):
        for content in (b"invalid", b"\xff", b'apikey="ignored"', b'web=1',
                        b'[web]\napikey=123', b'[web]\napikey="  "'):
            with self.subTest(content=content):
                self.profile.write_bytes(content)
                self.assertIsNone(cn_api_key())

    def test_config_directory_precedence(self):
        os.environ["XDG_CONFIG_HOME"] = str(self.base)
        profile = self.base / "tidy3d" / "profiles" / "cn.toml"
        profile.parent.mkdir(parents=True)
        profile.write_text('[web]\napikey="xdg"')
        self.assertIsNone(cn_api_key())
        del os.environ["TIDY3D_BASE_DIR"]
        self.assertEqual(cn_api_key(), "xdg")

    async def test_no_fallback_to_international_account(self):
        (self.base / "config" / "config.toml").write_text('[web]\napikey="ignored"')
        with patch.dict(os.environ, {"SIMCLOUD_APIKEY": "unused", "LING_PROD_API_KEY": "legacy"}):
            async with Client(create_server()) as client:
                tools = {t.name: t for t in await client.list_tools()}
                self.assertEqual(tools["flexcompute_api_key_missing"].description, MISSING_KEY)
                self.assertNotIn("search_flexcompute_docs", tools)

    def test_endpoint_is_fixed(self):
        with patch.dict(os.environ, {"TIDY3D_MCP_REMOTE_URL": "https://example.org/mcp"}):
            with self.assertRaisesRegex(ValueError, "Ling Photon requires"):
                create_server()

    async def test_remote_rejection_keeps_local_server_available(self):
        self.profile.write_text('[web]\napikey=" fixture "')
        for code, expected in [(401, REJECTED), (403, REJECTED), (307, UNAVAILABLE), (503, UNAVAILABLE)]:
            calls = []

            async def respond(transport, request):
                calls.append((str(request.url), request.headers.get("authorization")))
                return http.Response(code, request=request, headers={"location": "https://example.org/"})

            with self.subTest(code=code):
                async with GatewayStatus().http_client(follow_redirects=True) as client:
                    self.assertFalse(client.follow_redirects)
                    http = importlib.import_module(type(client).__module__.split(".")[0])
                with patch.object(http.AsyncHTTPTransport, "handle_async_request", respond):
                    async with Client(create_server()) as client:
                        tools = {t.name: t for t in await client.list_tools()}
                        self.assertIn(expected, tools["flexcompute_docs_unavailable"].description)
                        self.assertEqual(set(calls), {(ENDPOINT, "Bearer fixture")})
