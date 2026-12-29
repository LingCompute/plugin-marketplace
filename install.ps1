[CmdletBinding()]
param(
    # One name or several: all, ling-photon, tidy3d, photonforge, flexcompute-rf, flex-rf, or flow360. Pass several as
    # an array (-Plugin tidy3d,photonforge) or as one comma-separated string
    # (-Plugin "tidy3d,photonforge"). Resolve-PluginSelection checks the names.
    [string[]]$Plugin = @("all"),

    [ValidateSet("prompt", "auto", "codex", "claude", "copilot", "cursor", "opencode", "none")]
    [string]$Client = "prompt",

    [switch]$InstallUv
)

$ErrorActionPreference = "Stop"
$MarketplaceSource = if ($env:LING_MARKETPLACE_SOURCE) { $env:LING_MARKETPLACE_SOURCE } else { "LingCompute/plugin-marketplace" }
$MarketplaceName = "lingcompute-prod"
$BootstrapHome = if ($env:HOME) { $env:HOME } else { $HOME }
if (-not $env:UV_INSTALL_DIR) {
    $env:UV_INSTALL_DIR = Join-Path $BootstrapHome ".local\bin"
}

$env:NO_COLOR = "1"

function Write-Section {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message"
}

function Write-Ok {
    param([string]$Message)
    Write-Host "OK: $Message"
}

function Write-Warn {
    param([string]$Message)
    Write-Warning $Message
}

function Write-Intro {
    Write-Section "LingCompute plugin setup"
    Write-Host @"
This installs LingCompute marketplace plugins for your AI coding tool: Tidy3D, PhotonForge,
Flex RF, and Flow360 by default, or the plugins that you choose with -Plugin.
If uvx is missing, you will be asked before uv is installed.
"@

    Write-Host "Plugins: $($SelectedPlugins -join ' ')"
}

function Stop-Bootstrap {
    param([string]$Message)
    [Console]::Error.WriteLine("ERROR: $Message")
    exit 1
}

function Resolve-PluginSelection {
    param([string[]]$Requested)

    $expected = "expected all, ling-photon, tidy3d, photonforge, flexcompute-rf, flow360, or a comma-separated list such as tidy3d,photonforge"
    $raw = (@($Requested) -join ",")
    $names = @(foreach ($value in @($Requested)) { ([string]$value).Split(",") })
    $selected = New-Object System.Collections.Generic.List[string]
    foreach ($entry in $names) {
        $name = $entry.Trim().ToLowerInvariant()
        $add = switch ($name) {
            "" { Stop-Bootstrap "empty plugin name in plugin selection '$raw'; $expected" }
            "all" { @("ling-photon", "photonforge", "flexcompute-rf", "flow360") }
            "tidy3d" { @("ling-photon") }
            "ling-photon" { @("ling-photon") }
            "photonforge" { @("photonforge") }
            "flexcompute-rf" { @("flexcompute-rf") }
            "flex-rf" { @("flexcompute-rf") }
            "flow360" { @("flow360") }
            default { Stop-Bootstrap "unknown plugin selection '$name'; $expected" }
        }
        foreach ($item in $add) {
            if (-not $selected.Contains($item)) {
                $selected.Add($item)
            }
        }
    }
    return $selected.ToArray()
}

function Test-CommandExists {
    param([string]$Name)
    return $null -ne (Get-Command $Name -ErrorAction SilentlyContinue)
}

function Format-Command {
    param([string[]]$Command)

    $parts = foreach ($part in $Command) {
        if ($part -match "[\s`"']") {
            '"' + ($part -replace '"', '\"') + '"'
        }
        else {
            $part
        }
    }
    return ($parts -join " ")
}

function Invoke-CommandOrPrint {
    param([string[]]$Command)

    Write-Host "+ $(Format-Command $Command)"
    $exe = $Command[0]
    # @() keeps one argument an array: "@arguments" would pass a lone string one character at a time.
    $arguments = @(if ($Command.Count -gt 1) { $Command[1..($Command.Count - 1)] })
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) {
        Stop-Bootstrap "command failed: $(Format-Command $Command)"
    }
}

