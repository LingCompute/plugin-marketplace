# Flexcompute Plugins

[Tidy3D](https://docs.flexcompute.com/projects/tidy3d/en/latest/), [PhotonForge](https://docs.flexcompute.com/projects/photonforge/en/latest/), [Flex RF](https://docs.flexcompute.com/rf/latest), and [Flow360](https://docs.flexcompute.com/projects/flow360/en/latest/) for your AI coding assistant.

## Why This Exists

Instead of pasting docs, setup notes, [Tidy3D notebooks](https://github.com/flexcompute/tidy3d-notebooks), and simulation workflow context into every chat, install these plugins once. Your agent can retrieve semantically indexed Flexcompute guidance, including notebooks that capture real workflows, and use the right [Tidy3D](https://docs.flexcompute.com/projects/tidy3d/en/latest/), [PhotonForge](https://docs.flexcompute.com/projects/photonforge/en/latest/), [Flex RF](https://docs.flexcompute.com/rf/latest), or [Flow360](https://docs.flexcompute.com/projects/flow360/en/latest/) approach while it writes, debugs, or reviews code.

## Install

macOS or Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/flexcompute/plugin-marketplace/main/install.sh | bash
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/flexcompute/plugin-marketplace/main/install.ps1 | iex"
```

The installer checks `uvx` and the MCP command required by each plugin you choose. Tidy3D uses `tidy3d-mcp>=0.16.13`; PhotonForge uses `tidy3d-mcp>=0.16.5`; Flex RF uses `tidy3d-mcp>=0.16.11`; Flow360 uses `flow360-mcp`.

If `uvx` is missing in an interactive terminal, the installer asks before running Astral's official [`uv`](https://docs.astral.sh/uv/) installer. In a headless terminal, pass `--install-uv` to opt in up front. Choose plugins with `--plugin`: one name (`tidy3d`, `photonforge`, `flexcompute-rf`, or `flow360`; `flex-rf` remains an accepted alias) or a comma-separated list such as `--plugin tidy3d,photonforge`. The default is all four. In PowerShell, use `-Plugin` instead.

To pass options, run the installer like this:

```bash
curl -LsSf https://raw.githubusercontent.com/flexcompute/plugin-marketplace/main/install.sh | bash -s -- --plugin tidy3d,photonforge
```

```powershell
powershell -ExecutionPolicy ByPass -c "& ([scriptblock]::Create((irm https://raw.githubusercontent.com/flexcompute/plugin-marketplace/main/install.ps1))) -Plugin tidy3d,photonforge"
```

The installer then asks which AI coding tool you use and configures Codex, Claude Code, Copilot CLI, or OpenCode. For Cursor it prints the `/add-plugin` command. VS Code users should follow the manual VS Code steps below.

The Flex RF marketplace plugin ID is now `flexcompute-rf`. If you previously installed `flex-rf@flexcompute`, remove it as shown in [Update](#update). The installer's `--plugin flex-rf` option remains as an input alias.

In non-interactive terminals, pass `--client auto`, `--client codex`, `--client claude`, `--client copilot`, `--client cursor`, `--client opencode`, or `--client none`. In PowerShell, use `-Client` instead.

OpenCode support needs OpenCode 2.1 or newer (2.x). With `--client auto`, the installer skips any other OpenCode version and prints why. With `--client opencode`, it stops and says that OpenCode 2.1 or newer (2.x) is required.

## Update

Run the installer again, with the same command as for the first install. For plugins that are already installed, it refreshes the Flexcompute marketplace and updates the plugins. Then restart your AI coding tool.

To update by hand:

```bash
# Claude Code
claude plugin marketplace update flexcompute
claude plugin update tidy3d@flexcompute
# Codex: this also updates the installed plugins
codex plugin marketplace upgrade flexcompute
# GitHub Copilot CLI
copilot plugin update tidy3d@flexcompute
# OpenCode: this also updates the installed plugins
opencode plugin update
```

In Claude Code and GitHub Copilot CLI, update `photonforge@flexcompute`, `flexcompute-rf@flexcompute` and `flow360@flexcompute` the same way. In OpenCode, then run `opencode reload` if a session is open. OpenCode also updates the plugins by itself when it starts and every 24 hours. In Cursor, run `/add-plugin https://github.com/flexcompute/plugin-marketplace` in Agent chat again.

If you installed the Flex RF plugin before it was renamed, remove `flex-rf@flexcompute`. In Codex, its MCP server has the same name as the Tidy3D server, `tidy3d`, and hides it.

```bash
# Claude Code
claude plugin uninstall flex-rf@flexcompute
# Codex
codex plugin remove flex-rf@flexcompute
# GitHub Copilot CLI
copilot plugin uninstall flex-rf@flexcompute
```

Then install `flexcompute-rf@flexcompute` if you use Flex RF.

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

### `tidy3d`

| Installed surface | Name | What it enables |
| --- | --- | --- |
| Skill | `flexagent` | Tidy3D simulation setup, API usage, troubleshooting, geometry import, result analysis, cost-aware workflow guidance, and script review. |
| Skill | `device-template-library` | Starter Tidy3D simulations for common photonic devices: FDTD, MODE, and HEAT/CHARGE templates with a catalog and validation targets. |
| Skill | `active-devices` | Active photonic devices: heaters, PN, PIN and MOS-capacitor modulators, ring modulators, and photodetectors, from the heat or charge simulation to the optical figures of merit. |
| Skill | `inversedesign` | Tidy3D inverse design: topology and shape optimization, differentiable FDTD, and paper reproductions, adapted from maintained examples. |
| Skill | `autodesign` | Experimental autonomous design: a hands-off loop that proposes, checks offline and simulates photonic-device designs within a cloud-job budget you approve, with a FlexCredit cap per job. |
| MCP server | `tidy3d` via `uvx --from 'tidy3d-mcp>=0.16.13' tidy3d-mcp` | Flexcompute docs tools plus environment, validation, viewer, capture, and report tools when an authenticated compatible editor bridge advertises those capabilities. Without that bridge, the server remains remote-only. |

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
uvx --from 'tidy3d-mcp>=0.16.13' tidy3d-mcp --help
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
uvx --from 'tidy3d-mcp>=0.16.13' tidy3d-mcp --help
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
claude plugin marketplace add flexcompute/plugin-marketplace
claude plugin install tidy3d@flexcompute
claude plugin install photonforge@flexcompute
claude plugin install flexcompute-rf@flexcompute
claude plugin install flow360@flexcompute
```

</details>

<details>
<summary>Codex</summary>

```bash
codex plugin marketplace add flexcompute/plugin-marketplace
codex plugin add tidy3d@flexcompute
codex plugin add photonforge@flexcompute
codex plugin add flexcompute-rf@flexcompute
codex plugin add flow360@flexcompute
```

</details>

<details>
<summary>Cursor</summary>

Open Cursor Agent chat and run:

```text
/add-plugin https://github.com/flexcompute/plugin-marketplace
```

Then select or enable `tidy3d`, `photonforge`, `flexcompute-rf`, and `flow360` when Cursor prompts.

</details>

<details>
<summary>VS Code with GitHub Copilot</summary>

The public marketplace publishes Agent Plugins 1.0 packages for VS Code and
Copilot CLI. In VS Code user settings JSON, make sure agent plugin support is
enabled and add the Flexcompute marketplace:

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
`photonforge`, `flexcompute-rf`, and `flow360`.

</details>

<details>
<summary>GitHub Copilot CLI</summary>

```bash
copilot plugin marketplace add flexcompute/plugin-marketplace
copilot plugin install tidy3d@flexcompute
copilot plugin install photonforge@flexcompute
copilot plugin install flexcompute-rf@flexcompute
copilot plugin install flow360@flexcompute
```

</details>

<details>
<summary>OpenCode</summary>

These commands need OpenCode 2.1 or newer (2.x). Older versions cannot install these plugins.

```bash
opencode plugin add 'github:flexcompute/plugin-marketplace#main::path:opencode/tidy3d'
opencode plugin add 'github:flexcompute/plugin-marketplace#main::path:opencode/photonforge'
opencode plugin add 'github:flexcompute/plugin-marketplace#main::path:opencode/flexcompute-rf'
opencode plugin add 'github:flexcompute/plugin-marketplace#main::path:opencode/flow360'
```

Then run `opencode reload`, or restart OpenCode. `opencode plugin list` shows the installed plugins.

A plugin added with `#main` follows `main`. OpenCode checks for updates when it starts and every 24 hours, installs newer versions, and reloads them. To update immediately, run `opencode plugin update`, followed by `opencode reload` if a session is open. See [Manage plugins](https://opencode.ai/docs/plugins/#manage) in the OpenCode docs.

</details>

## Troubleshooting

If the plugins do not appear, restart or reload the AI coding tool first.

If Tidy3D MCP tools do not start, run `uvx --from 'tidy3d-mcp>=0.16.13' tidy3d-mcp --help`. For PhotonForge MCP tools, run `uvx --from 'tidy3d-mcp>=0.16.5' tidy3d-mcp --help`. For Flex RF MCP tools, run `uvx --from 'tidy3d-mcp>=0.16.11' tidy3d-mcp --help`. For Flow360 MCP tools, run `uvx --from 'flow360-mcp>=0.1.0' flow360-mcp --help`, and check that a Flow360 API key is configured (`flow360 login`).

If installation still fails, open an issue at https://github.com/flexcompute/plugin-marketplace/issues with your operating system, AI coding tool, install command, and terminal output.
