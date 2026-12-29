#!/usr/bin/env bash
set -euo pipefail

MARKETPLACE_SOURCE="${LING_MARKETPLACE_SOURCE:-LingCompute/plugin-marketplace}"
MARKETPLACE_NAME="lingcompute-prod"

CLIENT_MODE="prompt"
INSTALL_UV=0
SELECTED_PLUGINS=(ling-photon photonforge flexcompute-rf flow360)

usage() {
  cat <<'EOF'
LingCompute agentic coding bootstrap

Usage:
  install.sh [options]

Options:
  --plugin all|ling-photon|tidy3d|photonforge|flexcompute-rf|flex-rf|flow360[,...]
                                   Plugins to install: one name, or a comma-separated
                                   list such as tidy3d,photonforge. Defaults to all.
  --client prompt|auto|codex|claude|copilot|cursor|opencode|none
                                   Client to configure. Defaults to prompt.
  --install-uv                     Install uv without prompting if uvx is missing.
  -h, --help                       Show this help.

Examples:
  curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash
  curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash -s -- --install-uv
  curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash -s -- --plugin tidy3d,photonforge
  bash install.sh --client codex --plugin ling-photon
EOF
}

section() {
  printf '\n==> %s\n' "$*"
}

ok() {
  printf 'OK: %s\n' "$*"
}

warn() {
  printf 'WARN: %s\n' "$*" >&2
}

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

run_or_print() {
  printf '+ '
  printf '%q ' "$@"
  printf '\n'
  env NO_COLOR=1 "$@"
}

# Runs a command whose failure must not stop the setup, such as the update of a plugin that is
# already installed: when the update fails, the installed version stays and keeps working.
run_or_warn() {
  local warning="$1"
  shift
  run_or_print "$@" || warn "$warning"
}

# LING_MARKETPLACE_SOURCE can name a local folder (CI does). Each AI coding tool keeps its own
# copy of a Git marketplace, and that copy stays old until the tool refreshes it.
marketplace_is_local_folder() {
  [[ -d "$MARKETPLACE_SOURCE" ]]
}

capture_no_color() {
  env NO_COLOR=1 "$@"
}

confirm_yes_no() {
  local prompt="$1"
  local answer
  if [[ ! -r /dev/tty || ! -w /dev/tty ]]; then
    return 2
  fi

  while true; do
    printf '%s [Y/n] ' "$prompt" > /dev/tty
    IFS= read -r answer < /dev/tty || return 2
    case "$answer" in
      ''|[Yy]|[Yy][Ee][Ss])
        return 0
        ;;
      [Nn]|[Nn][Oo])
        return 1
        ;;
      *)
        printf 'Please answer y or n.\n' > /dev/tty
        ;;
    esac
  done
}

# Adds one plugin to the space-separated list in the caller's `chosen`, once.
choose_plugin() {
  case "$chosen" in
    *" $1 "*) ;;
    *) chosen="$chosen$1 " ;;
  esac
}

# Accepts one name or a comma-separated list, such as tidy3d,photonforge. A later --plugin
# replaces an earlier one. Avoids expanding an empty array: macOS bash 3.2 rejects it under set -u.
set_plugin_selection() {
  local value="$1"
  local chosen=" "
  local item
  local -a items
  case "$value" in
    ''|,*|*,|*,,*)
      die "empty plugin name in plugin selection '$value'; expected all, ling-photon, tidy3d, photonforge, flexcompute-rf, flow360, or a comma-separated list such as tidy3d,photonforge"
      ;;
  esac
  IFS=',' read -r -a items <<<"$value"
  for item in "${items[@]}"; do
    item="${item#"${item%%[![:space:]]*}"}"
    item="${item%"${item##*[![:space:]]}"}"
    case "$item" in
      '')
        die "empty plugin name in plugin selection '$value'; expected all, ling-photon, tidy3d, photonforge, flexcompute-rf, flow360, or a comma-separated list such as tidy3d,photonforge"
        ;;
      all)
        choose_plugin ling-photon
        choose_plugin photonforge
        choose_plugin flexcompute-rf
        choose_plugin flow360
        ;;
      tidy3d|ling-photon)
        choose_plugin ling-photon
        ;;
      photonforge|flow360)
        choose_plugin "$item"
        ;;
      flexcompute-rf|flex-rf)
        choose_plugin flexcompute-rf
        ;;
      *)
        die "unknown plugin selection '$item'; expected all, ling-photon, tidy3d, photonforge, flexcompute-rf, flow360, or a comma-separated list such as tidy3d,photonforge"
        ;;
    esac
  done
  read -r -a SELECTED_PLUGINS <<<"$chosen"
}