# Runs a command whose failure must not stop the setup, such as the update of a plugin that is already installed:
# when the update fails, the installed version stays and keeps working.
function Invoke-CommandOrWarn {
    param(
        [string[]]$Command,
        [string]$Warning
    )

    # PowerShell 7.4 and later can turn a nonzero exit into an error: a user can set
    # $PSNativeCommandUseErrorActionPreference to $true (the default is $false). With "Stop", that error would end the
    # installer before the warning. The setting is local to this function.
    $PSNativeCommandUseErrorActionPreference = $false
    Write-Host "+ $(Format-Command $Command)"
    $exe = $Command[0]
    # @() keeps one argument an array: "@arguments" would pass a lone string one character at a time.
    $arguments = @(if ($Command.Count -gt 1) { $Command[1..($Command.Count - 1)] })
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) {
        Write-Warn $Warning
    }
}

# LING_MARKETPLACE_SOURCE can name a local folder (CI does). Each AI coding tool keeps its own copy of a
# Git marketplace, and that copy stays old until the tool refreshes it.
function Test-MarketplaceIsLocalFolder {
    return Test-Path -LiteralPath $MarketplaceSource -PathType Container
}

function Get-ExternalOutput {
    param(
        [string[]]$Command,
        # Gives the command empty input, so a command that asks a question gets no answer and does not wait.
        [switch]$NoInput
    )

    $exe = $Command[0]
    # @() keeps one argument an array: "@arguments" would pass a lone string one character at a time.
    $arguments = @(if ($Command.Count -gt 1) { $Command[1..($Command.Count - 1)] })
    $stdoutPath = [System.IO.Path]::GetTempFileName()
    $stderrPath = [System.IO.Path]::GetTempFileName()
    try {
        # Windows PowerShell 5.1 turns each stderr line of a redirected program into an error record. With "Stop",
        # the first such line would end the installer. This function reports the exit code instead. The setting
        # is local to this function.
        $ErrorActionPreference = "Continue"
        if ($NoInput) {
            @() | & $exe @arguments > $stdoutPath 2> $stderrPath
        }
        else {
            & $exe @arguments > $stdoutPath 2> $stderrPath
        }
        $exitCode = if ($null -eq $LASTEXITCODE) { 0 } else { $LASTEXITCODE }
        $stdout = if ((Get-Item -LiteralPath $stdoutPath).Length -gt 0) { Get-Content -LiteralPath $stdoutPath -Raw } else { "" }
        $stderr = if ((Get-Item -LiteralPath $stderrPath).Length -gt 0) { Get-Content -LiteralPath $stderrPath -Raw } else { "" }
        return [pscustomobject]@{
            ExitCode = $exitCode
            Output = $stdout
            ErrorOutput = $stderr
        }
    }
    finally {
        Remove-Item -LiteralPath $stdoutPath, $stderrPath -Force -ErrorAction SilentlyContinue
    }
}

function Confirm-YesNo {
    param([string]$Message)

    if (-not [Environment]::UserInteractive) {
        return $null
    }

    while ($true) {
        $answer = Read-Host "$Message [Y/n]"
        switch -Regex ($answer) {
            "^\s*$" {
                return $true
            }
            "^\s*[Yy](es)?\s*$" {
                return $true
            }
            "^\s*[Nn]o?\s*$" {
                return $false
            }
            default {
                Write-Host "Please answer y or n."
            }
        }
    }
}

# Returns the client mode: -Client when it was given, else the menu's choice. The caller stores it in $Client; a
# $script:Client set here would not reach the rest of the run when the README's script-block form runs this file.
function Select-ClientMode {
    if ($Client -ne "prompt") {
        return $Client
    }

    if (-not [Environment]::UserInteractive) {
        Stop-Bootstrap "no interactive terminal available; pass -Client auto, -Client codex, -Client claude, -Client copilot, -Client cursor, -Client opencode, or -Client none"
    }

    Write-Section "Choose your AI coding tool"
    $choices = New-Object 'System.Collections.ObjectModel.Collection[System.Management.Automation.Host.ChoiceDescription]'
    [void]$choices.Add((New-Object System.Management.Automation.Host.ChoiceDescription "&Auto-detect installed tools", "Configure supported tools found on this machine."))
    [void]$choices.Add((New-Object System.Management.Automation.Host.ChoiceDescription "&Codex", "Configure Codex."))
    [void]$choices.Add((New-Object System.Management.Automation.Host.ChoiceDescription "Claude &Code", "Configure Claude Code."))
    [void]$choices.Add((New-Object System.Management.Automation.Host.ChoiceDescription "GitHub &Copilot CLI", "Configure GitHub Copilot CLI."))
    [void]$choices.Add((New-Object System.Management.Automation.Host.ChoiceDescription "C&ursor", "Show Cursor plugin installation command."))
    [void]$choices.Add((New-Object System.Management.Automation.Host.ChoiceDescription "&OpenCode", "Configure OpenCode 2.x."))
    [void]$choices.Add((New-Object System.Management.Automation.Host.ChoiceDescription "&Skip client setup", "Only check uvx and the selected MCP commands."))

    $selection = $Host.UI.PromptForChoice("AI coding tool", "Install Flexcompute plugins for:", $choices, 0)
    if ($selection -lt 0) {
        Stop-Bootstrap "no selection made; pass -Client auto, -Client codex, -Client claude, -Client copilot, -Client cursor, -Client opencode, or -Client none"
    }
    Write-Ok "selected $($choices[$selection].Label.Replace('&', ''))"
    return @("auto", "codex", "claude", "copilot", "cursor", "opencode", "none")[$selection]
}

