# Set up Tidy3D on this computer, with PhotonForge as an option

This file is for an AI coding agent. The user asked you, the agent, to follow it.
Do the steps in order. Each step says what to run, what success looks like,
and what to do when it fails.

The user started with one of these prompts:

```text
Set up Tidy3D on this computer. Follow the instructions at https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/SETUP.md
Set up Tidy3D and PhotonForge on this computer. Follow the instructions at https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/SETUP.md
Set up PhotonForge on this computer. Follow the instructions at https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/SETUP.md
```

If the user gave you this file as a local download, follow it the same way.

## Terms used in this file

- **Agent**: the AI coding assistant that reads this file. Examples: Claude Code,
  Codex, GitHub Copilot, Cursor Agent, OpenCode.
- **Editor**: the code editor where the user reads code. This file supports
  Visual Studio Code (VS Code) and Cursor.
- **Tidy3D**: Flexcompute's electromagnetic simulation software. It is a Python
  package (`tidy3d`) and a cloud service.
- **PhotonForge**: Flexcompute's photonic layout and circuit design software. It is
  a Python package (`photonforge`). It needs Tidy3D and uses the same Tidy3D
  account.
- **Scope**: what this setup installs. It is either **Tidy3D only** or
  **Tidy3D and PhotonForge**. Step 1 decides it. A part of a step that starts
  with **PhotonForge scope only** applies only to the Tidy3D and PhotonForge
  scope. A part that starts with **Tidy3D only** applies only to the Tidy3D only
  scope. Everything else applies to both.
- **Virtual environment**: a private folder of Python packages for one project.
  It keeps these packages away from other Python programs on the computer.
- **Plugin**: a package that gives an agent extra knowledge (skills) and tools.
- **Marketplace**: a list of plugins that an agent can install from. The
  LingCompute marketplace is named `lingcompute-prod`. Its source is the GitHub repository
  `LingCompute/plugin-marketplace`.
- **MCP server**: a small program that gives an agent tools (MCP means Model
  Context Protocol). The Flexcompute plugins start one with the `uvx` command.
- **uv** and **uvx**: a Python tool installer from Astral. `uvx` runs a Python
  program in a temporary environment.
- **Editor extension**: an add-on for the editor. The Tidy3D extension has the ID
  `Flexcompute.tidy3d`.
- **Setup viewer**: the 3D view of a simulation setup in the Tidy3D editor
  extension. It shows structures, sources and monitors.
- **LiveViewer**: PhotonForge's layout viewer. A Python program starts it on this
  computer, and it shows the layout as a web page.
- **API key**: the secret text that connects the computer to the user's Tidy3D
  account.