parse_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --plugin)
        [[ $# -ge 2 ]] || die "--plugin requires a value"
        set_plugin_selection "$2"
        shift 2
        ;;
      --client)
        [[ $# -ge 2 ]] || die "--client requires a value"
        case "$2" in
          prompt|auto|codex|claude|copilot|cursor|opencode|none)
            CLIENT_MODE="$2"
            ;;
          *)
            die "unknown client '$2'; expected prompt, auto, codex, claude, copilot, cursor, opencode, or none"
            ;;
        esac
        shift 2
        ;;
      --install-uv)
        INSTALL_UV=1
        shift
        ;;
      -h|--help)
        usage
        exit 0
        ;;
      *)
        die "unknown option '$1'"
        ;;
    esac
  done
}

install_uv() {
  section "Installing uv"
  cat <<'EOF'
uv provides uvx, which runs Flexcompute MCP commands in isolated Python environments.
This step uses Astral's official standalone installer from:

  https://astral.sh/uv/install.sh
EOF

  if command -v curl >/dev/null 2>&1; then
    # Intentionally follow Astral's official installer rather than pinning a copy here.
    curl -LsSf https://astral.sh/uv/install.sh | sh
  elif command -v wget >/dev/null 2>&1; then
    # Intentionally follow Astral's official installer rather than pinning a copy here.
    wget -qO- https://astral.sh/uv/install.sh | sh
  else
    die "uvx is missing and neither curl nor wget is available to run the official uv installer"
  fi

  if [[ -n "${UV_INSTALL_DIR:-}" ]]; then
    export PATH="$UV_INSTALL_DIR:$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  else
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  fi
  hash -r
}

explain_uv_needed() {
  cat <<'EOF'
uvx is not on PATH yet.

Flexcompute uses uvx to start the MCP command required by each selected plugin
without adding Python packages to your simulation project. These commands give
your AI coding tool Flexcompute documentation search and fetch tools.
EOF
}

ensure_uvx() {
  section "Checking uvx"
  if command -v uvx >/dev/null 2>&1; then
    ok "uvx found at $(command -v uvx)"
    return
  fi

  explain_uv_needed

  if [[ "$INSTALL_UV" -eq 1 ]]; then
    install_uv
    command -v uvx >/dev/null 2>&1 || die "uv installer completed, but uvx is still not on PATH"
    ok "uvx found at $(command -v uvx)"
    return
  fi

  local install_answer
  if confirm_yes_no "Install uv now with Astral's official installer?"; then
    install_answer=0
  else
    install_answer=$?
  fi
  case "$install_answer" in
    0)
      install_uv
      command -v uvx >/dev/null 2>&1 || die "uv installer completed, but uvx is still not on PATH"
      ok "uvx found at $(command -v uvx)"
      return
      ;;
    1)
      cat <<'EOF'
No problem. Install uv later, then rerun this bootstrap:

  curl -LsSf https://astral.sh/uv/install.sh | sh
EOF
      exit 2
      ;;
    2)
      cat <<'EOF' >&2
This terminal is non-interactive, so the installer cannot ask before installing uv.

Run one of these commands instead:

  curl -LsSf https://astral.sh/uv/install.sh | sh
  curl -LsSf https://raw.githubusercontent.com/LingCompute/plugin-marketplace/main/install.sh | bash -s -- --install-uv