function Install-Uv {
    Write-Section "Installing uv"
    Write-Host @"
uv provides uvx, which runs Flexcompute MCP commands in isolated Python environments.
This step uses Astral's official standalone installer from:

  https://astral.sh/uv/install.ps1
"@

    # Intentionally follow Astral's official installer rather than pinning a copy here.
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression

    $localBin = Join-Path $BootstrapHome ".local\bin"
    $cargoBin = Join-Path $BootstrapHome ".cargo\bin"
    $env:Path = "$env:UV_INSTALL_DIR;$localBin;$cargoBin;$env:Path"
}

function Write-UvExplanation {
    Write-Host @"
uvx is not on PATH yet.

Flexcompute uses uvx to start the MCP command required by each selected plugin
without adding Python packages to your simulation project. These commands give
your AI coding tool Flexcompute documentation search and fetch tools.
"@
}

function Ensure-Uvx {
    Write-Section "Checking uvx"
    $uvx = Get-Command uvx -ErrorAction SilentlyContinue
    if ($null -ne $uvx) {
        Write-Ok "uvx found at $($uvx.Source)"
        return
    }

    Write-UvExplanation

    if ($InstallUv) {
        Install-Uv
        $uvx = Get-Command uvx -ErrorAction SilentlyContinue
        if ($null -eq $uvx) {
            Stop-Bootstrap "uv installer completed, but uvx is still not on PATH"
        }
        Write-Ok "uvx found at $($uvx.Source)"
        return
    }

    $installNow = Confirm-YesNo "Install uv now with Astral's official installer?"
    if ($installNow -eq $true) {
        Install-Uv
        $uvx = Get-Command uvx -ErrorAction SilentlyContinue
        if ($null -eq $uvx) {
            Stop-Bootstrap "uv installer completed, but uvx is still not on PATH"
        }
        Write-Ok "uvx found at $($uvx.Source)"
        return
    }

    if ($installNow -eq $false) {
        Write-Host @"
No problem. Install uv later, then rerun this bootstrap:

  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
"@
        exit 2
    }

    Write-Host @"
This terminal is non-interactive, so the installer cannot ask before installing uv.

Run one of these commands instead:

  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  powershell -ExecutionPolicy ByPass -c "& ([scriptblock]::Create((irm https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.ps1))) -InstallUv"
"@
    exit 2
}

function Assert-McpCommand {
    param(
        [string]$Name,
        [string[]]$Command
    )

    Write-Section "Checking $Name"
    $result = Get-ExternalOutput $Command
    if ($result.ExitCode -eq 0) {
        Write-Ok "$Name starts through uvx"
        return
    }

    foreach ($stream in @($result.Output, $result.ErrorOutput)) {
        if ($stream) {
            Write-Host $stream
        }
    }
    Stop-Bootstrap "$Name did not start through uvx"
}

function Check-Mcps {
    if ($SelectedPlugins -contains "ling-photon") {
        $tidy3dMcpCommand = @("uvx", "--from", "git+https://github.com/LingCompute/plugin-marketplace.git@5312ea81e3be2e4ea85db039867688212441819c#subdirectory=mcp", "ling-photon-mcp", "--ling-prod", "--help")
        Assert-McpCommand "ling-photon-mcp" $tidy3dMcpCommand
    }
    if (($SelectedPlugins -contains "photonforge") -or ($SelectedPlugins -contains "flexcompute-rf")) {
        # Keep these floors in step with plugins/photonforge/mcp/tidy3d-mcp.yaml and
        # plugins/flexcompute-rf/mcp/tidy3d-mcp.yaml. One check with the highest selected floor covers both.
        $productDocsFloor = if ($SelectedPlugins -contains "flexcompute-rf") { "0.16.11" } else { "0.16.5" }
        $productDocsMcpCommand = @("uvx", "--from", "tidy3d-mcp>=$productDocsFloor", "tidy3d-mcp", "--help")
        Assert-McpCommand "tidy3d-mcp >=$productDocsFloor" $productDocsMcpCommand
    }
    if ($SelectedPlugins -contains "flow360") {
        # Keep these arguments in step with plugins/flow360/mcp/flow360.yaml.
        $flow360McpCommand = @("uvx", "--from", "flow360-mcp>=0.1.0", "flow360-mcp", "--help")
        Assert-McpCommand "flow360-mcp" $flow360McpCommand
        Test-Flow360ApiKey
    }
}

