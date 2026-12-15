# LingCompute Plugin Marketplace

本仓库维护灵算光子助手 `ling-photon@lingcompute-prod` 的 Codex 市场清单、技能和安装器。MCP 客户端和 VS Code 扩展由 Ling 仓库构建。源码不包含 MCP wheel，直接将 GitHub 仓库添加到 Codex 无法启动生产插件。

## 灵算生产环境

### 使用安装包

有 Ling 仓库访问权限的用户可从 [FlexAgent 安装包构建记录](https://github.com/flexcompute/ling/actions/workflows/frontend_flexagent-plugin.yml) 打开与发布修订一致的成功运行，下载名为 `ling-photon-<完整提交 SHA>` 的 artifact。解压下载的 ZIP 和其中的 `ling-photon.tar.gz`，保留 `marketplace` 目录。VS Code 在 **Extensions: Install from VSIX…** 中选择对应系统和架构的 VSIX，再运行 **Tidy3D: Set Up Tidy3D Agent Plugin**，选择 Codex 和该市场目录。安装过旧版的用户应先在当前 Codex 配置中停用 `ling-photon@lingcompute`。

仅使用 Codex 时，从解压目录运行：

```sh
codex plugin marketplace add ./marketplace
codex plugin add ling-photon@lingcompute-prod
```

### 从源码安装

在 Ling 仓库根目录运行 `git submodule update --init -- ai/plugin-marketplace`，然后进入 `ai/plugin-marketplace`。安装器和构建脚本默认使用相邻的 `../flexagent/tidy3d-mcp`，可以跳过下方设置环境变量的步骤。

如果单独克隆本仓库，在本仓库根目录设置 `LING_MCP_PROJECT`，指向本机 Ling 仓库的 `ai/flexagent/tidy3d-mcp`。以下两种方式任选其一，需要安装 [uv](https://docs.astral.sh/uv/) 和 Codex CLI。

```bash
export LING_MCP_PROJECT=/path/to/ling/ai/flexagent/tidy3d-mcp
bash ./install.sh --client codex --plugin ling-photon
```

```powershell
$env:LING_MCP_PROJECT = 'C:\path\to\ling\ai\flexagent\tidy3d-mcp'
./install.ps1 -Client codex -Plugin ling-photon
```

### 构建分发包

在本仓库根目录执行以下命令。单独克隆时也需设置上面的 `LING_MCP_PROJECT`。选择一个新的输出目录，安装后保留该目录供 Codex 更新市场。

```sh
uv run --no-project build_lingprod_marketplace.py dist/lingprod
codex plugin marketplace add ./dist/lingprod
codex plugin add ling-photon@lingcompute-prod
```

分发时交付生成的整个目录。生产包包含当前源码构建的 MCP wheel，启动参数为 `--ling-prod`，网关地址固定为 `https://flexagent.lingcompute.com/mcp`。在启动宿主的环境中设置用户本人的 `LING_PROD_API_KEY`。生产宿主只启用生产插件。在 VS Code 中运行 **Tidy3D: Set Up Tidy3D Agent Plugin**，首次安装时选择生成的生产市场目录。

### 生产回答生成

MCP 提供工具，问题和检索片段由当前 Codex 宿主交给它配置的模型。生产宿主应在国内运行并使用国内推理端点。以下是北京百炼按量计费的配置示例。在生产宿主专用的 Codex 用户配置中，将 `WORKSPACE_ID` 换为实际北京业务空间 ID，并通过进程环境注入独立的 `LING_PROD_MODEL_API_KEY`。该 Key 供宿主生成回答使用，用户的 MCP Key 和网关的 embedding Key 分别管理。[百炼官方 Codex 配置](https://help.aliyun.com/zh/model-studio/codex)

```toml
model_provider = "ling_beijing"
model = "qwen3.7-max"

[model_providers.ling_beijing]
name = "Ling Beijing"
base_url = "https://WORKSPACE_ID.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
env_key = "LING_PROD_MODEL_API_KEY"
wire_api = "responses"
```

生产发布时核对宿主实际的模型请求目的地，并在该端点不可用时验证问答会停止或只重试北京端点。发布配置应限制模型流量的出站目的地。仅安装插件无法决定宿主的推理地域。

## Upstream Flexcompute plugins

The following instructions cover the upstream [Flexcompute marketplace](https://github.com/flexcompute/plugin-marketplace). For Ling Photon, use the installation steps above.

Instead of pasting docs, setup notes, [Tidy3D notebooks](https://github.com/flexcompute/tidy3d-notebooks), and simulation workflow context into every chat, install these plugins once. Your agent can retrieve semantically indexed Flexcompute guidance, including notebooks that capture real workflows, and use the right [Tidy3D](https://docs.flexcompute.com/projects/tidy3d/en/latest/), [PhotonForge](https://docs.flexcompute.com/projects/photonforge/en/latest/), or [Flex RF](https://docs.flexcompute.com/rf/latest) approach while it writes, debugs, or reviews code.

## Upstream Flexcompute installation

macOS or Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/flexcompute/plugin-marketplace/main/install.sh | bash
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/flexcompute/plugin-marketplace/main/install.ps1 | iex"
```

The installer checks `uvx` and the MCP command required by each plugin you choose. Tidy3D uses `tidy3d-mcp>=0.16.7`; PhotonForge and Flex RF use `tidy3d-mcp>=0.16.5`.

If `uvx` is missing in an interactive terminal, the installer asks before running Astral's official [`uv`](https://docs.astral.sh/uv/) installer. In a headless terminal, pass `--install-uv` to opt in up front. Choose one plugin with `--plugin tidy3d`, `--plugin photonforge`, or `--plugin flex-rf`; the default is all three. In PowerShell, use `-Plugin` instead.

The installer then asks which AI coding tool you use and configures Codex, Claude Code, or Copilot CLI. For Cursor it prints the `/add-plugin` command. VS Code users should follow the manual VS Code steps below.

In non-interactive terminals, pass `--client auto`, `--client codex`, `--client claude`, `--client copilot`, `--client cursor`, or `--client none`. In PowerShell, use `-Client` instead.

## What You Can Ask

| Goal | Example prompt |
| --- | --- |
| Build or debug Tidy3D simulations | `use FlexAgent to set up a Tidy3D silicon waveguide simulation` |
| Use current Flexcompute docs | `look up the Tidy3D API for ModeSource` |
| Author PhotonForge components | `create a parameterized MMI component` |
| Review layout connectivity | `check this PhotonForge layout for port issues` |

## Reference Links

- [`uv` documentation](https://docs.astral.sh/uv/)
- [Tidy3D documentation](https://docs.flexcompute.com/projects/tidy3d/en/latest/)
- [Tidy3D notebooks](https://github.com/flexcompute/tidy3d-notebooks)
- [PhotonForge documentation](https://docs.flexcompute.com/projects/photonforge/en/latest/)

## Included Plugins

This README is the current public catalog. Until a plugin needs longer examples, each plugin's installed skills and MCP tools are listed here.

### `tidy3d`

| Installed surface | Name | What it enables |
| --- | --- | --- |
| Skill | `flexagent` | Tidy3D simulation setup, API usage, troubleshooting, geometry import, result analysis, cost-aware workflow guidance, and script review. |
| MCP server | `tidy3d` via `uvx --from 'tidy3d-mcp>=0.16.7' tidy3d-mcp` | Flexcompute docs tools plus environment, validation, viewer, capture, and report tools when an authenticated compatible editor bridge advertises those capabilities. Without that bridge, the server remains remote-only. |

### `photonforge`

| Installed surface | Name | What it enables |
| --- | --- | --- |
| Skill | `photonforge-pcell-authoring` | PhotonForge PCell authoring, custom technologies, ports, hierarchy, schema-aware component definitions, and layout preview guidance. |
| Skill | `photonforge-layout-verification` | Schematic-to-layout assembly, routing, physical and virtual connection checks, netlist inspection, LVS-style review, and overlap sanity checks. |
| Skill | `photonforge-circuit-simulation` | Circuit-level and time-domain simulation: `CircuitModel`, `CircuitTimeStepper`, pole-residue fit / `TimeDomainModel`, `pf.abstract` blocks, and ring/WDM pitfalls. |
| Skill | `photonforge-project-versioning` | Version-controlled cloud projects and the browser-GUI API: create/load/version projects, import PDK libraries, and set up `photonforge-server`. |
| Skill | `photonforge-schema-serialization` | Save/load full-state PHF, GDS/OASIS layout interchange, Touchstone import, and `get_netlist` connectivity inspection. |
| Skill | `photonforge-gui-automation` | Drive and verify the cloud GUI (`photonforge.simulation.cloud`): PDA SDK edits verified with a real browser via Playwright. |
| Skill | `photonforge-live-viewer` | Local interactive layout viewer: lifecycle, port hygiene, multi-component showcase, fit-to-view, and the `window.lvApi` agent controls. |
| Skill | `photonforge-yield-analysis` | Variation-aware yield / DFM: validated parametric surrogates over process corners plus wafer/lot Monte Carlo for functional statistics and yield. |
| MCP server | `tidy3d` via `uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --product photonforge` | PhotonForge docs search, doc fetch, and feedback tools. Host-specific tool names can vary, but the tools end in `search_photonforge_docs`, `fetch_photonforge_doc`, and `submit_photonforge_feedback`. |

### `flex-rf`

| Installed surface | Name | What it enables |
| --- | --- | --- |
| Skill | `flexagent` | Flex RF and microwave EM simulation setup: TerminalComponentModeler S-parameter sweeps, ModeSolver and ModeSimulation analysis, lumped and wave port selection, RF meshing, antenna and result analysis, cost-aware run discipline, and migration from legacy `tidy3d.rf`. |
| MCP server | `tidy3d` via `uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp` | Flexcompute docs search and doc fetch tools for Flex RF and related API guidance. Host-specific tool names can vary, but the tools end in `search_flexcompute_docs` and `fetch_flexcompute_doc`. |

## Manual Install

Use this path if you want to run the steps yourself. Install [`uv`](https://docs.astral.sh/uv/), then verify the MCP commands needed by the plugins you plan to install:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uvx --from 'tidy3d-mcp>=0.16.7' tidy3d-mcp --help
uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --help
```

On Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uvx --from 'tidy3d-mcp>=0.16.7' tidy3d-mcp --help
uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --help
```

<details>
<summary>Claude Code</summary>

```bash
claude plugin marketplace add flexcompute/plugin-marketplace
claude plugin install tidy3d@flexcompute
claude plugin install photonforge@flexcompute
claude plugin install flex-rf@flexcompute
```

</details>

<details>
<summary>Codex（上游 Flexcompute 插件）</summary>

```bash
codex plugin marketplace add flexcompute/plugin-marketplace
codex plugin add tidy3d@flexcompute
codex plugin add photonforge@flexcompute
codex plugin add flex-rf@flexcompute
```

</details>

<details>
<summary>Cursor</summary>

Open Cursor Agent chat and run:

```text
/add-plugin https://github.com/flexcompute/plugin-marketplace
```

Then select or enable `tidy3d`, `photonforge`, and `flex-rf` when Cursor prompts.

</details>

<details>
<summary>VS Code with GitHub Copilot</summary>

The marketplace publishes Agent Plugins 1.0 packages for VS Code and Copilot
CLI. In VS Code user settings JSON, make sure agent plugin support is enabled
and add the Flexcompute marketplace:

```json
{
  "chat.plugins.enabled": true,
  "chat.plugins.marketplaces": [
    "flexcompute/plugin-marketplace"
  ]
}
```

If `chat.plugins.enabled` is locked, it is managed by your GitHub Copilot
organization policy. Ask your administrator to enable agent plugins.

Then open the Extensions view, search `@agentPlugins`, and install `tidy3d`,
`photonforge`, and `flex-rf`.

</details>

<details>
<summary>GitHub Copilot CLI</summary>

```bash
copilot plugin marketplace add flexcompute/plugin-marketplace
copilot plugin install tidy3d@flexcompute
copilot plugin install photonforge@flexcompute
copilot plugin install flex-rf@flexcompute
```

</details>

## Troubleshooting

If the plugins do not appear, restart or reload the AI coding tool first.

If Tidy3D MCP tools do not start, run `uvx --from 'tidy3d-mcp>=0.16.7' tidy3d-mcp --help`. For PhotonForge or Flex RF MCP tools, run `uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --help`.

If installation still fails, open an issue at https://github.com/flexcompute/plugin-marketplace/issues with your operating system, AI coding tool, install command, and terminal output.
