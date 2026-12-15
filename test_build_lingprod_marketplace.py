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
            (entry,) = manifest["plugins"]
            plugin = output / entry["source"]["path"]
            server = json.loads((plugin / ".mcp.json").read_text())["mcpServers"]["ling-photon"]
            (wheel,) = (plugin / "wheels").glob("tidy3d_mcp-*.whl")
            self.assertEqual(server["args"], ["--from", f"./wheels/{wheel.name}", "tidy3d-mcp", "--ling-prod"])
            self.assertEqual(server["env_vars"], ["LING_PROD_API_KEY"])
            self.assertEqual(server["env"], {"TIDY3D_MCP_REMOTE_URL": "https://flexagent.lingcompute.com/mcp"})
            with self.assertRaises(FileExistsError):
                build(output)
