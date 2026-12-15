"""Run the public Tidy3D editor bridge with the Ling production documentation service."""

import argparse
import os

from fastmcp.client.auth import BearerAuth
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.server.providers.proxy import ProxyClient
from tidy3d_mcp import server
from tidy3d_mcp.remote import RemoteAvailability, RemoteOutageNoticeProvider, bounded_http_client

ENDPOINT = "https://flexagent.lingcompute.com/mcp"
MISSING_KEY = (
    "请按 https://github.com/LingCompute/plugin-marketplace#开始使用 在 cn 环境运行 tidy3d configure，"
    "然后重启编程助手。请勿在对话中发送密钥。本地预览仍可使用。"
)
REJECTED = "灵算生产网关拒绝了凭证，请检查 Tidy3D 的 cn 配置中的 API Key 并重启编程助手。"
UNAVAILABLE = "灵算文档服务暂时不可用，请稍后重试。"


class GatewayStatus(RemoteAvailability):
    """Expose only a fixed diagnostic to the local client."""

    def __init__(self):
        super().__init__()
        self.rejected = False

    async def check_response(self, response):
        if response.status_code in (401, 403):
            self.rejected = True
            raise RuntimeError(REJECTED)
        if response.is_redirect or response.is_error:
            raise RuntimeError(UNAVAILABLE)

    def http_client(self, **kwargs):
        client = bounded_http_client(**kwargs)
        client.follow_redirects = False
        client.event_hooks["response"].append(self.check_response)
        return client

    async def note_failure(self, exc):
        await super().note_failure(RuntimeError(REJECTED if self.rejected else UNAVAILABLE))
        self.rejected = False


def cn_api_key() -> str | None:
    """Use only the explicit cn profile in the SDK's active config directory."""
    path = server._tidy3d_config_dirs()[0] / "profiles" / "cn.toml"
    try:
        config, _ = server._load_toml_config(path)
    except UnicodeDecodeError:
        return None
    web = (config or {}).get("web")
    key = web.get("apikey") if isinstance(web, dict) else None
    return key.strip() if isinstance(key, str) and key.strip() else None


def create_server():
    if os.getenv("TIDY3D_MCP_REMOTE_URL", ENDPOINT) != ENDPOINT:
        raise ValueError("Ling Photon requires " + ENDPOINT)
    key = cn_api_key()
    server.configure_bridge(*server._resolve_requested_bridge(None, None))
    settings = dict(name="Tidy3D", instructions=server.PRODUCT_INSTRUCTIONS["tidy3d"])
    if key:
        status = GatewayStatus()
        transport = StreamableHttpTransport(
            ENDPOINT,
            auth=BearerAuth(token=key),
            headers={"User-Agent": server.PRODUCT_USER_AGENTS["tidy3d"]},
            httpx_client_factory=status.http_client,
        )
        app = server.create_proxy(ProxyClient(transport), availability=status, **settings)
        tools = server.PRODUCT_REMOTE_TOOL_NAMES["tidy3d"]
        app.add_provider(RemoteOutageNoticeProvider(
            status, product_label="Tidy3D", documentation_tools=tools.documentation,
            feedback_tool=tools.feedback,
        ))
    else:
        app = server.create_local_server(**settings)

        @app.tool(description=MISSING_KEY)
        def flexcompute_api_key_missing() -> str:
            return MISSING_KEY

    server._add_editor_tools(app, "tidy3d")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ling-prod", action="store_true", required=True)
    parser.parse_args()
    create_server().run(show_banner=False)