EOF
      exit 2
      ;;
  esac
}

print_intro() {
  section "LingCompute plugin setup"
  cat <<'EOF'
This installs LingCompute marketplace plugins for your AI coding tool: Tidy3D, PhotonForge,
Flex RF, and Flow360 by default, or the plugins that you choose with --plugin.
If uvx is missing, you will be asked before uv is installed.
EOF

  printf 'Plugins: %s\n' "${SELECTED_PLUGINS[*]}"
}

select_client_mode() {
  if [[ "$CLIENT_MODE" != "prompt" ]]; then
    return 0
  fi

  if [[ ! -r /dev/tty || ! -w /dev/tty ]]; then
    die "no interactive terminal available; pass --client auto, --client codex, --client claude, --client copilot, --client cursor, --client opencode, or --client none"
  fi

  section "Choose your AI coding tool"
  local choice
  local PS3="Install for: "
  select choice in \
    "Auto-detect installed tools" \
    "Codex" \
    "Claude Code" \
    "GitHub Copilot CLI" \
    "Cursor" \
    "OpenCode" \
    "Skip client setup"; do
    case "$REPLY" in
      1)
        CLIENT_MODE="auto"
        break
        ;;
      2)
        CLIENT_MODE="codex"
        break
        ;;
      3)
        CLIENT_MODE="claude"
        break
        ;;
      4)
        CLIENT_MODE="copilot"
        break
        ;;
      5)
        CLIENT_MODE="cursor"
        break
        ;;
      6)
        CLIENT_MODE="opencode"
        break
        ;;
      7)
        CLIENT_MODE="none"
        break
        ;;
      *)
        printf 'Please enter 1, 2, 3, 4, 5, 6, or 7.\n' > /dev/tty
        ;;
    esac
  done < /dev/tty
  if [[ "$CLIENT_MODE" == "prompt" ]]; then
    die "no selection made; pass --client auto, --client codex, --client claude, --client copilot, --client cursor, --client opencode, or --client none"
  fi
  ok "selected ${choice}"
}

plugin_selected() {
  local selected_plugin
  for selected_plugin in "${SELECTED_PLUGINS[@]}"; do
    if [[ "$selected_plugin" == "$1" ]]; then
      return 0
    fi
  done
  return 1
}

check_tidy3d_mcp() {
  section "Checking the Tidy3D MCP command"
  if help_output="$(capture_no_color uvx --from 'git+https://github.com/LingCompute/plugin-marketplace.git@5312ea81e3be2e4ea85db039867688212441819c#subdirectory=mcp' ling-photon-mcp --ling-prod --help 2>&1)"; then
    ok "ling-photon-mcp starts through uvx"
    return
  fi

  printf '%s\n' "$help_output" >&2
  die "ling-photon-mcp did not start through uvx"
}

# Keep these floors in step with plugins/photonforge/mcp/tidy3d-mcp.yaml and
# plugins/flexcompute-rf/mcp/tidy3d-mcp.yaml. One check with the highest selected floor covers both.
check_product_docs_mcp() {
  section "Checking the product documentation MCP command"
  local floor='0.16.5'
  if plugin_selected flexcompute-rf; then
    floor='0.16.11'
  fi
  if help_output="$(capture_no_color uvx --from "tidy3d-mcp>=${floor}" tidy3d-mcp --help 2>&1)"; then
    ok "tidy3d-mcp >=${floor} starts through uvx"
    return
  fi

  printf '%s\n' "$help_output" >&2
  die "tidy3d-mcp >=${floor} did not start through uvx"
}

