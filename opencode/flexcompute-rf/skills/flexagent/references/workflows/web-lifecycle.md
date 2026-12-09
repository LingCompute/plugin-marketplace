# Shared web task lifecycle

Read only for cloud submission, cost, status, recovery, or download. Inputs: locally checked model(s), destination paths, task names, requested execution scope and budget. Model inspection alone does not authorize upload or execution.

## Choose the execution pattern

| Need | Pattern |
| --- | --- |
| One approved blocking job | `web.run(model, task_name=..., path=...)` |
| Approved batch with retained labels | `web.run(models, task_name=..., path=...)`; use sweep |
| Agent-driven, long-running, resumable job | Single-object upload, persist identity, estimate, start, poll, load |

Use `import flexcompute.rf.web as web`. Solver credentials and documentation-MCP credentials are distinct; for configuration problems read migration/setup distinctions, inspect supported CLI help, and never print keys.

Before remote execution, state the task type (TCM, standalone mode, base FDTD or sweep), model count, and required port/mode subcalculations so the user can understand what the approved scope covers.

The following remote operations are not local validation code. Execute each only when its corresponding scope is authorized:

```python
task_id = web.upload(model, task_name=task_name)
# Persist task_id with the exact model/parameters before continuing.
estimated_cost = web.estimate_cost(task_id)
```

Upload creates a remote task but does not start the solve. The estimate needs a task ID; requesting an estimate can therefore require permission to upload the model. Check cost against the user's approved plan before starting:

```python
web.start(task_id)
info = web.get_info(task_id)
# After confirmed successful completion:
data = web.load(task_id, path=result_path)
```

`start` is nonblocking. Queueing can take seconds to hours; choose a bounded polling interval/window and report a meaningful state change or required action. For a requested long-term monitor, use the host's supported scheduling mechanism. Use `web.abort(task_id)` only when cancellation is requested/covered; inspect the resulting task state.

## Recovery and completion

Keep the task ID, stable case label, original parameters/model identity, SDK versions, state, cost estimate and result path in a local record. On interruption, query that task before submitting another. Do not restart a queued/running task merely because the client disconnected. If an ID was lost, inspect `web.get_tasks()` or the workspace and verify model identity before reusing one.

Distinguish failure, missing output and successful completion. Retry only the affected operation within an authorized bounded retry/budget policy; preserve errors and original IDs. `web.real_cost` reports actual cost after completion; early shutoff can make it lower than the estimate.

Done when every requested task has a known state and verified result identity, or a reported actionable failure/continuation point. Interpret physical outputs using results validation.

Source: [Web workflow](https://docs.flexcompute.com/rf/v0.2.0.dev1/user_guide/web_workflow/).