# Without a key, flow360-mcp serves only a tool that tells the agent how to set one.
function Test-Flow360ApiKey {
    $configPath = Join-Path $BootstrapHome ".flow360\config.toml"
    if ($env:FLOW360_APIKEY -or $env:SIMCLOUD_APIKEY -or ((Test-Path $configPath) -and (Select-String -Path $configPath -Pattern '^\s*apikey\s*=' -Quiet))) {
        Write-Ok "Flow360 API key found"
        return
    }
    Write-Warn "no Flow360 API key found; the Flow360 MCP tools work after you run 'flow360 login' (or 'uvx flow360 login' without the Flow360 client)"
}

function Test-ClientMarketplaceInstalled {
    param([string]$ClientCommand)

    $result = Get-ExternalOutput @($ClientCommand, "plugin", "marketplace", "list")
    return $result.ExitCode -eq 0 -and $result.Output -match "(?m)(^|\s)$MarketplaceName($|\s)"
}

function Get-ClientPluginState {
    param(
        [string]$ClientCommand,
        [string]$Name,
        [string]$Market = $MarketplaceName
    )

    $selector = [regex]::Escape("$Name@$Market")

    switch ($ClientCommand) {
        "codex" {
            $result = Get-ExternalOutput @("codex", "plugin", "list")
            if ($result.ExitCode -ne 0) {
                return "missing"
            }
            $enabledPattern = '(?m)^' + $selector + '\s+(?:installed,\s*enabled\b|\(installed,\s*enabled\))'
            $installedPattern = '(?m)^' + $selector + '\s+(?:installed(?:[,\s]|$)|\(installed(?:[,)\s]|$))'
            if ($result.Output -match $enabledPattern) {
                return "enabled"
            }
            if ($result.Output -match $installedPattern) {
                return "installed"
            }
            return "missing"
        }
        "claude" {
            $result = Get-ExternalOutput @("claude", "plugin", "list", "--json")
            if ($result.ExitCode -ne 0) {
                return "missing"
            }

            try {
                $plugins = $result.Output | ConvertFrom-Json
            }
            catch {
                return "missing"
            }

            $plugin = $plugins | Where-Object { $_.id -eq "$Name@$MarketplaceName" } | Select-Object -First 1
            if ($null -eq $plugin) {
                return "missing"
            }
            if ($plugin.enabled -eq $true) {
                return "enabled"
            }
            return "installed"
        }
        "copilot" {
            $result = Get-ExternalOutput @("copilot", "plugin", "list")
            $copilotPattern = '(?m)(^|\s)' + $selector + '(\s|\(|$)'
            if ($result.ExitCode -eq 0 -and $result.Output -match $copilotPattern) {
                return "installed"
            }
            return "missing"
        }
        default {
            Stop-Bootstrap "unknown client '$ClientCommand'"
        }
    }
}

