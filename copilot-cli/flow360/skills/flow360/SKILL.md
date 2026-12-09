---
name: flow360
description: "Default skill for Flow360, the Flexcompute cloud CFD solver, used through its Python client. Use when learning Flow360 APIs or concepts, building or reviewing a case from geometry or an existing mesh, meshing, setting boundary conditions and solver models, or submitting or inspecting cloud resources."
---

# Prerequisites and setup

By default you **MUST** have the Flow360 client available before answering, because answers are verified against it.
Skip the installation **only** when both of these hold:
- the question is simple and one documentation page answers it directly, and you cite that page;
- your answer contains no code, no API names or parameters, and no setup steps.

Everything else **REQUIRES** the client: any code snippet, any API, parameter or unit detail, any case setup, and any longer answer. When in doubt, install.

1. Check with `flow360 version`. If the user's work folder has a Python virtual environment, activate it and check again.
2. If the client is not found, ask the user before installing it, then install it in a virtual environment in your temporary workspace. Prefer `uv`: `uv venv <path>`, then `uv pip install --python <path> flow360`. Without `uv`, use `python -m venv <path>` and that environment's `pip install flow360`. Installation can take a minute; wait for it to finish before continuing.
3. Only if installation fails or the user declines it, say so explicitly in your answer, and still give your best answer from the documentation for release 25.12.
4. Server validation and every cloud call need the user's Flow360 API key, which the client reads from `FLOW360_APIKEY` or `~/.flow360/config.toml`. If a call fails because the key is missing, ask the user to run `flow360 login` (or `flow360 configure`) in their own terminal. Never ask for the key, and never read, print, or paste it in the chat.


# Mode Selection

Identify the mode that fits the request before acting.

| Mode | When to use | What to do |
|---|---|---|
| **Learn** | The user wants to understand an API, a concept, or a workflow | Verify version-sensitive details, then answer with the smallest supported example. |
| **Build** | The user wants a new case or a change to an existing one, from geometry or a mesh | Read `references/workflow-build.md` before acting. |

# Resources

- `references/docs-web.md`: the documentation website and how to search it; read it only when the MCP server cannot be used (see Documentation Lookup).
- `references/workflow-build.md`: the Build steps: triage, case definition, project start, entities and boundary conditions, models with time stepping and spacings, staged meshing and validation.
- `references/protocols/simulation-execution.md`: read before any call it lists (uploads, meshing, solving, changes to existing resources); not needed for reading, local construction, or `draft_only` validation.

---

# Core Rules

These apply in every mode.

## Rule Priority

Non-Negotiables > user intent > the installed Flow360 client and its documentation > this skill > other sources.

This skill is written for Flow360 release 25.12. Check the installed client with `flow360 version`; if it is a different release, tell the user, because parts of this skill may not apply. The installed client and the documentation for its release are the authoritative sources and override this skill (maintainer: the Flexcompute Flow360 Application Engineering team).

## Documentation Lookup

Look up the documentation with the `flow360` MCP server:

1. Search with `search_flexcompute_docs`, with `package` set to `flow360`; pass several phrasings at once as a list.
2. Read the best matches in full with `fetch_flexcompute_doc`.
3. Check the release in each result's URL against the installed client.

The documentation explains how a setup works and how the software behaves. Examples come in three fidelity tiers:

1. **Snippets and quick starts** (`grab_and_go_snippets/`, `quick_start/`) show only how a workflow's calls fit together.
2. **The example library** (`example_library/`) runs working cases across many capabilities, but is not set up for accuracy.
3. **Validated cases** at `https://www.flexcompute.com/flow360/validation` are compared with experiment or reference data. Use a similar case's notebook (**Download notebook**) as the starting point for settings, checking its calls against the installed client. The docs search does not cover them; open the page directly.

Search before you conclude that the documentation does not cover something. If the MCP server cannot be installed or is not connected, or it does not serve the installed release, read `references/docs-web.md` and use the website instead.

## Non-Negotiables

- **Never change cloud resources without the user's consent.** That means any call that creates, runs, changes, or deletes a cloud resource. Follow `references/protocols/simulation-execution.md`, which lists these calls, before any of them.
- **Never rely on memory for API signatures.** Verify model names, fields, units, and methods against the installed client or current documentation, and do not import schema internals to create objects the public API does not expose.
- **Never invent case-defining inputs.** Ask for missing geometry, dimensions, boundary conditions, reference quantities, or operating conditions.
- **Never infer a patch's physical role from its name or bounding box alone.** Ask, or gather evidence, before assigning, excluding, deleting, or force-integrating an ambiguous patch.
- **Always read code and configuration before changing them.** Preserve unrelated work.
- **Keep units explicit** and construct models inside the appropriate Flow360 unit system.
- **Treat geometry validation, surface meshing, volume meshing, and solving as separate gates.**
- **Validate every piece of code you produce, as far as the available tools allow, before handing it over.** Use every check you can run: construct the objects so pydantic validates fields and types, run the client's validation, and validate on the server with `draft_only=True` when the project exists (no consent needed; see `references/protocols/simulation-execution.md`). Constructing `SimulationParams` checks field types, not what each stage requires, so say in your answer how the code was validated and which checks could not be run. Never call code verified or validated when it was only written.
- **Never present what you could not confirm.** If neither the documentation for the installed release nor the client code shows a feature, parameter, UI control or value, treat it as **absent**:
  - do not guess where it might be (a UI screen, dialog, menu, method or attribute), even with a hedge; 
  - you may add a workaround you derived yourself only if it rests on a documented rule you cite and you label it as your own reasoning.
- **Provide explicit sources of information.** Whenever you answer a question provide evidence on which your answer is based. Reliable sources include: *Python API code*, *Product documentation*.

## When Unsure

Follow these steps whenever the request, the client, or the documentation does not match this skill, or the answer is not clear from them.

1. Check the documentation for the installed release, then the installed client (signatures, docstrings, validation messages).
2. Test a setup with local construction or `draft_only` validation, never by submitting to see what happens.
3. If the answer is still unknown, stop and ask the user one focused question, saying what was checked and what remains unknown. Do not guess and carry on.
4. If the client does not support what the user wants, say which release was checked and offer the closest supported alternative.

## Working Practice

- Keep the code the user will keep in the script or notebook they choose. If they name none, create one script in the current folder, named after the case, and say so. Write every setting directly in that file, not in intermediate files such as a JSON or YAML config the script loads. Keep agent checks in temporary scratch, and do not run a whole script to test it when it can upload or submit.
- Call the Flow360 method that directly matches the requested stage. Do not add a dispatcher or wrapper unless the user needs a reusable multi-stage tool.
- Report what is verified, what is inferred, and what remains unknown. The information about a product must never be guessed, it ALWAYS has to have a source that backs it up. Do not turn aggregate counts or screenshots into unsupported quality claims.
- Before you send the answer, check each factual claim (feature, parameter, UI location, number) against a source you opened in this session. Remove any claim you cannot match to a source, do not mention it; do not keep it with a hedge.
