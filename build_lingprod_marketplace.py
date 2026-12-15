"""Build the production Codex marketplace from Ling's existing plugin and MCP sources."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def build(output: Path) -> None:
    root = Path(__file__).resolve().parent
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Choose a new release directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    market_path = Path(".agents/plugins/marketplace.json")
    plugin_path = Path("codex/tidy3d")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        market = Path(temp) / "marketplace"
        plugin = market / plugin_path
        tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "codex"], cwd=root)
        if not tracked:
            raise RuntimeError("Build from a Git checkout of LingCompute/plugin-marketplace")
        for name in tracked.split(b"\0"):
            if not name:
                continue
            rel = Path(os.fsdecode(name))
            if rel.name == ".gitignore":
                continue
            (market / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / rel, market / rel)

        (market / market_path).parent.mkdir(parents=True)
        shutil.copyfile(root / market_path, market / market_path)

        mcp_project = Path(os.environ.get("LING_MCP_PROJECT") or root.parent / "flexagent/tidy3d-mcp")
        if not (mcp_project / "pyproject.toml").is_file():
            raise FileNotFoundError("Set LING_MCP_PROJECT to Ling's ai/flexagent/tidy3d-mcp directory")
        wheels = plugin / "wheels"
        subprocess.run(["uv", "build", "--wheel", "--out-dir", str(wheels), str(mcp_project)], check=True)
        (wheel,) = wheels.glob("tidy3d_mcp-*.whl")
        # VS Code validates the bundled wheel before registering a local marketplace.
        expected = "tidy3d_mcp-0.16.13+ling.1-py3-none-any.whl"
        if wheel.name != expected:
            raise ValueError(f"Expected {expected}, got {wheel.name}")
        manifest = plugin / ".mcp.json"
        config = json.loads(manifest.read_text(encoding="utf-8"))
        config["mcpServers"]["ling-photon"]["args"] = [
            "--from", f"./wheels/{wheel.name}", "tidy3d-mcp", "--ling-prod"
        ]
        manifest.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        market.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the prepared production marketplace")
    build(parser.parse_args().output)