# Keep these arguments in step with plugins/flow360/mcp/flow360.yaml.
check_flow360_mcp() {
  section "Checking the Flow360 MCP command"
  if help_output="$(capture_no_color uvx --from 'flow360-mcp>=0.1.0' flow360-mcp --help 2>&1)"; then
    ok "flow360-mcp starts through uvx"
  else
    printf '%s\n' "$help_output" >&2
    die "flow360-mcp did not start through uvx"
  fi

  # Without a key, flow360-mcp serves only a tool that tells the agent how to set one.
  if [[ -n "${FLOW360_APIKEY:-}" || -n "${SIMCLOUD_APIKEY:-}" ]] || grep -qs '^[[:space:]]*apikey[[:space:]]*=' "$HOME/.flow360/config.toml"; then
    ok "Flow360 API key found"
  else
    warn "no Flow360 API key found; the Flow360 MCP tools work after you run 'flow360 login' (or 'uvx flow360 login' without the Flow360 client)"
  fi
}

check_mcps() {
  if plugin_selected ling-photon; then
    check_tidy3d_mcp
  fi
  if plugin_selected photonforge || plugin_selected flexcompute-rf; then
    check_product_docs_mcp
  fi
  if plugin_selected flow360; then
    check_flow360_mcp
  fi
}

client_marketplace_installed() {
  local client="$1"
  local marketplaces
  marketplaces="$(capture_no_color "$client" plugin marketplace list 2>/dev/null)" || return 1
  grep -Eq "(^|[[:space:]])${MARKETPLACE_NAME}($|[[:space:]])" <<<"$marketplaces"
}

client_plugin_state() {
  local client="$1"
  local plugin="$2"
  local selector="${plugin}@${3:-$MARKETPLACE_NAME}"

  case "$client" in
    codex)
      local plugin_list
      plugin_list="$(capture_no_color codex plugin list 2>/dev/null)" || {
        printf 'missing\n'
        return 0
      }
      local line
      line="$(awk -v id="$selector" '$1 == id { print; exit }' <<<"$plugin_list")"
      local status
      status="$(sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' <<<"${line#"$selector"}")"
      local enabled_pattern='^\(installed,[[:space:]]*enabled\)$|^installed,[[:space:]]*enabled($|[[:space:]])'
      local installed_pattern='^\(installed([,)[:space:]]|$)|^installed([,[:space:]]|$)'
      if [[ "$status" =~ $enabled_pattern ]]; then
        printf 'enabled\n'
      elif [[ "$status" =~ $installed_pattern ]]; then
        printf 'installed\n'
      else
        printf 'missing\n'
      fi
      ;;
    claude)
      if ! command -v node >/dev/null 2>&1; then
        printf 'unknown\n'
        return 0
      fi
      local plugins_json
      plugins_json="$(capture_no_color claude plugin list --json 2>/dev/null)" || {
        printf 'missing\n'
        return 0
      }
      CLAUDE_PLUGIN_ID="$selector" node -e '
        const fs = require("fs");
        let plugins;
        try {
          plugins = JSON.parse(fs.readFileSync(0, "utf8"));
        } catch {
          process.exit(1);
        }
        const plugin = plugins.find((candidate) => candidate.id === process.env.CLAUDE_PLUGIN_ID);
        if (!plugin) {
          console.log("missing");
        } else if (plugin.enabled === true) {
          console.log("enabled");
        } else {
          console.log("installed");
        }
      ' <<<"$plugins_json" || printf 'missing\n'
      ;;
    copilot)
      local plugin_list
      plugin_list="$(capture_no_color copilot plugin list 2>/dev/null)" || {
        printf 'missing\n'
        return 0
      }
      if grep -Eq "(^|[[:space:]])${selector}([[:space:]]|\(|$)" <<<"$plugin_list"; then
        printf 'installed\n'
      else
        printf 'missing\n'
      fi
      ;;
    *)
      die "unknown client '$client'"
      ;;
  esac
}