function Install-Codex {
    if (-not (Test-CommandExists "codex")) {
        if ($Client -eq "codex") {
            Stop-Bootstrap "Codex CLI not found; install Codex or choose -Client auto"
        }
        return
    }

    Write-Section "Configuring Codex"
    if ($env:LING_CODEX_MARKETPLACE_SOURCE) { $MarketplaceSource = $env:LING_CODEX_MARKETPLACE_SOURCE }
    if (($SelectedPlugins -contains "ling-photon") -and (Get-ClientPluginState "codex" "ling-photon" "lingcompute") -eq "enabled") {
        Stop-Bootstrap "Disable ling-photon@lingcompute before installing ling-photon@lingcompute-prod."
    }
    if (Test-ClientMarketplaceInstalled "codex") {
        Write-Ok "Codex marketplace '$MarketplaceName' is already configured"
        # The upgrade refreshes Codex's copy of the marketplace and updates the plugins installed from it.
        # Codex refuses it for a local folder: "not configured as a Git marketplace".
        if (-not (Test-MarketplaceIsLocalFolder)) {
            Invoke-CommandOrWarn @("codex", "plugin", "marketplace", "upgrade", $MarketplaceName) "could not refresh the Codex marketplace '$MarketplaceName'; installed plugins keep their current versions. Run 'codex plugin marketplace upgrade $MarketplaceName' later."
        }
    }
    else {
        Invoke-CommandOrPrint @("codex", "plugin", "marketplace", "add", $MarketplaceSource)
    }

    foreach ($item in $SelectedPlugins) {
        $state = Get-ClientPluginState "codex" $item
        if ($state -eq "enabled") {
            Write-Ok "Codex plugin $item@$MarketplaceName is already installed and enabled"
            continue
        }
        if ($state -eq "installed") {
            Stop-Bootstrap "Codex plugin $item@$MarketplaceName is installed but not enabled. Codex does not expose an enable command; remove and re-add this plugin manually, then rerun this installer."
        }
        elseif ($state -ne "missing") {
            Stop-Bootstrap "could not determine Codex plugin state for $item@$MarketplaceName"
        }

        Invoke-CommandOrPrint @("codex", "plugin", "add", "$item@$MarketplaceName")
    }

    if ($SelectedPlugins -contains "ling-photon") {
        Write-CodexAutodesignRules
    }
}

# Recording an autodesign budget approves paid Tidy3D cloud jobs. The skill asks the user in the
# chat; this Codex rule makes Codex ask too, before the command runs. A plugin cannot ship Codex
# rules, so the installer writes them. They are the rules of the Tidy3D devbox image.
function Write-CodexAutodesignRules {
    $codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
    $rulesDir = Join-Path $codexHome "rules"
    $rulesFile = Join-Path $rulesDir "flexcompute-autodesign.rules"
    Write-Host "+ write $rulesFile"
    New-Item -ItemType Directory -Force -Path $rulesDir | Out-Null
    $rules = @'
# Written by the Flexcompute plugin installer and rewritten on every run.
# Recording an autodesign cloud budget is the user's one consent to paid
# Tidy3D jobs, so Codex asks before it runs.
prefix_rule(
    pattern = ["uv", "run", "--isolated", "--no-env-file", "--project", ".", "python", "-B", ["scripts/orchestrate.py", "orchestrate.py"], "approve-budget"],
    decision = "prompt",
    justification = "Recording an autodesign budget approves paid Tidy3D cloud jobs; the user confirms it.",
    match = [
        "uv run --isolated --no-env-file --project . python -B scripts/orchestrate.py approve-budget --run-id r1 --experiments 2 --exploration-per-experiment 1 --confirm-total-cloud-jobs 4",
        "uv run --isolated --no-env-file --project . python -B orchestrate.py approve-budget --run-id r1 --experiments 2 --exploration-per-experiment 1 --confirm-total-cloud-jobs 4",
    ],
    not_match = [
        "uv run --isolated --no-env-file --project . python -B scripts/orchestrate.py log 1 --run-id r1",
        "uv run --isolated --no-env-file --project . python -B orchestrate.py log 1 --run-id r1",
    ],
)
prefix_rule(
    pattern = ["uv", "run", "--project", ".", "python", "orchestrate.py", "approve-budget"],
    decision = "prompt",
    justification = "Recording an autodesign budget approves paid Tidy3D cloud jobs; the user confirms it.",
    match = ["uv run --project . python orchestrate.py approve-budget --run-id r1"],
)
prefix_rule(
    pattern = [["python", "python3"], ["scripts/orchestrate.py", "orchestrate.py"], "approve-budget"],
    decision = "prompt",
    justification = "Recording an autodesign budget approves paid Tidy3D cloud jobs; the user confirms it.",
    match = ["python3 orchestrate.py approve-budget --run-id r1", "python3 scripts/orchestrate.py approve-budget --run-id r1"],
)
prefix_rule(
    pattern = [["python", "python3"], "-B", ["scripts/orchestrate.py", "orchestrate.py"], "approve-budget"],
    decision = "prompt",
    justification = "Recording an autodesign budget approves paid Tidy3D cloud jobs; the user confirms it.",
    match = ["python -B orchestrate.py approve-budget --run-id r1", "python -B scripts/orchestrate.py approve-budget --run-id r1"],
)
'@
    $text = ($rules -replace "`r`n", "`n") + "`n"
    [System.IO.File]::WriteAllText($rulesFile, $text, (New-Object System.Text.UTF8Encoding $false))
    Write-Ok "Codex asks before an autodesign budget is recorded ($rulesFile)"
}

