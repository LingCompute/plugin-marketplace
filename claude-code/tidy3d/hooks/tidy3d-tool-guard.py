#!/usr/bin/env python3
"""PreToolUse guard: a Tidy3D MCP tool name typed into Bash is redirected to the real tool, and
recording an autodesign budget waits for the user's confirmation.

Smaller models occasionally read a deferred-tool lookup that returns no text as "the tool does not
exist", then run the tool name as a shell command or import a client module that was never shipped.
Exit code 2 blocks the command and hands the model the correction as tool feedback; anything else
passes through untouched.

Deliberately conservative about *where* it matches. Blocking a command the model was allowed to run
is worse than missing one it was not: a mention inside a comment, a grep pattern, an echoed string
or a heredoc body is discussion, not execution, so only an execution or import position counts.

Recording an autodesign budget (`orchestrate.py approve-budget`) approves paid cloud jobs. The skill
asks the user in the chat first; this guard also asks Claude Code to confirm the command, so a
skipped chat question cannot approve a budget. Here the opposite trade-off holds: a confirmation
the user did not need costs one click, a missed one costs FlexCredits, so the whole command is read,
quotes included.

Cursor runs the same script as a `beforeShellExecution` hook. Its input names that event and
carries the shell command at the top level, and its answer is a flat `permission` object. Cursor
enforces "ask" there, but not in `preToolUse`, so the Claude Code answer above would not protect a
Cursor user. Only the budget question applies to Cursor: the tool-name correction describes Claude
Code's ToolSearch flow. Cursor's matcher already limits the hook to commands that mention
`approve-budget`, and the hook answers "ask" for every one of them, never "allow": other spellings
still record a budget (a renamed copy of the script, the script run through `python -c`), and
Cursor's documentation does not say whether "allow" also skips the user's own approval.

Kept to syntax an old interpreter accepts. The installer guarantees `uv`, not a particular Python,
and a guard that fails to start silently removes the safeguard on every Bash call.
"""
import json
import re
import sys
from typing import Optional

# The tool name as the model would type it, keeping whichever server prefix it used: a
# marketplace-installed plugin exposes `mcp__plugin_tidy3d_tidy3d__*`, and correcting that to
# `mcp__tidy3d__*` would name a tool the session does not have.
QUALIFIED_TOOL = re.compile(r"mcp__(?:plugin_tidy3d_)?tidy3d__[a-z_]+")
# A command position: the start of a line, or straight after a shell separator.
COMMAND_POSITION = re.compile(r"(?:^|[;&|(`]|\$\()\s*(" + QUALIFIED_TOOL.pattern + r")\b")
FAKE_CLIENT_IMPORT = re.compile(
    r"(?:^|[;&|(`]|\$\(|\bimport\s+|\bfrom\s+)\s*tidy3d_mcp_client\b"
)
FAKE_HELPER_CALL = re.compile(r"(?:^|[;&|(`=]|\$\()\s*call_mcp_tool\s*\(")

BUDGET_APPROVAL = re.compile(r"orchestrate\.py['\"]?\s+['\"]?approve-budget\b")
BUDGET_RUN_ID = re.compile(r"--run-id(?:=|\s+)['\"]?([^\s'\"]+)")
BUDGET_TOTAL = re.compile(r"--confirm-total-cloud-jobs(?:=|\s+)['\"]?(\d+)")
# The `hook_event_name` Cursor sends to a shell hook; Claude Code sends "PreToolUse".
CURSOR_SHELL_EVENT = "beforeShellExecution"