install_codex() {
  if ! command -v codex >/dev/null 2>&1; then
    [[ "$CLIENT_MODE" == "codex" ]] && die "Codex CLI not found; install Codex or choose --client auto"
    return 0
  fi

  section "Configuring Codex"
  local MARKETPLACE_SOURCE="${LING_CODEX_MARKETPLACE_SOURCE:-$MARKETPLACE_SOURCE}"
  if plugin_selected ling-photon && [[ "$(client_plugin_state codex ling-photon lingcompute)" == enabled ]]; then
    die "Disable ling-photon@lingcompute before installing ling-photon@lingcompute-prod."
  fi

  if client_marketplace_installed codex; then
    ok "Codex marketplace '${MARKETPLACE_NAME}' is already configured"
    # The upgrade refreshes Codex's copy of the marketplace and updates the plugins installed from it.
    # Codex refuses it for a local folder: "not configured as a Git marketplace".
    if ! marketplace_is_local_folder; then
      run_or_warn "could not refresh the Codex marketplace '${MARKETPLACE_NAME}'; installed plugins keep their current versions. Run 'codex plugin marketplace upgrade ${MARKETPLACE_NAME}' later." \
        codex plugin marketplace upgrade "$MARKETPLACE_NAME"
    fi
  else
    run_or_print codex plugin marketplace add "$MARKETPLACE_SOURCE"
  fi

  for plugin in "${SELECTED_PLUGINS[@]}"; do
    case "$(client_plugin_state codex "$plugin")" in
      enabled)
        ok "Codex plugin ${plugin}@${MARKETPLACE_NAME} is already installed and enabled"
        continue
        ;;
      installed)
        die "Codex plugin ${plugin}@${MARKETPLACE_NAME} is installed but not enabled. Codex does not expose an enable command; remove and re-add this plugin manually, then rerun this installer."
        ;;
      missing)
        ;;
      *)
        die "could not determine Codex plugin state for ${plugin}@${MARKETPLACE_NAME}"
        ;;
    esac

    run_or_print codex plugin add "${plugin}@${MARKETPLACE_NAME}"
  done

  if plugin_selected ling-photon; then
    write_codex_autodesign_rules
  fi
}

# Recording an autodesign budget approves paid Tidy3D cloud jobs. The skill asks the user in the
# chat; this Codex rule makes Codex ask too, before the command runs. A plugin cannot ship Codex
# rules, so the installer writes them. They are the rules of the Tidy3D devbox image.
write_codex_autodesign_rules() {
  local rules_dir="${CODEX_HOME:-$HOME/.codex}/rules"
  local rules_file="${rules_dir}/flexcompute-autodesign.rules"
  printf '+ write %q\n' "$rules_file"
  mkdir -p "$rules_dir"
  cat > "$rules_file" <<'RULES'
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
RULES
  ok "Codex asks before an autodesign budget is recorded (${rules_file})"
}

# An installed plugin keeps its version until it is updated. The update installs the marketplace's
# newest version, or says that the plugin already has it. Claude Code loads it at its next start.
update_claude_plugin() {
  local selector="$1@${MARKETPLACE_NAME}"
  run_or_warn "could not update Claude plugin ${selector}; it keeps its current version. Run 'claude plugin update ${selector}' later." \
    claude plugin update "$selector"
}

install_claude() {
  if ! command -v claude >/dev/null 2>&1; then
    [[ "$CLIENT_MODE" == "claude" ]] && die "Claude Code CLI not found; install Claude Code or choose --client auto"
    return 0
  fi
  section "Configuring Claude Code"

  if client_marketplace_installed claude; then
    ok "Claude marketplace '${MARKETPLACE_NAME}' is already configured"
    # Claude Code does not refresh this marketplace by itself. Without the refresh, the plugin updates
    # below find no newer version.
    run_or_warn "could not refresh the Claude marketplace '${MARKETPLACE_NAME}'; installed plugins keep their current versions. Run 'claude plugin marketplace update ${MARKETPLACE_NAME}' later." \
      claude plugin marketplace update "$MARKETPLACE_NAME"
  else
    run_or_print claude plugin marketplace add "$MARKETPLACE_SOURCE"
  fi

  if ! command -v node >/dev/null 2>&1; then
    warn "node is not available to inspect Claude plugin state; installing selected Claude plugins without a state precheck"
    for plugin in "${SELECTED_PLUGINS[@]}"; do
      run_or_print claude plugin install "${plugin}@${MARKETPLACE_NAME}"
      # For a plugin that was already installed, the install changes nothing; the update does.
      update_claude_plugin "$plugin"
    done
    return 0
  fi

  for plugin in "${SELECTED_PLUGINS[@]}"; do
    case "$(client_plugin_state claude "$plugin")" in
      enabled)
        ok "Claude plugin ${plugin}@${MARKETPLACE_NAME} is already installed and enabled"
        update_claude_plugin "$plugin"
        ;;
      installed)
        warn "Claude plugin ${plugin}@${MARKETPLACE_NAME} is installed but disabled; enabling"
        run_or_print claude plugin enable "${plugin}@${MARKETPLACE_NAME}"
        update_claude_plugin "$plugin"
        ;;
      missing)
        run_or_print claude plugin install "${plugin}@${MARKETPLACE_NAME}"
        ;;
      *)
        die "could not determine Claude plugin state for ${plugin}@${MARKETPLACE_NAME}"
        ;;
    esac
  done
}