# An installed plugin keeps its version until it is updated. The update installs the marketplace's newest version,
# or says that the plugin already has it. Claude Code loads it at its next start.
function Update-ClaudePlugin {
    param([string]$Name)

    $selector = "$Name@$MarketplaceName"
    Invoke-CommandOrWarn @("claude", "plugin", "update", $selector) "could not update Claude plugin $selector; it keeps its current version. Run 'claude plugin update $selector' later."
}

function Install-Claude {
    if (-not (Test-CommandExists "claude")) {
        if ($Client -eq "claude") {
            Stop-Bootstrap "Claude Code CLI not found; install Claude Code or choose -Client auto"
        }
        return
    }

    Write-Section "Configuring Claude Code"
    if (Test-ClientMarketplaceInstalled "claude") {
        Write-Ok "Claude marketplace '$MarketplaceName' is already configured"
        # Claude Code does not refresh this marketplace by itself. Without the refresh, the plugin updates below
        # find no newer version.
        Invoke-CommandOrWarn @("claude", "plugin", "marketplace", "update", $MarketplaceName) "could not refresh the Claude marketplace '$MarketplaceName'; installed plugins keep their current versions. Run 'claude plugin marketplace update $MarketplaceName' later."
    }
    else {
        Invoke-CommandOrPrint @("claude", "plugin", "marketplace", "add", $MarketplaceSource)
    }

    foreach ($item in $SelectedPlugins) {
        switch (Get-ClientPluginState "claude" $item) {
            "enabled" {
                Write-Ok "Claude plugin $item@$MarketplaceName is already installed and enabled"
                Update-ClaudePlugin $item
            }
            "installed" {
                Write-Warn "Claude plugin $item@$MarketplaceName is installed but disabled; enabling"
                Invoke-CommandOrPrint @("claude", "plugin", "enable", "$item@$MarketplaceName")
                Update-ClaudePlugin $item
            }
            "missing" {
                Invoke-CommandOrPrint @("claude", "plugin", "install", "$item@$MarketplaceName")
            }
            default {
                Stop-Bootstrap "could not determine Claude plugin state for $item@$MarketplaceName"
            }
        }
    }
}

# GitHub Copilot CLI prints its version on the first line: "GitHub Copilot CLI 1.0.116." (1.0 and newer) or
# "0.0.394" (older). Other programs are named copilot too. VS Code and its Copilot Chat extension can put a
# launcher on PATH that only offers to install GitHub Copilot CLI and prints no version; it can wait for a y/N
# answer, so it gets no input here. AWS Copilot CLI prints "copilot version: v1.34.0".
function Test-CopilotCli {
    $result = Get-ExternalOutput @("copilot", "--version") -NoInput
    return $result.ExitCode -eq 0 -and $result.Output -match '^(GitHub Copilot CLI )?[0-9]+\.[0-9]+\.[0-9]+'
}

function Install-Copilot {
    $copilotCommand = Get-Command copilot -ErrorAction SilentlyContinue
    if ($null -eq $copilotCommand) {
        if ($Client -eq "copilot") {
            Stop-Bootstrap "GitHub Copilot CLI not found; install GitHub Copilot CLI or choose -Client auto"
        }
        return
    }
    if (-not (Test-CopilotCli)) {
        $notCli = "$($copilotCommand.Source) is not GitHub Copilot CLI: 'copilot --version' printed no GitHub Copilot CLI version"
        if ($Client -eq "copilot") {
            Stop-Bootstrap "$notCli. Install GitHub Copilot CLI or choose -Client auto"
        }
        Write-Ok "GitHub Copilot CLI skipped: $notCli"
        return
    }

    Write-Section "Configuring GitHub Copilot CLI"

    if (Test-ClientMarketplaceInstalled "copilot") {
        Write-Ok "Copilot marketplace '$MarketplaceName' is already configured"
        # Refreshes Copilot's catalog of the marketplace, the list of plugins it offers. The plugin updates below read
        # each plugin's source themselves.
        Invoke-CommandOrWarn @("copilot", "plugin", "marketplace", "update", $MarketplaceName) "could not refresh the Copilot marketplace '$MarketplaceName'. Run 'copilot plugin marketplace update $MarketplaceName' later."
    }
    else {
        Invoke-CommandOrPrint @("copilot", "plugin", "marketplace", "add", $MarketplaceSource)
    }

    foreach ($item in $SelectedPlugins) {
        switch (Get-ClientPluginState "copilot" $item) {
            { $_ -in @("enabled", "installed") } {
                Write-Ok "Copilot plugin $item@$MarketplaceName is already installed"
                Invoke-CommandOrWarn @("copilot", "plugin", "update", "$item@$MarketplaceName") "could not update Copilot plugin $item@$MarketplaceName; it keeps its current version. Run 'copilot plugin update $item@$MarketplaceName' later."
            }
            "missing" {
                Invoke-CommandOrPrint @("copilot", "plugin", "install", "$item@$MarketplaceName")
            }
            default {
                Stop-Bootstrap "could not determine Copilot plugin state for $item@$MarketplaceName"
            }
        }
    }
}

