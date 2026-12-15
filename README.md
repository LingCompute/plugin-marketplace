# LingCompute Plugin Marketplace

## 灵算生产环境

安装 [uv](https://docs.astral.sh/uv/)、Git 和 Codex CLI 后，在终端运行以下命令。首次启动需要访问 GitHub 和 PyPI。无需克隆 Ling 私有仓库、手动构建 wheel 或安装 VS Code。

```sh
codex plugin marketplace add LingCompute/plugin-marketplace
codex plugin add ling-photon@lingcompute-prod
```

在启动宿主的环境中设置个人的 `LING_PROD_API_KEY`，重启宿主后即可检索灵算文档。使用 `codex plugin list` 检查安装状态。缺少密钥时仍可使用已连接的编辑器工具。市场通过 Git 安装后，可用 `codex plugin marketplace upgrade lingcompute-prod` 更新。

如已注册同名的本地市场，请先确认旧安装的位置。要切换到 GitHub 版，先移除本地插件和市场登记，再运行上面的安装命令。旧版 `ling-photon@lingcompute` 也应停用。请保留本地安装目录以便回退。

```sh
codex plugin remove ling-photon@lingcompute-prod
codex plugin marketplace remove lingcompute-prod
```

### 账号与服务

- `ling-photon` 使用 [Ling MCP 入口](mcp/src/ling_photon_mcp/__init__.py)，固定连接 `https://flexagent.lingcompute.com/mcp`。只读取 `LING_PROD_API_KEY` 作为文档服务凭证，拒绝重定向。安装器接受 `tidy3d` 作为别名。
- Tidy3D 的六个 Skills 与 Flexcompute 同步。云端仿真由 Tidy3D Python SDK 执行，可能产生费用。提交前确认 SDK 的服务地址、账号和预算。MCP 配置不会改变 SDK 的服务地址或登录状态。
- PhotonForge、Flex RF 和 Flow360 沿用 Flexcompute 的客户端、服务和凭证。下方通用安装器默认安装四个插件。如只需灵算光子助手，可使用上面的命令，或运行 `bash install.sh --client codex --plugin ling-photon`。安装器还会写入 Codex 自动设计预算确认规则。

### VS Code 和本地分发

GitHub 版可直接使用已连接的 Tidy3D 编辑器工具。使用 GitHub 版时跳过旧版 VS Code 扩展的本地市场安装向导，该向导只接受带 wheel 的目录。

有 Ling 源码访问权限的维护者可以使用 [FlexAgent 构建产物](https://github.com/flexcompute/ling/actions/workflows/frontend_flexagent-plugin.yml)，或在本仓库根目录运行以下命令。独立检出时先将 `LING_MCP_PROJECT` 设置为 Ling 的 `ai/flexagent/tidy3d-mcp` 绝对路径。作为 Ling 子模块检出时会自动查找相邻目录。

```sh
uv run --no-project build_lingprod_marketplace.py dist/lingprod
```

选择新的输出目录。在 VS Code 中运行 **Tidy3D: Set Up Tidy3D Agent Plugin**，选择 Codex 和生成的市场目录。安装后保留该目录。安装器也可用 `LING_CODEX_MARKETPLACE_SOURCE` 指定已准备好的本地市场。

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

## Products

[Tidy3D](https://docs.flexcompute.com/projects/tidy3d/en/latest/), [PhotonForge](https://docs.flexcompute.com/projects/photonforge/en/latest/), [Flex RF](https://docs.flexcompute.com/rf/latest), and [Flow360](https://docs.flexcompute.com/projects/flow360/en/latest/) for your AI coding assistant.

## Why This Exists

Instead of pasting docs, setup notes, [Tidy3D notebooks](https://github.com/flexcompute/tidy3d-notebooks), and simulation workflow context into every chat, install these plugins once. Your agent can retrieve semantically indexed Flexcompute guidance, including notebooks that capture real workflows, and use the right [Tidy3D](https://docs.flexcompute.com/projects/tidy3d/en/latest/), [PhotonForge](https://docs.flexcompute.com/projects/photonforge/en/latest/), [Flex RF](https://docs.flexcompute.com/rf/latest), or [Flow360](https://docs.flexcompute.com/projects/flow360/en/latest/) approach while it writes, debugs, or reviews code.

## Install

macOS or Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.ps1 | iex"
```

The installer checks `uvx` and the MCP command required by each plugin you choose. Ling Photon uses the pinned Ling MCP launcher with `tidy3d-mcp==0.16.13`; PhotonForge uses `tidy3d-mcp>=0.16.5`; Flex RF uses `tidy3d-mcp>=0.16.11`; Flow360 uses `flow360-mcp`.

If `uvx` is missing in an interactive terminal, the installer asks before running Astral's official [`uv`](https://docs.astral.sh/uv/) installer. In a headless terminal, pass `--install-uv` to opt in up front. Choose plugins with `--plugin`: one name (`ling-photon` or its alias `tidy3d`, `photonforge`, `flexcompute-rf`, or `flow360`; `flex-rf` remains an accepted alias) or a comma-separated list such as `--plugin tidy3d,photonforge`. The default is all four. In PowerShell, use `-Plugin` instead.

To pass options, run the installer like this:

```bash
curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash -s -- --plugin tidy3d,photonforge
```

```powershell
powershell -ExecutionPolicy ByPass -c "& ([scriptblock]::Create((irm https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.ps1))) -Plugin tidy3d,photonforge"
```

The installer then asks which AI coding tool you use and configures Codex, Claude Code, Copilot CLI, or OpenCode. For Cursor it prints the `/add-plugin` command. VS Code users should follow the manual VS Code steps below.

The Flex RF marketplace plugin ID is now `flexcompute-rf`. If you previously installed `flex-rf@flexcompute`, remove it as shown in [Update](#update). The installer's `--plugin flex-rf` option remains as an input alias.

In non-interactive terminals, pass `--client auto`, `--client codex`, `--client claude`, `--client copilot`, `--client cursor`, `--client opencode`, or `--client none`. In PowerShell, use `-Client` instead.

OpenCode support needs OpenCode 2.1 or newer (2.x). With `--client auto`, the installer skips any other OpenCode version and prints why. With `--client opencode`, it stops and says that OpenCode 2.1 or newer (2.x) is required.

## Update

Run the installer again, with the same command as for the first install. For plugins that are already installed, it refreshes the LingCompute marketplace and updates the plugins. Then restart your AI coding tool.

To update by hand:

```bash
# Claude Code
claude plugin marketplace update lingcompute-prod
claude plugin update ling-photon@lingcompute-prod
# Codex: this also updates the installed plugins
codex plugin marketplace upgrade lingcompute-prod
# GitHub Copilot CLI
copilot plugin update ling-photon@lingcompute-prod
# OpenCode: this also updates the installed plugins
opencode plugin update
```

In Claude Code and GitHub Copilot CLI, update `photonforge@lingcompute-prod`, `flexcompute-rf@lingcompute-prod` and `flow360@lingcompute-prod` the same way. In OpenCode, then run `opencode reload` if a session is open. OpenCode also updates the plugins by itself when it starts and every 24 hours. In Cursor, run `/add-plugin https://github.com/LingCompute/plugin-marketplace` in Agent chat again.

If you installed the Flex RF plugin before it was renamed, remove `flex-rf@flexcompute`. In Codex, its MCP server has the same name as the Tidy3D server, `tidy3d`, and hides it.

```bash
# Claude Code
claude plugin uninstall flex-rf@flexcompute
# Codex
codex plugin remove flex-rf@flexcompute
# GitHub Copilot CLI
copilot plugin uninstall flex-rf@flexcompute
```

Then install `flexcompute-rf@lingcompute-prod` if you use Flex RF.

## What You Can Ask

| Goal | Example prompt |
| --- | --- |
| Build or debug Tidy3D simulations | `use FlexAgent to set up a Tidy3D silicon waveguide simulation` |
| Use current Flexcompute docs | `look up the Tidy3D API for ModeSource` |
| Author PhotonForge components | `create a parameterized MMI component` |
| Review layout connectivity | `check this PhotonForge layout for port issues` |
| Set up a Flow360 CFD case | `set up a steady Flow360 case for my wing at 60 m/s and 4 degrees` |

## Reference Links

- [`uv` documentation](https://docs.astral.sh/uv/)
- [Tidy3D documentation](https://docs.flexcompute.com/projects/tidy3d/en/latest/)
- [Tidy3D notebooks](https://github.com/flexcompute/tidy3d-notebooks)
- [PhotonForge documentation](https://docs.flexcompute.com/projects/photonforge/en/latest/)
- [Flow360 documentation](https://docs.flexcompute.com/projects/flow360/en/latest/)

## Included Plugins

This README is the current public catalog. Until a plugin needs longer examples, each plugin's installed skills and MCP tools are listed here.

### `ling-photon` (Tidy3D)

| Installed surface | Name | What it enables |
| --- | --- | --- |
| Skill | `flexagent` | Tidy3D simulation setup, API usage, troubleshooting, geometry import, result analysis, cost-aware workflow guidance, and script review. |
| Skill | `device-template-library` | Starter Tidy3D simulations for common photonic devices: FDTD, MODE, and HEAT/CHARGE templates with a catalog and validation targets. |
| Skill | `active-devices` | Active photonic devices: heaters, PN, PIN and MOS-capacitor modulators, ring modulators, and photodetectors, from the heat or charge simulation to the optical figures of merit. |
| Skill | `inversedesign` | Tidy3D inverse design: topology and shape optimization, differentiable FDTD, and paper reproductions, adapted from maintained examples. |
| Skill | `autodesign` | Experimental autonomous design: a hands-off loop that proposes, checks offline and simulates photonic-device designs within a cloud-job budget you approve, with a FlexCredit cap per job. |
| MCP server |  `ling-photon` via `uvx` | Ling documentation tools plus environment, validation, viewer, capture, and report tools when an authenticated compatible editor bridge advertises those capabilities. Without that bridge, the server remains remote-only. |

**Autodesign budget confirmation.** Autodesign asks you one budget question in the chat before it runs any paid cloud job. Some hosts also ask you to allow the command that records the budget: Claude Code and Cursor with this plugin, and Codex after `install.sh` or `install.ps1` added its rule (`~/.codex/rules/flexcompute-autodesign.rules`). In GitHub Copilot CLI and OpenCode, and in Codex set up without the installer, the chat question is the only confirmation.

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
| MCP server | `photonforge` via `uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --product photonforge` | PhotonForge docs search, doc fetch, and feedback tools. Host-specific tool names can vary, but the tools end in `search_photonforge_docs`, `fetch_photonforge_doc`, and `submit_photonforge_feedback`. |

### `flexcompute-rf`

| Installed surface | Name | What it enables |
| --- | --- | --- |
| Skill | `flexagent` | Flex RF and microwave EM simulation setup: focused component guides, TerminalComponentModeler models and parameter sweeps, ModeSimulation analysis, ModeSolver port preflight, waveguide-family port setup, RF meshing, antenna and result analysis, cost-aware run discipline, and migration from legacy `tidy3d.rf`. |
| MCP server | `flexcompute-rf` via `uvx --from 'tidy3d-mcp>=0.16.11' tidy3d-mcp --product flex-rf` | Flexcompute docs search and doc fetch tools for Flex RF and related API guidance. Host-specific tool names can vary, but the tools end in `search_flexcompute_docs` and `fetch_flexcompute_doc`. |

### `flow360`

| Installed surface | Name | What it enables |
| --- | --- | --- |
| Skill | `flow360` | Flow360 API and concept questions checked against your installed client release, and building or changing a case from geometry or a mesh up to a staged submission, with consent before any cloud resource is created or changed. |
| MCP server | `flow360` via `uvx --from 'flow360-mcp>=0.1.0' flow360-mcp` | Flexcompute docs search, doc fetch, and feedback tools for Flow360. Host-specific tool names can vary, but the tools end in `search_flexcompute_docs`, `fetch_flexcompute_doc`, and `submit_flexagent_feedback`. |

The `flow360` MCP server signs in with your Flow360 API key. It reads `FLOW360_APIKEY`, `SIMCLOUD_APIKEY`, or the key that `flow360 login` (or `flow360 configure`) stores in `~/.flow360/config.toml`; without the Flow360 client, run `uvx flow360 login`. Without a key, it offers only a tool that tells the agent how you can set one. The skill also needs the `flow360` Python package in your project.

## Manual Install

Use this path if you want to run the steps yourself. Install [`uv`](https://docs.astral.sh/uv/), then verify the MCP commands needed by the plugins you plan to install:

```bash
# uv, needed by every plugin
curl -LsSf https://astral.sh/uv/install.sh | sh
# tidy3d
uvx --from 'git+https://github.com/LingCompute/plugin-marketplace.git@0f95496597a67ddb857e3bd4facb47b0a3b1ea66#subdirectory=mcp' ling-photon-mcp --ling-prod --help
# photonforge
uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --help
# flexcompute-rf
uvx --from 'tidy3d-mcp>=0.16.11' tidy3d-mcp --help
# flow360
uvx --from 'flow360-mcp>=0.1.0' flow360-mcp --help
```

On Windows PowerShell:

```powershell
# uv, needed by every plugin
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# tidy3d
uvx --from 'git+https://github.com/LingCompute/plugin-marketplace.git@0f95496597a67ddb857e3bd4facb47b0a3b1ea66#subdirectory=mcp' ling-photon-mcp --ling-prod --help
# photonforge
uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --help
# flexcompute-rf
uvx --from 'tidy3d-mcp>=0.16.11' tidy3d-mcp --help
# flow360
uvx --from 'flow360-mcp>=0.1.0' flow360-mcp --help
```

<details>
<summary>Claude Code</summary>

```bash
claude plugin marketplace add LingCompute/plugin-marketplace
claude plugin install ling-photon@lingcompute-prod
claude plugin install photonforge@lingcompute-prod
claude plugin install flexcompute-rf@lingcompute-prod
claude plugin install flow360@lingcompute-prod
```

</details>

<details>
<summary>Codex</summary>

```bash
codex plugin marketplace add LingCompute/plugin-marketplace
codex plugin add ling-photon@lingcompute-prod
codex plugin add photonforge@lingcompute-prod
codex plugin add flexcompute-rf@lingcompute-prod
codex plugin add flow360@lingcompute-prod
```

</details>

<details>
<summary>Cursor</summary>

Open Cursor Agent chat and run:

```text
/add-plugin https://github.com/LingCompute/plugin-marketplace
```

Then select or enable `ling-photon`, `photonforge`, `flexcompute-rf`, and `flow360` when Cursor prompts.

</details>

<details>
<summary>VS Code with GitHub Copilot</summary>

The public marketplace publishes Agent Plugins 1.0 packages for VS Code and
Copilot CLI. In VS Code user settings JSON, make sure agent plugin support is
enabled and add the LingCompute marketplace:

```json
{
  "chat.plugins.enabled": true,
  "chat.plugins.marketplaces": [
    "LingCompute/plugin-marketplace"
  ]
}
```

If `chat.plugins.enabled` is locked, it is managed by your GitHub Copilot
organization policy. Ask your administrator to enable agent plugins.

Then open the Extensions view, search `@agentPlugins`, and install `ling-photon`,
`photonforge`, `flexcompute-rf`, and `flow360`.

</details>

<details>
<summary>GitHub Copilot CLI</summary>

```bash
copilot plugin marketplace add LingCompute/plugin-marketplace
copilot plugin install ling-photon@lingcompute-prod
copilot plugin install photonforge@lingcompute-prod
copilot plugin install flexcompute-rf@lingcompute-prod
copilot plugin install flow360@lingcompute-prod
```

</details>

<details>
<summary>OpenCode</summary>

These commands need OpenCode 2.1 or newer (2.x). Older versions cannot install these plugins.

```bash
opencode plugin add 'github:LingCompute/plugin-marketplace#main::path:opencode/tidy3d'
opencode plugin add 'github:LingCompute/plugin-marketplace#main::path:opencode/photonforge'
opencode plugin add 'github:LingCompute/plugin-marketplace#main::path:opencode/flexcompute-rf'
opencode plugin add 'github:LingCompute/plugin-marketplace#main::path:opencode/flow360'
```

Then run `opencode reload`, or restart OpenCode. `opencode plugin list` shows the installed plugins.

A plugin added with `#main` follows `main`. OpenCode checks for updates when it starts and every 24 hours, installs newer versions, and reloads them. To update immediately, run `opencode plugin update`, followed by `opencode reload` if a session is open. See [Manage plugins](https://opencode.ai/docs/plugins/#manage) in the OpenCode docs.

</details>

## Troubleshooting

If the plugins do not appear, restart or reload the AI coding tool first.

If Tidy3D MCP tools do not start, run `uvx --from 'git+https://github.com/LingCompute/plugin-marketplace.git@0f95496597a67ddb857e3bd4facb47b0a3b1ea66#subdirectory=mcp' ling-photon-mcp --ling-prod --help`. For PhotonForge MCP tools, run `uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --help`. For Flex RF MCP tools, run `uvx --from 'tidy3d-mcp>=0.16.11' tidy3d-mcp --help`. For Flow360 MCP tools, run `uvx --from 'flow360-mcp>=0.1.0' flow360-mcp --help`, and check that a Flow360 API key is configured (`flow360 login`).

Do not include API keys in diagnostics. If installation still fails, open an issue at https://github.com/LingCompute/plugin-marketplace/issues with your operating system, AI coding tool, install command, and terminal output.