# GitHub Copilot CLI prints its version on the first line: "GitHub Copilot CLI 1.0.116." (1.0 and newer) or
# "0.0.394" (older). Other programs are named copilot too. VS Code and its Copilot Chat extension can put a
# launcher on PATH that only offers to install GitHub Copilot CLI and prints no version; it can wait for a y/N
# answer, so it gets no input here. AWS Copilot CLI prints "copilot version: v1.34.0".
copilot_cli_works() {
  local version_output
  local version_pattern='^(GitHub Copilot CLI )?[0-9]+\.[0-9]+\.[0-9]+'
  version_output="$(capture_no_color copilot --version </dev/null 2>/dev/null)" || return 1
  [[ "${version_output%%$'\n'*}" =~ $version_pattern ]]
}

install_copilot() {
  local copilot_path
  copilot_path="$(command -v copilot 2>/dev/null)" || copilot_path=""
  if [[ -z "$copilot_path" ]]; then
    [[ "$CLIENT_MODE" == "copilot" ]] && die "GitHub Copilot CLI not found; install GitHub Copilot CLI or choose --client auto"
    return 0
  fi
  if ! copilot_cli_works; then
    local not_cli="${copilot_path} is not GitHub Copilot CLI: 'copilot --version' printed no GitHub Copilot CLI version"
    [[ "$CLIENT_MODE" == "copilot" ]] && die "${not_cli}. Install GitHub Copilot CLI or choose --client auto"
    ok "GitHub Copilot CLI skipped: ${not_cli}"
    return 0
  fi

  section "Configuring GitHub Copilot CLI"

  if client_marketplace_installed copilot; then
    ok "Copilot marketplace '${MARKETPLACE_NAME}' is already configured"
    # Refreshes Copilot's catalog of the marketplace, the list of plugins it offers. The plugin updates
    # below read each plugin's source themselves.
    run_or_warn "could not refresh the Copilot marketplace '${MARKETPLACE_NAME}'. Run 'copilot plugin marketplace update ${MARKETPLACE_NAME}' later." \
      copilot plugin marketplace update "$MARKETPLACE_NAME"
  else
    run_or_print copilot plugin marketplace add "$MARKETPLACE_SOURCE"
  fi

  for plugin in "${SELECTED_PLUGINS[@]}"; do
    case "$(client_plugin_state copilot "$plugin")" in
      installed|enabled)
        ok "Copilot plugin ${plugin}@${MARKETPLACE_NAME} is already installed"
        run_or_warn "could not update Copilot plugin ${plugin}@${MARKETPLACE_NAME}; it keeps its current version. Run 'copilot plugin update ${plugin}@${MARKETPLACE_NAME}' later." \
          copilot plugin update "${plugin}@${MARKETPLACE_NAME}"
        ;;
      missing)
        run_or_print copilot plugin install "${plugin}@${MARKETPLACE_NAME}"
        ;;
      *)
        die "could not determine Copilot plugin state for ${plugin}@${MARKETPLACE_NAME}"
        ;;
    esac
  done
}