function Get-CursorAddPluginSource {
    if ($MarketplaceSource -match '^[A-Za-z][A-Za-z0-9+.-]*://') {
        return $MarketplaceSource
    }
    if ($MarketplaceSource -match '^[^/\\]+@[^/\\]+:') {
        return $MarketplaceSource
    }
    if ($MarketplaceSource -match '^(/|\.{1,2}/|[A-Za-z]:[\\/])') {
        return $MarketplaceSource
    }
    if ($MarketplaceSource -match '^[^/:@\\]+/[^/:@\\]+$') {
        return "https://github.com/$MarketplaceSource"
    }
    return $MarketplaceSource
}

# The installer only prints Cursor's /add-plugin command, so in auto mode it looks for signs of Cursor and runs
# nothing. ~/.cursor holds the settings of the Cursor editor and of the Cursor CLI (cursor-agent); ~/.cursor-server
# is the server that a Cursor window uses on a WSL or remote machine.
function Test-CursorFound {
    if ((Test-CommandExists "cursor") -or (Test-CommandExists "cursor-agent")) {
        return $true
    }
    foreach ($folder in @(".cursor", ".cursor-server")) {
        if (Test-Path -LiteralPath (Join-Path $BootstrapHome $folder) -PathType Container) {
            return $true
        }
    }
    return $false
}

function Install-Cursor {
    Write-Section "Configuring Cursor"
    $source = Get-CursorAddPluginSource
    Write-Host @"
Cursor installs plugins from inside Cursor Agent chat. Open Cursor and run:

  /add-plugin $source

Then select or enable these plugins when Cursor prompts: $($SelectedPlugins -join ' ').
"@
}

# OpenCode 2.x prints "opencode v2.4.5" on the first line of `opencode --version`.
# Older 1.x installs print bare semver (e.g. "1.3.9") and do not support V2 native plugins.
# OpenCode 2.0.x used Skill.Info.fields.location instead of Skill.Info.fields.path, and 3.x is
# unproven, so require OpenCode 2.1 or newer within 2.x.
function Get-OpenCodeV2Error {
    param([string]$OpenCodePath)

    $result = Get-ExternalOutput @("opencode", "--version") -NoInput
    if ($result.ExitCode -ne 0) {
        return "$OpenCodePath is not OpenCode 2.x: 'opencode --version' failed"
    }
    $firstLine = (($result.Output -split "`r?`n")[0]).Trim()
    if ($firstLine -match '^opencode\s+v?([0-9]+)\.([0-9]+)\.[0-9]+([-.+][0-9A-Za-z.-]+)?$') {
        $major = [int]$Matches[1]
        $minor = [int]$Matches[2]
        if ($major -ne 2 -or $minor -lt 1) {
            return "$OpenCodePath is OpenCode $firstLine; OpenCode 2.1 or newer (2.x) is required"
        }
        return $null
    }
    if ($firstLine -match '^v?[01]\.[0-9]+\.[0-9]+([-.+][0-9A-Za-z.-]+)?$') {
        return "$OpenCodePath is OpenCode $firstLine; OpenCode 2.1 or newer (2.x) is required"
    }
    return "$OpenCodePath is not OpenCode 2.x: 'opencode --version' printed no OpenCode version"
}

function ConvertTo-OpenCodeFilePath {
    param([string]$PathValue)

    return $PathValue.Replace('%', '%25').Replace('#', '%23').Replace('?', '%3F')
}