HEREDOC_START = re.compile(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?")
PYTHON_INLINE_CODE = re.compile(
    r"(?:^|[;&|]\s*)(?:python(?:3(?:\.\d+)?)?|py)\s+-c\s+(['\"])(.*?)\1"
)


def executable_text(command: str) -> str:
    """Drop the parts of a command that are quoted prose rather than something to run.

    Removes heredoc bodies, trailing comments, and quoted arguments such as grep patterns. Inline
    Python passed to `python -c` is retained because that quoted text is executed. This is not a
    shell parser -- it only has to stop the guard firing on text the model was reading or writing
    about rather than executing.
    """
    lines = []
    inline_python = []
    pending_terminator = None
    for raw_line in command.splitlines():
        if pending_terminator is not None:
            if raw_line.strip() == pending_terminator:
                pending_terminator = None
            continue
        heredoc = HEREDOC_START.search(raw_line)
        if heredoc:
            pending_terminator = heredoc.group(1)
        inline_python.extend(match.group(2) for match in PYTHON_INLINE_CODE.finditer(raw_line))
        characters = list(raw_line)
        quote = None
        for index, character in enumerate(raw_line):
            if quote:
                characters[index] = " "
                if character == quote:
                    quote = None
            elif character in "'\"":
                quote = character
                characters[index] = " "
            elif character == "#" and (index == 0 or raw_line[index - 1].isspace()):
                characters[index:] = " " * (len(characters) - index)
                break
        lines.append("".join(characters))
    return "\n".join([*lines, *inline_python])


def verdict(command: str) -> Optional[str]:
    """Return the correction for a command that misuses a Tidy3D tool, or None to allow it."""
    text = executable_text(command)
    named = COMMAND_POSITION.search(text)
    if named:
        qualified = named.group(1)
        name = qualified.rsplit("__", 1)[1]
        return (
            "Stop: `{0}` is not a shell command; it is one of your own tools. Call the tool named "
            "{0} directly, passing its arguments as the tool input. If it is not loaded yet, call "
            "ToolSearch with query `select:{0}`; a reply with no text means the tool is now "
            "loaded, so call it on your next step. (The tool is {1} on this install.)"
        ).format(qualified, name)
    if FAKE_CLIENT_IMPORT.search(text) or FAKE_HELPER_CALL.search(text):
        return (
            "Stop: there is no Tidy3D MCP client module or `call_mcp_tool` helper to import; the "
            "Tidy3D capabilities are your own tools. Call the tool directly, passing its arguments "
            "as the tool input. If none are loaded, call ToolSearch with query `tidy3d viewer` and "
            "use the fully qualified name it returns; a reply with no text means the tools are now "
            "loaded, so call one on your next step."
        )
    return None


def budget_confirmation(command: str) -> Optional[str]:
    """Return the reason to show when a command records an autodesign budget, or None."""
    if not BUDGET_APPROVAL.search(command):
        return None
    run_id = BUDGET_RUN_ID.search(command)
    total = BUDGET_TOTAL.search(command)
    budget = "the cloud budget"
    if run_id:
        budget += " of autodesign run {0}".format(run_id.group(1))
    if total:
        budget += ": up to {0} cloud jobs".format(total.group(1))
    return (
        "Tidy3D: this records {0}, which approves paid Tidy3D cloud jobs. Allow it only if you "
        "agreed to these numbers in the chat."
    ).format(budget)


def cursor_shell_decision(command: str) -> dict:
    """Return Cursor's `beforeShellExecution` answer: always "ask", naming the budget if it can."""
    reason = budget_confirmation(command)
    if reason is None:
        reason = (
            "Tidy3D: this command may record an autodesign budget, which approves paid Tidy3D "
            "cloud jobs. Allow it only if it records no budget, or if you agreed to the budget "
            "in the chat."
        )
    return {
        "permission": "ask",
        "user_message": reason,
        "agent_message": (
            "Recording an autodesign budget needs the user's confirmation in Cursor. If this "
            "command did not run, stop and ask the user; never record the budget another way."
        ),
    }


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if isinstance(payload, dict) and payload.get("hook_event_name") == CURSOR_SHELL_EVENT:
        command = payload.get("command", "")
        command = command if isinstance(command, str) else ""
        sys.stdout.write(json.dumps(cursor_shell_decision(command)) + "\n")
        return 0
    command = (payload.get("tool_input") or {}).get("command", "")
    command = command if isinstance(command, str) else ""
    message = verdict(command)
    if message is not None:
        sys.stderr.write(message + "\n")
        return 2
    reason = budget_confirmation(command)
    if reason is not None:
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
        sys.stdout.write(json.dumps({"hookSpecificOutput": decision}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