cursor_add_plugin_source() {
  case "$MARKETPLACE_SOURCE" in
    *://*|*@*:*|[A-Za-z]:/*|/*|./*|../*)
      printf '%s\n' "$MARKETPLACE_SOURCE"
      ;;
    */*/*)
      printf '%s\n' "$MARKETPLACE_SOURCE"
      ;;
    */*)
      printf 'https://github.com/%s\n' "$MARKETPLACE_SOURCE"
      ;;
    *)
      printf '%s\n' "$MARKETPLACE_SOURCE"
      ;;
  esac
}

# The installer only prints Cursor's /add-plugin command, so in auto mode it looks for signs of Cursor and runs
# nothing: in WSL, the cursor command of Windows Cursor downloads Cursor's WSL server before it answers.
# ~/.cursor holds the settings of the Cursor editor and of the Cursor CLI (cursor-agent); ~/.cursor-server is
# the server that a Cursor window uses on a WSL or remote machine.
cursor_found() {
  command -v cursor >/dev/null 2>&1 || command -v cursor-agent >/dev/null 2>&1 \
    || [[ -d "$HOME/.cursor" || -d "$HOME/.cursor-server" ]]
}

install_cursor() {
  section "Configuring Cursor"
  local source
  source="$(cursor_add_plugin_source)"
  cat <<EOF
Cursor installs plugins from inside Cursor Agent chat. Open Cursor and run:

  /add-plugin ${source}

Then select or enable these plugins when Cursor prompts: ${SELECTED_PLUGINS[*]}.
EOF
}