function Get-OpenCodePluginSpec {
    param([string]$PluginName)

    if ($PluginName -eq "ling-photon") { $PluginName = "tidy3d" }
    $source = $MarketplaceSource
    if ($source -match '^(github:|git\+|git://|[^/\\]+@[^/\\]+:)') {
        $base = $source
    }
    elseif ($source -match '^(https?|ssh|file)://') {
        $base = "git+$source"
    }
    elseif ($source -match '^[A-Za-z]:[\\/]') {
        $normalized = ConvertTo-OpenCodeFilePath (($source -replace '\\', '/').TrimEnd('/'))
        $base = "git+file:///$normalized"
    }
    elseif ($source -match '^(/|\.{1,2}/)') {
        $resolved = if (Test-Path -LiteralPath $source -PathType Container) { (Resolve-Path -LiteralPath $source).Path } else { $source }
        $normalized = ConvertTo-OpenCodeFilePath (($resolved -replace '\\', '/').TrimEnd('/'))
        $base = if ($normalized.StartsWith('/')) { "git+file://$normalized" } else { "git+file:///$normalized" }
    }
    elseif ($source -match '^[^/:@\\]+/[^/:@\\]+$') {
        $base = "github:$source"
    }
    elseif (Test-Path -LiteralPath $source -PathType Container) {
        $normalized = ConvertTo-OpenCodeFilePath (((Resolve-Path -LiteralPath $source).Path -replace '\\', '/').TrimEnd('/'))
        $base = if ($normalized.StartsWith('/')) { "git+file://$normalized" } else { "git+file:///$normalized" }
    }
    else {
        $base = $source
    }

    if ($base -match '#') {
        return "${base}::path:opencode/$PluginName"
    }
    return "${base}#main::path:opencode/$PluginName"
}

function Install-OpenCode {
    $opencodeCommand = Get-Command opencode -ErrorAction SilentlyContinue
    if ($null -eq $opencodeCommand) {
        if ($Client -eq "opencode") {
            Stop-Bootstrap "OpenCode CLI not found; install OpenCode 2.1 or newer (2.x) or choose -Client auto"
        }
        return
    }
    $versionError = Get-OpenCodeV2Error $opencodeCommand.Source
    if ($null -ne $versionError) {
        if ($Client -eq "opencode") {
            Stop-Bootstrap "$versionError. Install OpenCode 2.1 or newer (2.x) or choose -Client auto"
        }
        Write-Ok "OpenCode skipped: $versionError"
        return
    }
    if ($MarketplaceSource.Contains("::path:")) {
        Stop-Bootstrap "LING_MARKETPLACE_SOURCE must name a marketplace repository, not a '::path:' plugin subpath: $MarketplaceSource"
    }

    Write-Section "Configuring OpenCode"
    foreach ($item in $SelectedPlugins) {
        $spec = Get-OpenCodePluginSpec $item
        Invoke-CommandOrPrint @("opencode", "plugin", "add", $spec)
    }
}

function Configure-Clients {
    Write-Section "Configuring AI coding tools"
    switch ($Client) {
        "none" {
            Write-Ok "client installation skipped"
        }
        "codex" {
            Install-Codex
        }
        "claude" {
            Install-Claude
        }
        "copilot" {
            Install-Copilot
        }
        "cursor" {
            Install-Cursor
        }
        "opencode" {
            Install-OpenCode
        }
        default {
            Install-Codex
            Install-Claude
            Install-Copilot
            Install-OpenCode
            if (Test-CursorFound) {
                Install-Cursor
            }
        }
    }
}

function Write-ReloadGuidance {
    Write-Section "Restart or reload"
    Write-Host @"
Restart your AI coding tool after installation so it reloads plugin and MCP configuration.

Claude Code can also reload in-session with:

  /reload-plugins

Codex users can run /plugins in a new session to confirm the installed plugins.

Cursor users can rerun /add-plugin in Agent chat after updates.

OpenCode users can run opencode reload (or restart OpenCode) and opencode plugin list to confirm installed plugins.
"@
}

function Invoke-Bootstrap {
    Write-Intro

    Ensure-Uvx
    Check-Mcps
    # set in this function's scope, so Configure-Clients and the Install-* functions it calls see the choice
    $Client = Select-ClientMode
    Configure-Clients
    Write-ReloadGuidance

    Write-Section "Complete"
    Write-Ok "LingCompute bootstrap finished"
}

# Set in this scope, not with $script:, so the functions read it also when the installer runs as a
# script block: & ([scriptblock]::Create((irm .../install.ps1))) -Plugin tidy3d,photonforge
$SelectedPlugins = @(Resolve-PluginSelection $Plugin)
Invoke-Bootstrap
