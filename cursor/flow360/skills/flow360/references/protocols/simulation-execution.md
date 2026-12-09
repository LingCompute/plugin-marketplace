# Cloud Execution Protocol

> **Scope.** Follow this protocol only for the calls listed below. Reading resources, building or validating parameters locally, editing code, and `draft_only=True` validation do not need it.

## Calls That Need the Gate

Any call that creates, runs, changes, or deletes a cloud resource needs user consent, including:

- Uploads:
  - `Project.from_geometry(...)`, `Project.from_surface_mesh(...)`, `Project.from_volume_mesh(...)`, which create a project
  - `project.import_geometry(...)`, `project.import_surface_mesh(...)`, which add files such as sample surfaces to an existing project
- Meshing and solving:
  - `project.generate_surface_mesh(...)`
  - `project.generate_volume_mesh(...)`
  - `project.run_case(...)`, including a fork with `fork_from`
- Changes to existing resources (see the last section):
  - `rename()`
  - `delete()`
  - `Case.stop()`
- `flow360` CLI subcommands:
  - `create`, `run`, `rename`, `move`, `delete`, `stop`
- Wrappers or scripts around any of these.

The same meshing or solving call with `draft_only=True` needs no consent: it validates on the server and runs nothing. Loading an existing resource (`from_cloud`), reading its status or logs, and downloading its files are read-only.

## Steps

1. **Identify the exact operation.** Name the project, the root asset, the stages that will run, and the setup they use. A mesh or case request runs every missing earlier stage.
2. **Validate.** Pass `draft_only=True` to the same call. It validates the setup on the server, prints the draft's Workbench link, and returns the draft without running anything. Fix validation errors and validate again as often as needed.
3. **Billing method.** Before the first billable run in a session, ask whether the account has Virtual GPU access as well as FlexCredits. If it does, ask which one this run uses, set `billing_method` explicitly, and set `priority` only if the user gives one (Virtual GPU runs only). If it does not, or the user does not know, leave `billing_method` unset. The client refuses Virtual GPU on an account without it before anything is billed.
4. **Ask for consent with this summary,** and nothing longer:
   - Operation: the call, and the project or resource it acts on
   - Stages that will run
   - Mesher, and the billing method if one is set
   - Validation warnings, or "none"
   - Draft link

   The client has no cost-estimate method; do not invent one.
5. **Run only after consent.** A clear request to run that exact operation is consent; otherwise wait for an explicit answer. Approval covers only that operation; a later stage needs a new approval. A planning, review, or diagnosis request is not consent to submit, retry, stop, or delete.
6. **Record the result.** Treat the returned resource as the authoritative record. Report its ID and the link the client prints, and keep the project, mesh, and case IDs in the user's working file next to the submission code, so a later session can reload them with `from_cloud`.

## Checking Progress

Meshing and solving calls return immediately by default (`run_async=True`). Do not block on them. Check progress with `flow360 case state`, `flow360 surface-mesh state`, or `flow360 volume-mesh state`, and read recent log lines with `flow360 logs` and `--tail`. Wait (the resource's `wait()` or `flow360 wait`) only when the next approved step needs the result, and always with a short timeout. On timeout, report the current state and stop; do not loop or resubmit.

## Uncertain Submissions

If a submission errors or times out without confirming a resource, check the project before anything else: refresh it with `project.refresh_project_tree()` and list its resources with `get_case_ids()`, `get_surface_mesh_ids()`, or `get_volume_mesh_ids()`, or run `flow360 project tree` with the project ID. Read the resource's log with `flow360 logs`. Never resubmit to find out whether the first attempt worked; a duplicate run is billed again.

## Changes to Existing Resources

Renames are not billed but change resources other people may rely on, so confirm them like any other change. A stopped case finishes as `completed` before its requested end, and stopping re-creates its draft in the project, so verify the time window and outputs before analyzing it.