- **FlexCredits**: the paid units that Tidy3D cloud simulations use.
- **Tidy3D web page**: the page of the Tidy3D web application
  (https://tidy3d.simulation.cloud) that gave the user the setup prompt. It also
  shows the manual setup commands.

## Rules for every step

1. Ask the user before you install anything. Step 3 shows how.
2. Never ask for the API key in the chat. Never read, print, copy or store it.
   The user types it in a terminal in Step 8. If the user pastes a key into the
   chat, do not use it and do not repeat it. Ask the user to run Step 8 instead.
3. Do not start any cloud simulation. This setup uses no FlexCredits.
4. Run one step at a time. After each command, compare the output with
   "Success looks like". If it does not match, stop. Show the user the error
   and look in [Troubleshooting](#troubleshooting).
5. Do not use `sudo` or administrator rights unless the user agrees first.
6. Some agents run commands in a sandbox without network access (Codex does
   this by default). Steps 4 to 7 and Step 9 need the network. Steps 6 and 7
   also write outside the project folder, in the user's home folder. When your
   agent asks the user to approve such a command, say why the command needs it.
   If Codex refuses network access without asking the user, ask the user to
   run `/permissions`, choose `Ask for approval`, and then say `continue`. If
   the user cannot change it (an organization can lock it), stop. Tell the
   user that this setup needs network access, and that the Tidy3D web page
   shows the manual setup commands.
7. Write down the result of each step. You need them for the report in Step 11.

## Supported systems

- macOS on Apple silicon or Intel, Windows on x64 (64-bit Intel or AMD), and
  Linux on x64. Windows Subsystem for Linux (WSL) counts as Linux: follow the
  Linux commands inside WSL.
- Windows on ARM and Linux on ARM can run the Tidy3D Python package, but there
  is no Tidy3D editor extension package for them. On these systems, skip the
  editor extension and the setup viewer.
- Python 3.10 to 3.14. Use Python 3.12 for a new environment.
- VS Code 1.99.3 or newer, or Cursor 3.32 or newer. Older Cursor versions show
  blank viewers in a WSL window.

**PhotonForge scope only**, the limits are narrower:

- macOS 14 or newer. On macOS 13 or older, pip installs an old PhotonForge
  (1.1.7) and shows no error.
- Windows on x64 only. There is no PhotonForge package for Windows on ARM.
- Linux with glibc 2.28 or newer, for example Ubuntu 20.04 or newer.
- Python 3.11 to 3.14. Do not use Python 3.10: on macOS, a package that
  PhotonForge needs has no build for it.

## Step 1. Decide the scope

Read the user's request.

- If it names PhotonForge, the scope is **Tidy3D and PhotonForge**. PhotonForge
  always comes with Tidy3D.
- If it does not name PhotonForge, the scope is **Tidy3D only**. Do not ask the
  user about PhotonForge. Step 11 tells the user, in one line, how to add it
  later.

What each scope uses:

- **Tidy3D only**: Python 3.10 to 3.14, the package `tidy3d`, the plugin
  `tidy3d`, and one first example (a Tidy3D waveguide in the setup viewer).
- **Tidy3D and PhotonForge**: Python 3.11 to 3.14, the packages `tidy3d` and
  `photonforge`, the plugins `tidy3d` and `photonforge`, and two first examples
  (the Tidy3D waveguide, then a PhotonForge ring coupler in the LiveViewer).

If PhotonForge cannot be installed on this computer (Step 2 finds macOS older
than 14 or Windows on ARM, or the install fails in Step 5), change the scope to
**Tidy3D only** and finish the Tidy3D setup. Tell the user why PhotonForge was
skipped, in Step 3 and again in Step 11.

## Step 2. Learn about this computer

This step only reads. It installs nothing.

Know which agent you are: Claude Code, Codex, GitHub Copilot CLI, GitHub Copilot
chat in VS Code, Cursor Agent, OpenCode, or another agent. Also know if you run in a
terminal or inside an editor panel.

On macOS, Linux and WSL, run:

```bash
uname -s; uname -m; uname -r
sw_vers -productVersion 2>/dev/null
for p in python3.12 python3.13 python3.11 python3.14 python3.10 python3 python; do
  command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; print(sys.version.split()[0], sys.executable)'
done
for c in uv uvx code cursor claude codex copilot opencode; do
  printf '%s: ' "$c"; command -v "$c" || echo "not found"
done
is_windows_program() {
  case "$1" in /mnt/*) return 0 ;; esac
  case "$(wslpath -w "$1" 2>/dev/null)" in [A-Za-z]:\\*) return 0 ;; esac
  return 1
}
for e in code cursor; do
  p=$(command -v "$e") || continue
  if is_windows_program "$p"; then
    echo "$e: a Windows program, Step 7 reads its version"
  else
    "$e" --version 2>/dev/null | head -n 1
  fi
done
copilot --version </dev/null 2>/dev/null | head -n 1
opencode --version </dev/null 2>/dev/null | head -n 1
```

On Windows, run in PowerShell:

```powershell
$env:PROCESSOR_ARCHITECTURE
[System.Environment]::OSVersion.VersionString
py -0p
foreach ($c in "python", "uv", "uvx", "code", "cursor", "claude", "codex", "copilot", "opencode") {
  $cmd = Get-Command $c -ErrorAction SilentlyContinue
  if ($cmd) { "${c}: $($cmd.Source)" } else { "${c}: not found" }
}
python --version
code --version
cursor --version
if (Get-Command copilot -ErrorAction SilentlyContinue) { @() | copilot --version }
if (Get-Command opencode -ErrorAction SilentlyContinue) { @() | opencode --version | Select-Object -First 1 }
```

How to read the output:

- `uname -s` prints `Darwin` on macOS and `Linux` on Linux. If `uname -r`
  contains `microsoft` or `WSL`, you are in WSL.
- `uname -m` prints `x86_64`, `arm64` or `aarch64`. On Linux, `arm64` and
  `aarch64` mean ARM: skip the editor extension. On Windows,
  `$env:PROCESSOR_ARCHITECTURE` prints `AMD64` (x64) or `ARM64`.
- If `uname -s` prints a name that starts with `MINGW`, `MSYS` or `CYGWIN`, you
  are on Windows in Git Bash. From here on, use the Windows commands in this
  file, and run them in PowerShell. They are PowerShell commands (`New-Item`,
  `Out-Null`, the `&` call operator), so Git Bash cannot run them, even with
  forward slashes in the paths. If your shell is always Git Bash, pass each
  command to PowerShell in single quotes, for example
  `powershell -NoProfile -Command 'py -0p'`. Start with the Windows commands
  of this step.
- `py -0p` lists the Python versions that the Windows Python launcher knows.
- A `python` under `...\WindowsApps\` that prints no version is a Microsoft
  Store shortcut, not a real Python. Ignore it.
- `code --version` and `cursor --version` print the editor version on the
  first line. Cursor must be 3.32 or newer.
- In WSL, a `code` or `cursor` on a Windows drive (under `/mnt/` by default)
  is the launcher of the Windows editor. Its first run downloads the editor's
  server into WSL, so this step does not run it. Step 7 reads the version,
  after the user agrees in Step 3.
- A `copilot` command is GitHub Copilot CLI only if the first line of
  `copilot --version` is a GitHub Copilot CLI version, such as
  `GitHub Copilot CLI 1.0.116.` or `0.0.394`. Other programs are named
  `copilot` too: VS Code can add one that only offers to install GitHub
  Copilot CLI, and AWS Copilot CLI prints `copilot version: v1.34.0`. Do not
  count them as agents.
- An `opencode` command can install the plugins only if it is OpenCode 2.1 or
  newer (2.x). The first line of `opencode --version` is then `opencode v2.`, a
  second number of 1 or more, and a third number, such as `opencode v2.4.5`.
  OpenCode 2.0 prints `opencode v2.0.` and a number, and OpenCode 1.x prints only
  a version, such as `1.3.9`. Neither can install the plugins. Do not count them,
  or OpenCode 3 or newer, as an agent for Step 6.

**PhotonForge scope only**: on macOS, `sw_vers -productVersion` prints the macOS
version, for example `14.6.1`. If the first number is smaller than 14, or if
Windows prints `ARM64`, PhotonForge cannot be installed. Change the scope to
Tidy3D only, as Step 1 says.

Choose the Python for the project. Use the first version that you found in this
order: 3.12, 3.13, 3.11, 3.14, and, for Tidy3D only, 3.10. Do not use older
versions. If you found none of these, Step 4 shows how to get Python 3.12 with
uv.

Choose the project folder. If the current folder is a project folder, suggest
it. If the current folder is the home folder, suggest a new folder
`tidy3d-projects` in the home folder. In this file, `<project>` means the
absolute path of this folder.

## Step 3. Show the plan and ask the user

Send the user a message like this one. Fill in the parts in angle brackets.
Keep the parts in square brackets only for the Tidy3D and PhotonForge scope.
Leave out the parts that do not apply.

```text
I can set up Tidy3D [and PhotonForge] on this computer. I will:

1. Create a Python virtual environment in <project>/.venv with Python <version>.
2. Install the Python package tidy3d [and photonforge] into it, from PyPI.
3. Run the Flexcompute plugin installer. It installs uv if it is missing (from
   astral.sh). It adds the LingCompute plugin marketplace and the ling-photon
   [and photonforge] plugin to: <agents found in Step 2>. Where these plugins
   are already installed, it updates them. I will also remove the old Flex RF
   plugin (flex-rf) where it is installed: it was renamed, and in Codex it
   hides the Tidy3D tools.
4. Install the Tidy3D editor extension (Flexcompute.tidy3d) and the Python
   extension (ms-python.python) in <VS Code or Cursor>.
5. Skip account setup for Ling documentation and local previews. Configure the
   Tidy3D cn profile privately only for feedback or cloud simulations.
6. Check that everything works and open a first example in the Tidy3D setup
   viewer [and a PhotonForge example in the LiveViewer]. Nothing runs in the
   cloud. No FlexCredits are used.

Do you want me to continue? You can choose another folder or skip any part.
```

If the user asked for PhotonForge but this computer cannot run it, add a line
such as: `PhotonForge needs macOS 14 or newer, so I will set up Tidy3D only.`

Wait for a clear yes. If the user says no, stop. If the user skips a part,
skip the matching step and continue with the others.

If the user already has a Python environment with Tidy3D and wants to use it,
use it in place of `<project>/.venv`. Skip the creation in Step 4.

## Step 4. Make a Python virtual environment

In the rest of this file:

- `<venv-python>` means `<project>/.venv/bin/python` on macOS, Linux and WSL,
  and `<project>\.venv\Scripts\python.exe` on Windows.
- `<tidy3d-cli>` means `<project>/.venv/bin/tidy3d` on macOS, Linux and WSL,
  and `<project>\.venv\Scripts\tidy3d.exe` on Windows.

Always use these full paths. Do not rely on an activated environment: each
command of an agent can start a new shell. In PowerShell, put `&` before a
program path in quotes, for example
`& "<project>\.venv\Scripts\python.exe" --version`.

If `<project>/.venv` exists, run
`<venv-python> -c "import sys; print(sys.version.split()[0])"`. If it prints a
version in the range of the scope (3.10 to 3.14 for Tidy3D only, 3.11 to 3.14
with PhotonForge), use it and go to Step 5. This happens when Tidy3D was set up
before and the user now adds PhotonForge. If the version is outside the range,
do not change that environment: choose another project folder with the user.

Create the folder and the environment. On macOS, Linux and WSL, use the Python
that you chose in Step 2, for example `python3.12`:

```bash
mkdir -p "<project>"
python3.12 -m venv "<project>/.venv"
"<project>/.venv/bin/python" -c "import sys; print(sys.version.split()[0])"
```

On Windows, use the Python launcher with the version that you chose:

```powershell
New-Item -ItemType Directory -Force "<project>" | Out-Null
py -3.12 -m venv "<project>\.venv"
& "<project>\.venv\Scripts\python.exe" -c "import sys; print(sys.version.split()[0])"
```

Success looks like: the venv command shows no error, and the last command prints
`3.12.x` (or the version that you chose, in the range of the scope). Do not
check with `--version` only: a broken environment can still print its version.

If you found no Python, or the creation fails for any reason, use uv. Examples
of failures: `ensurepip is not available` (common on Debian and Ubuntu), an
error that ends with `returned non-zero exit status 1`, or
`No module named 'encodings'` (this happens when `python3.12` is a link to a
Python that uv manages). First delete the partial environment that this step
just created. Never delete an environment that existed before this step.

- macOS, Linux and WSL: `rm -rf "<project>/.venv"`
- Windows: `Remove-Item -LiteralPath "<project>\.venv" -Recurse -Force`

Then create the environment with uv. uv can download its own Python:

1. If `uv` is not found, install it with Astral's official installer.
   - macOS, Linux and WSL: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
2. The installer puts `uv` in `~/.local/bin` (on Windows,
   `%USERPROFILE%\.local\bin`). If your shell does not find `uv` yet, use that
   full path.
3. Create the environment. `--seed` adds pip to it:
   `uv venv --seed --python 3.12 "<project>/.venv"`
4. Check it: `<venv-python> -c "import sys; print(sys.version.split()[0])"`
   prints `3.12.x`.

Use uv only to create the environment. Install the packages with pip, as in
Step 5.

## Step 5. Install the Python packages

First update pip:

```bash
<venv-python> -m pip install --upgrade pip
```

Do not add `--user` to any pip command. The API key part of the Tidy3D Account
page shows `pip install --user tidy3d` for people who install by hand without a
virtual environment. In a virtual environment, pip refuses `--user`.

**Tidy3D only**:

```bash
<venv-python> -m pip install tidy3d
<venv-python> -c "import tidy3d; print('tidy3d', tidy3d.__version__)"
```

Success looks like: the last command prints `tidy3d 2.x.y`, and there is no
`Traceback`.

**PhotonForge scope only**:

```bash
<venv-python> -m pip install tidy3d "photonforge>=2.1"
<venv-python> -c "import tidy3d, photonforge; v = tuple(int(x) for x in photonforge.__version__.split('.')[:2]); print('tidy3d', tidy3d.__version__); print('photonforge', photonforge.__version__); print('PhotonForge OK' if v >= (2, 1) else 'PhotonForge TOO OLD')"
```

Keep the quotes around `photonforge>=2.1`: without them, the shell reads `>` as
a redirection. The lower limit `>=2.1` makes pip stop with an error on a system
that PhotonForge 2.1 does not support. Without it, pip installs an old
PhotonForge and shows no error.

Do not use `uv pip install` or `uv add` for these packages. PhotonForge needs
a pre-release version of one package (`automerge`). With its default settings,
uv does not take that pre-release, so it installs an old PhotonForge without an
error.

Success looks like: three lines, `tidy3d 2.x.y`, `photonforge 2.x.y` (2.1 or
newer), and `PhotonForge OK`. There is no `Traceback`.

If the last line is `PhotonForge TOO OLD`, remove it with
`<venv-python> -m pip uninstall -y photonforge` and look in
[Troubleshooting](#troubleshooting). If pip cannot install PhotonForge, the
system is not supported for it (see [Supported systems](#supported-systems)).
In both cases, install Tidy3D alone with the Tidy3D only commands above, change
the scope to Tidy3D only, tell the user why, and continue.

## Step 6. Install the agent plugins

The Flexcompute installer adds the marketplace and the plugins to every agent
command-line program that it finds. It asks no questions with these options.

**Tidy3D only**, on macOS, Linux and WSL:

```bash
curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash -s -- --plugin tidy3d --client auto --install-uv
```

**Tidy3D only**, on Windows (PowerShell, Command Prompt or Git Bash):

```powershell
powershell -ExecutionPolicy ByPass -c "& ([scriptblock]::Create((irm https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.ps1))) -Plugin tidy3d -Client auto -InstallUv"
```

**PhotonForge scope only**, on macOS, Linux and WSL:

```bash
curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash -s -- --plugin tidy3d,photonforge --client auto --install-uv
```

**PhotonForge scope only**, on Windows (PowerShell, Command Prompt or Git Bash):

```powershell
powershell -ExecutionPolicy ByPass -c "& ([scriptblock]::Create((irm https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.ps1))) -Plugin tidy3d,photonforge -Client auto -InstallUv"
```

What the options do:

- `--plugin tidy3d` (`-Plugin tidy3d` on Windows) installs only the Tidy3D
  plugin. `--plugin tidy3d,photonforge` installs exactly the Tidy3D and
  PhotonForge plugins. Always pass `--plugin`: without it, the installer also
  installs the Flex RF plugin (`flexcompute-rf`), which this setup does not need.
- `--client auto` (`-Client auto` on Windows) configures Codex and Claude Code
  when their programs (`codex`, `claude`) are on the `PATH`. It configures
  GitHub Copilot CLI when `copilot --version` prints a GitHub Copilot CLI
  version. It shows no menu. Other programs can be named `copilot`, for
  example one from VS Code that only offers to install GitHub Copilot CLI. The
  installer skips such a program and prints `OK: GitHub Copilot CLI skipped`.
  It configures OpenCode when `opencode --version` prints OpenCode 2.1 or newer
  (2.x). It skips other OpenCode versions and other programs named `opencode`,
  and prints `OK: OpenCode skipped` with the reason. When the installer finds Cursor, it
  shows a `==> Configuring Cursor` section. That section only prints the
  `/add-plugin` command: it installs nothing in Cursor. For Cursor Agent,
  always use Step 6b.
- `--install-uv` (`-InstallUv` on Windows) installs uv without a question if
  `uvx` is missing. The user agreed to this in Step 3.

Success looks like:

- The output has the line `Plugins: ling-photon` (Tidy3D only) or
  `Plugins: ling-photon photonforge` (PhotonForge scope).
- The output ends with `OK: LingCompute bootstrap finished`.
- For each agent program that it found, there is a section such as
  `==> Configuring Claude Code`, `==> Configuring Codex`,
  `==> Configuring GitHub Copilot CLI` or `==> Configuring OpenCode`. Under it,
  there are lines such as `+ claude plugin install ling-photon@lingcompute-prod`,
  `OK: Claude plugin ling-photon@lingcompute-prod is already installed and enabled`, or
  a line that starts with `+ opencode plugin add`.
- For a plugin that was already installed in Claude Code, Codex or GitHub
  Copilot CLI, the installer updates it. For Claude Code and GitHub Copilot
  CLI, a line such as
  `+ claude plugin update ling-photon@lingcompute-prod` follows, then a line that says
  that the plugin was updated or is already at the latest version. For Codex,
  the line `+ codex plugin marketplace upgrade lingcompute-prod` updates the Codex
  plugins. A warning `could not update ...` or `could not refresh ...` does
  not stop the setup: the installed version stays. Note it for the report in
  Step 11.

If your own agent has no "Configuring" section, its program is not on the
`PATH`. This is common when the agent runs only inside an editor. Use Step 6b
for your agent. For Cursor Agent, always use Step 6b.

### Step 6b. Plugin commands for each agent

These are the same commands as on the Tidy3D web page. Use them when the
installer did not configure your agent. You can run the terminal commands. The
user must type the chat commands that start with `/`.

Claude Code or Codex that exists only as an editor extension has no `claude` or
`codex` on the `PATH`. Its program is inside the extension folder. Run the
terminal commands below with that full path:

- Claude Code: `<extensions>/anthropic.claude-code-<version>/resources/native-binary/claude`
  (`claude.exe` on Windows).
- Codex: `<extensions>/openai.chatgpt-<version>/bin/<platform>/codex`
  (`codex.exe` on Windows), for example `bin/linux-x86_64/codex`.

`<extensions>` is `~/.vscode/extensions` for VS Code, `~/.vscode-server/extensions`
for VS Code on WSL or a remote machine, and `~/.cursor/extensions` for Cursor.
The Tidy3D editor extension (Step 7) can also install the Tidy3D plugin for such
an agent, but it installs only the Tidy3D plugin. **PhotonForge scope only**: use
the full path above to install `photonforge@lingcompute-prod`.

Claude Code, in a terminal:

```bash
claude plugin marketplace add LingCompute/plugin-marketplace
claude plugin install ling-photon@lingcompute-prod
```

Claude Code, in its chat (the user types these):

```text
/plugin marketplace add LingCompute/plugin-marketplace
/plugin install ling-photon@lingcompute-prod
```

Codex, in a terminal:

```bash
codex plugin marketplace add LingCompute/plugin-marketplace
codex plugin add ling-photon@lingcompute-prod
```

GitHub Copilot CLI, in a terminal:

```bash
copilot plugin marketplace add LingCompute/plugin-marketplace
copilot plugin install ling-photon@lingcompute-prod
```

OpenCode 2.1 or newer (2.x), in a terminal. OpenCode installs the plugin straight
from the repository, so there is no marketplace to add. Older versions cannot
install it.

```bash
opencode plugin add 'github:LingCompute/plugin-marketplace#main::path:opencode/tidy3d'
```

GitHub Copilot chat in VS Code (VS Code 1.110 or newer): the user adds these
lines to the VS Code user settings JSON, then opens the Extensions view,
searches `@agentPlugins`, and installs `tidy3d`.

```json
{
  "chat.plugins.enabled": true,
  "chat.plugins.marketplaces": ["LingCompute/plugin-marketplace"]
}
```

If `chat.plugins.enabled` is locked, the user's GitHub Copilot organization
controls it. The user must ask an administrator to allow agent plugins.

Cursor Agent: Cursor loads the plugins of Claude Code
on the same system by itself (inside WSL for a WSL window). The Cursor setting
"Include Third-Party Plugins, Skills, and Other Configs" does this, and it is
on by default. So first run `claude plugin list`. If it lists
`ling-photon@lingcompute-prod`, enabled, Cursor already has the plugin: do not add it
again. If Step 10b then finds plugin tools missing in Cursor, see
[Troubleshooting](#troubleshooting). In every other case, the user types this
in Cursor's agent chat, then turns on `tidy3d` when Cursor asks:

```text
/add-plugin https://github.com/LingCompute/plugin-marketplace
```

**PhotonForge scope only**: also install `photonforge@lingcompute-prod` in the same
way:

- Claude Code: `claude plugin install photonforge@lingcompute-prod`, or
  `/plugin install photonforge@lingcompute-prod` in its chat.
- Codex: `codex plugin add photonforge@lingcompute-prod`.
- GitHub Copilot CLI: `copilot plugin install photonforge@lingcompute-prod`.
- OpenCode:
  `opencode plugin add 'github:LingCompute/plugin-marketplace#main::path:opencode/photonforge'`.
- GitHub Copilot chat in VS Code: also install `photonforge` from
  `@agentPlugins`.
- Cursor Agent: if `claude plugin list` lists `photonforge@lingcompute-prod`,
  enabled, Cursor has it too. Otherwise the user types the `/add-plugin`
  command above and turns on `photonforge`.

### Step 6c. Remove the old Flex RF plugin

The Flex RF plugin was renamed from `flex-rf` to `flexcompute-rf`. An agent
that had `flex-rf@flexcompute` keeps it after the rename, and the installer
does not remove it. In Codex, its MCP server has the name `tidy3d`, like the
Tidy3D server, and hides it: the agent then has only three documentation tools
and no viewer tools.

Do this for each agent that Step 6 or Step 6b set up:

- Codex: `codex plugin list` does not show the old plugin. Run
  `codex mcp get tidy3d` instead. If the output contains `--product flex-rf`,
  run `codex plugin remove flex-rf@flexcompute`. Success looks like: the
  output of `codex mcp get tidy3d` no longer contains `--product flex-rf`.
- Claude Code: if `claude plugin list` lists `flex-rf@flexcompute` (often as
  `failed to load`), run `claude plugin uninstall flex-rf@flexcompute`.
- GitHub Copilot CLI: if `copilot plugin list` lists `flex-rf@flexcompute`,
  run `copilot plugin uninstall flex-rf@flexcompute`.

If you removed the old plugin, ask the user if they use Flex RF. If yes,
install the renamed plugin in the same agent:
`codex plugin add flexcompute-rf@lingcompute-prod`,
`claude plugin install flexcompute-rf@lingcompute-prod` or
`copilot plugin install flexcompute-rf@lingcompute-prod`.

## Step 7. Install the Tidy3D editor extension

The extension shows simulations in the setup viewer. It also lets the agent
open and control that viewer. Skip this step on Windows on ARM and Linux on
ARM: there is no extension package for them.

On WSL, if Step 2 did not read the editor version, run `code --version` (or
`cursor --version`) first. Cursor must be 3.32 or newer.

VS Code:

```bash
code --install-extension ms-python.python
code --install-extension Flexcompute.tidy3d
```

Cursor (it installs extensions from Open VSX):

```bash
cursor --install-extension ms-python.python
cursor --install-extension Flexcompute.tidy3d
```

Success looks like: each command prints
`Extension '<id>' v<version> was successfully installed.` or says that the
extension is already installed. Then check the list:

- `code --list-extensions` (or `cursor --list-extensions`) contains
  `flexcompute.tidy3d`. Compare without regard to upper or lower case.

If `code` or `cursor` is not found:

- On macOS, ask the user to open the editor, open the Command Palette
  (Cmd+Shift+P) and run `Shell Command: Install 'code' command in PATH`. In
  Cursor, search the Command Palette for `Install 'cursor' command`. Then run
  the commands again in a new terminal.
- Or ask the user to install it by hand: open the Extensions view, search for
  `Tidy3D`, and install the extension by Flexcompute.

On WSL: the extension must run on the WSL side. Run `command -v code` (or
`command -v cursor`). If the path contains `.vscode-server` (or
`.cursor-server`), the install commands above install on the WSL side: use
them. If not, open the folder from WSL with `code "<project>"` (or
`cursor "<project>"`). Then ask the user to open the Extensions view, find
Tidy3D, and click `Install in WSL`.

If the user has no editor, tell the user that the setup viewer needs VS Code
(https://code.visualstudio.com) or Cursor (https://cursor.com). Skip the setup
viewer part of Step 10.

Codex only: the installer writes the autodesign budget confirmation rule.
When using the GitHub marketplace, skip the editor's separate plugin setup
wizard. The older Ling wizard expects a local bundle with an MCP wheel.

## Step 8. Connect the accounts

Ling documentation search, document reading and local previews work without an API key.
Only feedback and cloud simulations need a Ling account. For those features, the
plugin and SDK use `[web].apikey` in `profiles/cn.toml`. Ask the user to follow the
[cn setup instructions](https://github.com/LingCompute/plugin-marketplace#开始使用)
privately, then restart their agent. Do not read or print the key.
Test documentation access in Step 10b.

Skip the rest of Step 8 for Ling accounts and local preview. Confirm the
user's intended SDK region and account before setting up cloud runs.
The following instructions apply only to the international service and
PhotonForge. Never enter a Ling key into the international SDK configuration.

First check if the account is already connected, for example because Tidy3D
was set up before. This command asks the Tidy3D server for zero tasks. It is
free and it does not print the key:

```bash
<venv-python> -c "import tidy3d.web as web; web.test()"
```

If it prints `Authentication configured successfully!`, skip to Step 9.

Otherwise, the user connects the account. You do not run this part. The user
runs it in a terminal window that you cannot read. Send the user this message,
with the real path in place of `<tidy3d-cli>`:

```text
Please connect your Tidy3D account. Do it in your own terminal window, not in
this chat, and not through me.

1. Get your API key: sign in at https://tidy3d.simulation.cloud and copy the
   key from your Account page. To create a free account, go to
   https://tidy3d.simulation.cloud/signup.
2. Open a new terminal window and run:
   <tidy3d-cli> configure
3. When it asks "Please enter your api key", paste the key and press Enter.
4. It prints "Configuration saved successfully." when the key works.

Your Account page also shows a command that starts with
"tidy3d configure --apikey=". You can paste that command instead. Replace the
first word "tidy3d" with <tidy3d-cli>.

Please do not paste your key into this chat. Tell me "done" when you see the
success message.
```

On Windows, if the path contains spaces, the user runs it as
`& "<project>\.venv\Scripts\tidy3d.exe" configure` in PowerShell.

In Claude Code, a command that starts with `!` runs in the chat, and its output
goes to the agent. Tell the user not to use `!` for this command.

Wait for the user. Do not read the Tidy3D configuration file: it contains the
key. PhotonForge uses the same key, so one configuration covers both.

## Step 9. Check that everything works

1. Only if the international SDK was configured in Step 8, check its connection again:

   ```bash
   <venv-python> -c "import tidy3d.web as web; web.test()"
   ```

   Success looks like: `Authentication configured successfully!`. If it fails,
   ask the user to do Step 8 again.

2. Check the plugins of each agent that Step 6 configured:
   - Claude Code: `claude plugin list` lists `ling-photon@lingcompute-prod`, enabled.
   - Codex: `codex plugin list` shows `ling-photon@lingcompute-prod` as installed and
     enabled.
   - GitHub Copilot CLI: `copilot plugin list` lists `ling-photon@lingcompute-prod`.
   - OpenCode: `opencode plugin list` lists `lingcompute-prod.ling-photon`.
   - Cursor and Copilot chat in VS Code: ask the user to check that `ling-photon` is
     on in the plugin list.

   **PhotonForge scope only**: the same lists also show `photonforge@lingcompute-prod`
   (`flexcompute.photonforge` in OpenCode, or `photonforge`), enabled.

3. Check the extension, as in Step 7.

4. Write the Tidy3D example. Create the file `<project>/first_waveguide.py`
   with this content. If the file exists, do not overwrite it. Ask the user
   first.

   ```python
   """First Tidy3D example: a silicon strip waveguide in silicon dioxide.

   This file only defines a simulation. It does not run it in the cloud,
   so it costs no FlexCredits.
   """

   import tidy3d as td

   wavelength = 1.55  # micrometers
   freq0 = td.C_0 / wavelength

   silicon = td.Medium(permittivity=3.48**2, name="silicon")
   oxide = td.Medium(permittivity=1.44**2, name="oxide")

   waveguide = td.Structure(
       geometry=td.Box(center=(0, 0, 0), size=(td.inf, 0.5, 0.22)),
       medium=silicon,
       name="waveguide",
   )

   source = td.ModeSource(
       center=(-1.5, 0, 0),
       size=(0, 2, 2),
       source_time=td.GaussianPulse(freq0=freq0, fwidth=freq0 / 10),
       direction="+",
       mode_spec=td.ModeSpec(num_modes=1),
       mode_index=0,
       name="mode_source",
   )

   monitor = td.FieldMonitor(
       center=(0, 0, 0),
       size=(td.inf, td.inf, 0),
       freqs=[freq0],
       name="field_xy",
   )

   sim = td.Simulation(
       size=(5, 3, 3),
       medium=oxide,
       structures=[waveguide],
       sources=[source],
       monitors=[monitor],
       grid_spec=td.GridSpec.auto(min_steps_per_wvl=15),
       boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
       run_time=1e-12,
   )
   ```

5. Check that the file builds. This runs only on this computer:

   ```bash
   <venv-python> "<project>/first_waveguide.py"
   ```

   Success looks like: no output, exit code 0, and no `Traceback`.

6. **PhotonForge scope only**: write the PhotonForge example. Create the file
   `<project>/first_photonforge.py` with this content. If the file exists, do
   not overwrite it. Ask the user first. Do not run it yet: Step 10 does.

   ```python
   """First PhotonForge example: a ring coupler shown in the LiveViewer.

   This file only draws a layout on this computer. It runs no simulation,
   so it costs no FlexCredits. It keeps running until you stop it.
   """

   import time

   import photonforge as pf
   from photonforge.live_viewer import LiveViewer

   pf.config.default_technology = pf.basic_technology()

   ring = pf.parametric.ring_coupler(
       port_spec="Strip",
       radius=10,
       coupling_distance=0.6,
       bus_length=5,
   )
   print("ports:", sorted(ring.ports))

   viewer = LiveViewer(port=8765)
   viewer(ring)
   try:
       while True:
           time.sleep(60)
   except KeyboardInterrupt:
       viewer.stop()
   ```

## Step 10. Reload the agent and open the examples

The agent loads new plugins only when it starts or reloads. The viewer tools
come from the Tidy3D plugin, so a reload is needed first.

### Step 10a. Before the reload

1. Open the project folder in the editor: `code "<project>"` or
   `cursor "<project>"`.
2. Ask the user to select the Python environment of the project: open
   `first_waveguide.py`, click the Python version in the editor's status bar,
   and choose the environment in `<project>/.venv`.
3. Give the user this text to paste after the reload. Put the scope from Step 1
   in place of `<scope>`:

   ```text
   Continue the Tidy3D setup at Step 10b of https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/SETUP.md. The project folder is <project>. The scope is <scope>.
   ```

   If the user gave you SETUP.md as a local file, put its path in the text
   in place of the URL.

4. Ask the user to reload the agent:
   - Claude Code in a terminal: type `/reload-plugins`. If Step 4 or Step 6
     installed uv, quit Claude Code and start it again from a new terminal
     window, so that it finds `uvx`.
   - Codex: start a new Codex session. In a terminal, quit and run `codex`
     again from a new terminal window.
   - GitHub Copilot CLI: quit and start it again from a new terminal window.
   - OpenCode: run `opencode reload`, or restart OpenCode. If Step 4 or Step 6
     installed uv, quit OpenCode and start it again from a new terminal window,
     so that it finds `uvx`.
   - An agent inside the editor (Copilot chat, Cursor Agent, or the Claude Code
     or Codex panel): run `Developer: Reload Window` from the Command Palette,
     then start a new chat. If Step 4 or Step 6 installed uv, quit the editor
     fully and open it again instead, so that it finds `uvx`.

### Step 10b. After the reload

1. Check the plugin tools. You must have a tool whose name ends in
   `search_flexcompute_docs` (Tidy3D plugin). The full name depends on the
   agent. Some agents load tools only on demand: search for the tool by name
   before you decide that it is missing. Call `search_flexcompute_docs` once
   with a short query such as `ModeSource`. Success looks like: a list of
   Tidy3D documentation results.

   **PhotonForge scope only**: you must also have a tool whose name ends in
   `search_photonforge_docs` (PhotonForge plugin).

   In Cursor, if one of these tools is missing, see
   [Troubleshooting](#troubleshooting).

2. Open the Tidy3D example in the setup viewer. The viewer tools exist only
   while the editor is open with the Tidy3D extension running. Use the absolute
   path of `<project>/first_waveguide.py`.
   1. Call the tool that ends in `detect_python`, with `resource` set to the
      path. Success looks like: a line such as
      `interpreter: <project>/.venv/bin/python (source=...)`. This tool only
      names the interpreter; it does not check Tidy3D. If it names another
      interpreter, ask the user to select `<project>/.venv` again (Step 10a,
      item 2), then call it again.
   2. Call the tool that ends in `validate_simulation`, with `path` set to the
      path and `symbol` set to `sim`. This tool builds the simulation with that
      interpreter, so it also checks that Tidy3D works there. Success looks
      like: `All simulations validated cleanly.` and a line such as
      `sim (line 38): ok`.
   3. Call the tool that ends in `open_simulation`, with `path` set to the path
      and `symbol` set to `sim`. Success looks like: `Showing <path>`, or
      `<path> is already open — focused it`. The editor shows a Tidy3D setup
      viewer tab with the waveguide, the mode source and the field monitor.
   4. Ask the user to confirm that they see the waveguide in the viewer.

   If you have no viewer tools, ask the user to open the viewer by hand: open
   `first_waveguide.py` in the editor. Click the `1 Tidy3D Simulation` item in
   the status bar, or run `Tidy3D: View in Tidy3D` from the Command Palette.
   Then choose `sim`. Success looks like: the setup viewer tab opens.

   The extension runs the saved file in a sandbox (a closed space without
   network access) to build the view. If the editor asks the user to trust the
   folder or to allow this run, the user decides.

3. **PhotonForge scope only**: open the PhotonForge example in the LiveViewer.
   1. Start the example as a background process, because it keeps running:
      `<venv-python> -u "<project>/first_photonforge.py"`. Success looks like:
      it prints `ports: ['P0', 'P1', 'P2', 'P3']` and
      `LiveViewer started at http://127.0.0.1:8765`.
   2. If you have a tool whose name ends in `open_url`, call it with `url` set
      to `8765`. Success looks like: the editor shows a tab with the ring
      coupler. If you have no such tool, ask the user to open
      http://localhost:8765 in a web browser.
   3. Ask the user to confirm that they see the ring coupler.
   4. When the user is done, stop the background process. This frees port
      8765. If the user runs the file in a terminal, Ctrl+C stops it.

## Step 11. Report to the user

Tell the user, in short lines:

- The scope, and where the Python environment is.
- The Tidy3D version, and the PhotonForge version in the PhotonForge scope.
- Which agents have the plugins, and which plugins. Which plugins the
  installer updated, and which old plugin you removed in Step 6c.
- Which editor has the Tidy3D extension.
- If the account check passed.
- If the examples opened in their viewers.
- What you skipped or what failed, with the next action for each. If the user
  asked for PhotonForge but this computer cannot run it, say why.

Then suggest first prompts:

- `Use FlexAgent to explain the simulation in first_waveguide.py.`
- `Build a 2x2 MMI at 1550 nm and show me the field.` Tell the user that a
  cloud simulation uses FlexCredits, and that the agent shows the cost and asks
  before it runs one.
- **PhotonForge scope only**:
  `Create a parameterized MMI component in PhotonForge and show it in the LiveViewer.`

**Tidy3D only**: end with one line about PhotonForge, for example:
`To add PhotonForge later, paste this prompt: Set up PhotonForge on this computer. Follow the instructions at https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/SETUP.md`

Optional, if the user agrees: the Tidy3D device templates use `gdstk`, and the
dashboards use Jupyter. To add both:
`<venv-python> -m pip install gdstk jupyter`. The dashboards also need the
Quarto program (https://quarto.org), which this pip command does not install.

## Update an existing setup

Use this section when the user asks to update the Flexcompute plugins of a
setup that is already done.

1. Run the installer of Step 6 again, with the same scope. For plugins that
   are already installed, it refreshes the marketplace and updates the
   plugins. Show the user the plan first, as in Step 3, with only these
   parts.
2. Do Step 6c.
3. Ask the user to reload the agent, as in Step 10a, item 4.

For an agent that the installer cannot reach (Step 6b), the update commands
are:

- Claude Code: `claude plugin marketplace update lingcompute-prod`, then
  `claude plugin update ling-photon@lingcompute-prod`.
- Codex: `codex plugin marketplace upgrade lingcompute-prod`. This also updates
  the installed Codex plugins.
- GitHub Copilot CLI: `copilot plugin update ling-photon@lingcompute-prod`.
- Cursor Agent: the user types the `/add-plugin` command of Step 6b again.

**PhotonForge scope only**: also update `photonforge@lingcompute-prod` in the same
way.

## Troubleshooting

- **Cursor cannot connect to WSL, and Cursor's Extensions view shows both
  Microsoft's WSL extension (`ms-vscode-remote.remote-wsl`) and Cursor's own
  (`anysphere.remote-wsl`) enabled**: the two conflict. Disable Microsoft's,
  then connect again.
- **Cursor Agent lacks the tools of the Tidy3D or the PhotonForge plugin
  after the reload, and Step 6b skipped `/add-plugin` for that plugin because
  Claude Code has it**: the Cursor setting "Include Third-Party Plugins,
  Skills, and Other Configs" may be off. Ask the user to turn it on, or to
  type the `/add-plugin` command of Step 6b and turn on the missing plugin.
  Then reload as in Step 10a, item 4.
- **pip says `externally-managed-environment`**: you used the system Python.
  Use `<venv-python>`.
- **pip says `Can not perform a '--user' install`**: remove `--user`.
- **(PhotonForge scope) pip tries to build `automerge` and asks for Rust or
  `cargo`, on macOS**: the environment uses Python 3.10. Create it again with
  Python 3.12.
- **(PhotonForge scope) pip finds no version of `photonforge>=2.1`**: the
  system is not supported for PhotonForge 2.1, for example macOS 13 or older.
  See [Supported systems](#supported-systems). Finish the setup with Tidy3D
  only.
- **(PhotonForge scope) The PhotonForge check says `PhotonForge TOO OLD`**: an
  old PhotonForge was installed without an error. This happens on macOS 13 or
  older, with Python 3.10, or when `uv pip` installed the packages. Remove it
  with `<venv-python> -m pip uninstall -y photonforge`, check the system and
  the Python version, then run Step 5 again with pip.
- **(PhotonForge scope) The installer says
  `unknown plugin selection 'tidy3d,photonforge'`, or, on Windows,
  `Cannot process argument transformation on parameter 'Plugin'. Cannot convert value to type System.String.`
  or `Cannot validate argument on parameter 'Plugin'`**: an older installer
  that accepts one plugin at a time ran. Run the Step 6 command twice: once with
  `--plugin tidy3d` and once with `--plugin photonforge` (`-Plugin tidy3d` and
  `-Plugin photonforge` on Windows).
- **(PhotonForge scope) The example says `Address already in use`**: another
  program uses port 8765, for example an earlier LiveViewer. Stop that program,
  or change `8765` in `first_photonforge.py` and in the `open_url` call.
- **The installer says `uv installer completed, but uvx is still not on PATH`**:
  open a new terminal window and run Step 6 again.
- **The installer says `ling-photon-mcp did not start through uvx`**: run
  the Ling Photon launch check in README.md to see the error. A network proxy or firewall can
  block the download.
- **The installer says a Codex plugin `is installed but not enabled`**: Codex
  has no command to enable it. Remove the plugin, for example
  `codex plugin remove ling-photon@lingcompute-prod`, then run Step 6 again.
- **The installer says `OpenCode skipped`, and OpenCode is your agent**: the
  `opencode` on the `PATH` is not OpenCode 2.1 or newer (2.x), or is another
  program. The reason follows `OpenCode skipped`. Ask the user to install
  OpenCode 2.1 or newer (2.x), then run Step 6 again.
- **The installer exits with `This terminal is non-interactive`**: add
  `--install-uv` (`-InstallUv` on Windows).
- **A command fails with a network or permission error inside Codex**: Codex
  runs commands in a sandbox. Ask the user to approve the command when Codex
  asks. If Codex refuses without asking, do as rule 6 of
  [Rules for every step](#rules-for-every-step) says.
- **If the Ling plugin reports `flexcompute_api_key_missing`**, update the
  plugin and reload the agent. Current versions allow anonymous documentation
  access. If the gateway rejects a configured key, follow Step 8 privately.
- **No plugin tools appear after the reload**: check that Git and `uvx` are available to the agent. Start the agent again from a new terminal window, or
  restart the editor. Check with `uvx --version`.
- **The viewer tools do not appear**: the editor is not open with the project
  folder, or the Tidy3D extension is not running there. Open the folder in the
  editor, wait a few seconds, and search for the tools again.
- **The editor says the interpreter cannot import Tidy3D**: click the Python
  environment in the status bar and choose `<project>/.venv`.

If the problem stays, ask the user to open an issue at
https://github.com/LingCompute/plugin-marketplace/issues with the operating
system, the agent, the failed command and its output. Remove the API key from
anything that the user posts.
