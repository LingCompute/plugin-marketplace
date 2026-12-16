# 灵算插件市场

把仿真工具接入你常用的 AI 编程助手。你可以在对话中查阅文档、搭建模型、检查脚本和分析仿真结果。

| 插件 | 可以这样问 |
| --- | --- |
| 灵算光子助手 · Tidy3D（`ling-photon`） | 用 Tidy3D 搭建一个硅波导模型，解释光源和监视器的位置。 |
| PhotonForge（`photonforge`） | 检查这个光子芯片版图，找出未连接的端口。 |
| Flex RF（`flexcompute-rf`） | 检查这段微带线的端口设置和网格精度。 |
| Flow360（`flow360`） | 帮我设置一个来流速度为 60 m/s、攻角为 4° 的机翼稳态仿真。 |

<a name="灵算生产环境"></a>

## 安装灵算光子助手

先安装 [Git](https://git-scm.com/downloads) 和 [uv](https://docs.astral.sh/uv/getting-started/installation/)，再按你使用的工具选择一种安装方式。首次启动需要访问 GitHub 和 PyPI。

### Codex

```sh
codex plugin marketplace add LingCompute/plugin-marketplace
codex plugin add ling-photon@lingcompute-prod
```

运行 `codex plugin list`，确认 `ling-photon` 显示为 `installed, enabled`。

### Claude Code

```sh
claude plugin marketplace add https://github.com/LingCompute/plugin-marketplace.git
claude plugin install ling-photon@lingcompute-prod
```

在 Codex 或 Claude Code 中安装其他插件时，将第二条命令中的 `ling-photon` 换成上表对应的插件名。每个工具只需添加一次市场。

### Cursor、GitHub Copilot CLI 和 OpenCode

运行安装脚本，按提示选择工具。使用 Cursor 时，将脚本输出的 `/add-plugin` 命令粘贴到 Agent 对话框。OpenCode 需要 2.1 或更高的 2.x 版本。

**macOS / Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash -s -- --plugin ling-photon
```

**Windows PowerShell**

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.ps1))) -Plugin ling-photon
```

### VS Code 中的 GitHub Copilot

在设置中启用 `chat.plugins.enabled`，将 `LingCompute/plugin-marketplace` 添加到 `chat.plugins.marketplaces`。在扩展视图搜索 `@agentPlugins`，选择 `ling-photon` 并安装。

## 开始使用

**检索文档和本地预览无需 API Key。** 未配置灵算账号时，插件会匿名连接灵算文档服务，支持搜索和读取文档。

重启编程助手，打开项目并新建对话。可以先试试下面的提问。

> 查一下 Tidy3D 的 ModeSource 文档，给我一个激励硅波导基模的最小示例。

> 检查当前脚本的边界条件和网格设置，只在本地验证，先不要提交云仿真。

### 配置反馈和云仿真

提交产品反馈和运行云仿真需要灵算 API Key。反馈只在你同意保存内容后提交。已在 Tidy3D Python SDK 的 `cn` 配置中保存 API Key 的用户可以直接重启编程助手。

首次使用时，在已安装 Tidy3D 2.12 的终端运行以下命令，按提示输入灵算 API Key。请勿将密钥粘贴到对话中。

**macOS / Linux**

```sh
export TIDY3D_CONFIG_PROFILE=cn
export TIDY3D_WEB__API_ENDPOINT=https://tidy3d-api.lingcompute.com
tidy3d configure
```

**Windows PowerShell**

```powershell
$env:TIDY3D_CONFIG_PROFILE = "cn"
$env:TIDY3D_WEB__API_ENDPOINT = "https://tidy3d-api.lingcompute.com"
tidy3d configure
```

插件只读取 SDK 配置目录下 `profiles/cn.toml` 的 `[web].apikey`。默认目录为 `~/.config/tidy3d`。若自定义了 `TIDY3D_BASE_DIR` 或 `XDG_CONFIG_HOME`，请让编程助手使用相同的环境。配置后重启编程助手。若网关拒绝已有的 Key，请检查并更新配置。

### 使用灵算云仿真

运行仿真脚本的终端也需要设置上面的 `TIDY3D_CONFIG_PROFILE` 和 `TIDY3D_WEB__API_ENDPOINT`。详见 [Tidy3D 配置指南](https://docs.flexcompute.com/projects/tidy3d/en/stable/configuration/)。云仿真可能产生费用，提交前请确认账号和预算。

## 更新和排查问题

- **Codex**　运行 `codex plugin marketplace upgrade lingcompute-prod`，然后重启 Codex。
- **Claude Code**　依次运行 `claude plugin marketplace update lingcompute-prod` 和 `claude plugin update ling-photon@lingcompute-prod`。
- **通过脚本安装**　重新运行安装命令，然后重启编程助手。
- **灵算光子助手无法启动**　在上面的安装脚本命令末尾加上 `--client none`（PowerShell 用 `-Client none`），只检查运行环境和启动命令。若仍有问题，请[反馈问题](https://github.com/LingCompute/plugin-marketplace/issues)，附上操作系统、编程工具和已隐去密钥的错误信息。
