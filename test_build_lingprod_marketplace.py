import json
import tempfile
import unittest
from pathlib import Path

from build_lingprod_marketplace import build


class ProductionMarketplaceTest(unittest.TestCase):
    def test_release_is_isolated_and_existing_market_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "market"
            build(output)
            manifest = json.loads((output / ".agents/plugins/marketplace.json").read_text())
            self.assertEqual(manifest["name"], "lingcompute-prod")
            entries = {entry["name"]: entry for entry in manifest["plugins"]}
            self.assertEqual(set(entries), {"ling-photon", "flexcompute-rf", "flow360", "photonforge"})
            for name, entry in entries.items():
                path = output / entry["source"]["path"]
                self.assertEqual(json.loads((path / ".codex-plugin/plugin.json").read_text())["name"], name)
            entry = entries["ling-photon"]
            plugin = output / entry["source"]["path"]
            server = json.loads((plugin / ".mcp.json").read_text())["mcpServers"]["ling-photon"]
            (wheel,) = (plugin / "wheels").glob("tidy3d_mcp-*.whl")
            self.assertEqual(server["args"], ["--from", f"./wheels/{wheel.name}", "tidy3d-mcp", "--ling-prod"])
            self.assertEqual(server["env_vars"], ["TIDY3D_BASE_DIR", "XDG_CONFIG_HOME"])
            self.assertEqual(server["env"], {"TIDY3D_MCP_REMOTE_URL": "https://flexagent.lingcompute.com/mcp"})
            with self.assertRaises(FileExistsError):
                build(output)
