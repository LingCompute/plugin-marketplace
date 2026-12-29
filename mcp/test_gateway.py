"""Run with uv run --python 3.12 --no-project --with-editable ./mcp python -m unittest discover -s mcp."""

import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastmcp import Client, FastMCP
from ling_photon_mcp import (
    ENDPOINT,
    PUBLIC_ENDPOINT,
    REJECTED,
    UNAVAILABLE,
    GatewayStatus,
    cn_api_key,
    create_server,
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
        for content in (
            b"invalid",
            b"\xff",
            b'apikey="ignored"',
            b"web=1",
            b"[web]\napikey=123",
            b'[web]\napikey="  "',
        ):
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

    async def test_anonymous_docs_without_fallback_to_international_account(self):
        (self.base / "config" / "config.toml").write_text('[web]\napikey="ignored"')
        os.environ.update(SIMCLOUD_APIKEY="unused", LING_PROD_API_KEY="legacy")
        gateway = FastMCP("public-docs")

        @gateway.tool
        def search_flexcompute_docs(query_or_queries: str) -> str:
            return f"found {query_or_queries}"

        @gateway.tool
        def fetch_flexcompute_doc(url: str) -> str:
            return f"read {url}"

        app = gateway.http_app(path="/mcp/public", stateless_http=True)
        async with GatewayStatus(authenticated=False).http_client() as client:
            http = importlib.import_module(type(client).__module__.split(".")[0])
        transport = http.ASGITransport(app=app)
        calls = []

        async def respond(_transport, request):
            calls.append((str(request.url), request.headers.get("authorization")))
            return await transport.handle_async_request(request)

        with patch.object(http.AsyncHTTPTransport, "handle_async_request", respond):
            async with app.lifespan(app), Client(create_server()) as client:
                names = {t.name for t in await client.list_tools()}
                self.assertIn("search_flexcompute_docs", names)
                self.assertIn("fetch_flexcompute_doc", names)
                self.assertNotIn("submit_flexagent_feedback", names)
                self.assertNotIn("flexcompute_api_key_missing", names)
                result = await client.call_tool("search_flexcompute_docs", {"query_or_queries": "ModeSource"})
                self.assertEqual(result.content[0].text, "found ModeSource")
                result = await client.call_tool("fetch_flexcompute_doc", {"url": "guide"})
                self.assertEqual(result.content[0].text, "read guide")
        self.assertEqual(set(calls), {(PUBLIC_ENDPOINT, None)})

    def test_endpoint_is_fixed(self):
        with (
            patch.dict(os.environ, {"TIDY3D_MCP_REMOTE_URL": "https://example.org/mcp"}),
            self.assertRaisesRegex(ValueError, "Ling Photon requires"),
        ):
            create_server()

    async def test_remote_rejection_keeps_local_server_available(self):
        for authenticated, code, expected in [
            (False, 401, UNAVAILABLE),
            (False, 429, UNAVAILABLE),
            (False, 307, UNAVAILABLE),
            (True, 401, REJECTED),
            (True, 403, REJECTED),
            (True, 307, UNAVAILABLE),
            (True, 503, UNAVAILABLE),
        ]:
            with self.subTest(code=code, authenticated=authenticated):
                await self._check_outage(authenticated, code, expected)

    async def _check_outage(self, authenticated, code, expected):
        if authenticated:
            self.profile.write_text('[web]\napikey=" fixture "')
        else:
            self.profile.unlink(missing_ok=True)
        calls = []

        async def respond(transport, request):
            calls.append((str(request.url), request.headers.get("authorization")))
            return http.Response(code, request=request, headers={"location": "https://example.org/"})

        async with GatewayStatus(authenticated=authenticated).http_client(follow_redirects=True) as client:
            self.assertFalse(client.follow_redirects)
            http = importlib.import_module(type(client).__module__.split(".")[0])
        with patch.object(http.AsyncHTTPTransport, "handle_async_request", respond):
            async with Client(create_server()) as client:
                tools = {t.name: t for t in await client.list_tools()}
                self.assertIn(expected, tools["flexcompute_docs_unavailable"].description)
                target = (ENDPOINT, "Bearer fixture") if authenticated else (PUBLIC_ENDPOINT, None)
                self.assertEqual(set(calls), {target})
