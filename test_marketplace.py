"""Check the public launcher and catalog contracts without a private checkout."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class MarketplaceTest(unittest.TestCase):
    def test_products_and_install_paths(self):
        for catalog, plugin_file in (
            (".agents/plugins/marketplace.json", ".codex-plugin/plugin.json"),
            (".claude-plugin/marketplace.json", ".claude-plugin/plugin.json"),
            (".cursor-plugin/marketplace.json", ".cursor-plugin/plugin.json"),
            ("marketplace.json", "plugin.json"),
        ):
            with self.subTest(catalog=catalog):
                market = read(catalog)
                self.assertEqual(market["name"], "lingcompute-prod")
                self.assertCountEqual(
                    [entry["name"] for entry in market["plugins"]],
                    ["ling-photon", "flow360", "flexcompute-rf", "photonforge"],
                )
                for entry in market["plugins"]:
                    source = entry["source"]
                    directory = source if isinstance(source, str) else source["path"]
                    self.assertEqual(read(Path(directory) / plugin_file)["name"], entry["name"])

    def test_all_clients_use_the_same_pinned_ling_launcher(self):
        runtime = read("codex/tidy3d/.mcp.json")["mcpServers"]["ling-photon"]
        source = runtime["args"][1]
        self.assertRegex(source, r"^git\+https://github\.com/LingCompute/plugin-marketplace\.git@[a-f0-9]{40}#subdirectory=mcp$")
        self.assertEqual(runtime["env_vars"], ["TIDY3D_BASE_DIR", "XDG_CONFIG_HOME"])
        self.assertEqual(runtime["env"], {"TIDY3D_MCP_REMOTE_URL": "https://flexagent.lingcompute.com/mcp"})
        command = ["uvx", "--from", source, "ling-photon-mcp", "--ling-prod"]
        for config in ("codex/tidy3d/.mcp.json", "claude-code/tidy3d/.mcp.json",
                       "copilot-cli/tidy3d/mcp.json", "cursor/tidy3d/mcp.json"):
            with self.subTest(config=config):
                servers = read(config)["mcpServers"]
                self.assertEqual(list(servers), ["ling-photon"])
                server = servers["ling-photon"]
                self.assertEqual([server["command"], *server["args"]], command)
                self.assertEqual(server["env"], runtime["env"])
        (mcp,) = read("opencode/tidy3d/manifest.json")["mcps"]
        self.assertEqual(mcp["name"], "ling-photon")
        self.assertEqual(mcp["command"], command)
        self.assertEqual(mcp["environment"], runtime["env"])
        for installer in ("install.sh", "install.ps1"):
            self.assertIn(source, (ROOT / installer).read_text(encoding="utf-8"))