# OpenCode 2.x prints "opencode v2.4.5" on the first line of `opencode --version`.
# Older 1.x installs print bare semver (e.g. "1.3.9") and do not support V2 native plugins.
# OpenCode 2.0.x used Skill.Info.fields.location instead of Skill.Info.fields.path, and 3.x is
# unproven, so require OpenCode 2.1 or newer within 2.x.
OPENCODE_VERSION_ERROR=""
opencode_v2_works() {
  local opencode_path="$1"
  local version_output first_line major minor
  local v2_pattern='^opencode[[:space:]]+v?([0-9]+)\.([0-9]+)\.[0-9]+([-.+][0-9A-Za-z.-]+)?[[:space:]]*$'
  local v1_pattern='^v?[01]\.[0-9]+\.[0-9]+([-.+][0-9A-Za-z.-]+)?[[:space:]]*$'
  OPENCODE_VERSION_ERROR=""
  if ! version_output="$(capture_no_color opencode --version </dev/null 2>/dev/null)"; then
    OPENCODE_VERSION_ERROR="${opencode_path} is not OpenCode 2.x: 'opencode --version' failed"
    return 1
  fi
  first_line="${version_output%%$'\n'*}"
  first_line="${first_line%$'\r'}"
  if [[ "$first_line" =~ $v2_pattern ]]; then
    major=$((10#${BASH_REMATCH[1]}))
    minor=$((10#${BASH_REMATCH[2]}))
    if (( major != 2 || minor < 1 )); then
      OPENCODE_VERSION_ERROR="${opencode_path} is OpenCode ${first_line}; OpenCode 2.1 or newer (2.x) is required"
      return 1
    fi
    return 0
  fi
  if [[ "$first_line" =~ $v1_pattern ]]; then
    OPENCODE_VERSION_ERROR="${opencode_path} is OpenCode ${first_line}; OpenCode 2.1 or newer (2.x) is required"
    return 1
  fi
  OPENCODE_VERSION_ERROR="${opencode_path} is not OpenCode 2.x: 'opencode --version' printed no OpenCode version"
  return 1
}

opencode_percent_encode_path() {
  local encoded="$1"
  encoded="${encoded//\%/%25}"
  encoded="${encoded//#/%23}"
  encoded="${encoded//\?/%3F}"
  printf '%s\n' "$encoded"
}

opencode_plugin_spec() {
  local plugin="$1"
  if [[ "$plugin" == ling-photon ]]; then plugin=tidy3d; fi
  local source="$MARKETPLACE_SOURCE"
  local base abs_path normalized

  case "$source" in
    github:*|git+*|git://*|*@*:*)
      base="$source"
      ;;
    https://*|http://*|ssh://*|file://*)
      base="git+${source}"
      ;;
    /*|./*|../*)
      abs_path="$source"
      if [[ -d "$source" ]]; then
        abs_path="$(cd "$source" && pwd)"
      fi
      abs_path="${abs_path%/}"
      abs_path="$(opencode_percent_encode_path "$abs_path")"
      base="git+file://${abs_path}"
      ;;
    [A-Za-z]:/*|[A-Za-z]:\\*)
      normalized="${source//\\//}"
      normalized="${normalized%/}"
      normalized="$(opencode_percent_encode_path "$normalized")"
      base="git+file:///${normalized}"
      ;;
    */*/*)
      if [[ -d "$source" ]]; then
        abs_path="$(cd "$source" && pwd)"
        abs_path="${abs_path%/}"
        abs_path="$(opencode_percent_encode_path "$abs_path")"
        base="git+file://${abs_path}"
      else
        base="$source"
      fi
      ;;
    */*)
      base="github:${source}"
      ;;
    *)
      base="$source"
      ;;
  esac

  if [[ "$base" == *"#"* ]]; then
    printf '%s::path:opencode/%s\n' "$base" "$plugin"
  else
    printf '%s#main::path:opencode/%s\n' "$base" "$plugin"
  fi
}

install_opencode() {
  local opencode_path
  opencode_path="$(command -v opencode 2>/dev/null)" || opencode_path=""
  if [[ -z "$opencode_path" ]]; then
    [[ "$CLIENT_MODE" == "opencode" ]] && die "OpenCode CLI not found; install OpenCode 2.1 or newer (2.x) or choose --client auto"
    return 0
  fi
  if ! opencode_v2_works "$opencode_path"; then
    [[ "$CLIENT_MODE" == "opencode" ]] && die "${OPENCODE_VERSION_ERROR}. Install OpenCode 2.1 or newer (2.x) or choose --client auto"
    ok "OpenCode skipped: ${OPENCODE_VERSION_ERROR}"
    return 0
  fi
  if [[ "$MARKETPLACE_SOURCE" == *"::path:"* ]]; then
    die "LING_MARKETPLACE_SOURCE must name a marketplace repository, not a '::path:' plugin subpath: ${MARKETPLACE_SOURCE}"
  fi

  section "Configuring OpenCode"
  local plugin spec
  for plugin in "${SELECTED_PLUGINS[@]}"; do
    spec="$(opencode_plugin_spec "$plugin")"
    run_or_print opencode plugin add "$spec"
  done
}

configure_clients() {
  section "Configuring AI coding tools"
  case "$CLIENT_MODE" in
    none)
      ok "client installation skipped"
      ;;
    codex)
      install_codex
      ;;
    claude)
      install_claude
      ;;
    copilot)
      install_copilot
      ;;
    cursor)
      install_cursor
      ;;
    opencode)
      install_opencode
      ;;
    auto)
      install_codex
      install_claude
      install_copilot
      install_opencode
      if cursor_found; then
        install_cursor
      fi
      ;;
  esac
}

print_reload_guidance() {
  section "Restart or reload"
  cat <<'EOF'
Restart your AI coding tool after installation so it reloads plugin and MCP configuration.

Claude Code can also reload in-session with:

  /reload-plugins

Codex users can run /plugins in a new session to confirm the installed plugins.

Cursor users can rerun /add-plugin in Agent chat after updates.

OpenCode users can run opencode reload (or restart OpenCode) and opencode plugin list to confirm installed plugins.
EOF
}

main() {
  parse_args "$@"

  print_intro

  ensure_uvx
  check_mcps
  select_client_mode
  configure_clients
  print_reload_guidance

  section "Complete"
  ok "LingCompute bootstrap finished"
}

main "$@"
