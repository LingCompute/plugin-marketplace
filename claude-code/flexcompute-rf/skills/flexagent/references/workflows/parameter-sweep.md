# Parameter sweep

Read for a fixed set of parameter values. Inputs: parameter domains/units, a model-building function, frequency and output policy, accuracy checks, case budget, execution/retry authorization and result destinations. Adaptive optimization is deferred until a validated Notebook is available.

## Construct and check locally

Start from an accepted TCM or mode-analysis model. `build_model(width, gap)` below is the user's parameterized constructor: it must rebuild every dependent geometry, port, monitor, grid and boundary choice. It is not a bundled helper or an invitation to mutate shared objects.

```python
widths = [200, 300]
gaps = [100, 150]
models, parameters = {}, {}
for i, width in enumerate(widths):
    for j, gap in enumerate(gaps):
        label = f"w{i:02d}_g{j:02d}"
        parameters[label] = {"width": width, "gap": gap}
        models[label] = build_model(width, gap)
assert len(models) == len(widths) * len(gaps)
```

Store the original values with each stable label; rounded display strings alone can collide. Preserve input ordering/version when resuming. Validate every member's geometry, port contacts, mesh, monitor ownership and frequency assumptions; inspect representative extremes and any topology-changing member. A larger gap can move conductors or terminal labels, not merely shift a response curve.

## Execute and recover

Use the shared web lifecycle. For a blocking authorized batch, `web.run(models, task_name=..., path=...)` preserves the input container labels in returned data. The verified wrapper also supports nested dictionaries, lists and tuples and reconstructs their shape; use a labeled dictionary for a simple parameter sweep. Count submitted cases and required port/mode subcalculations when setting the cost scope; local construction does not establish a price.

For explicit nonblocking recovery, `web.upload` takes one model at a time, not the whole batch dictionary. Record each label, exact parameters/model identity, task ID, SDK version, state, error and result path before starting it. Persist records safely; a simple local JSON record is sufficient. Re-query existing IDs after interruption, retain successful results, and retry only failed/missing operations under a bounded policy. Changed parameters or model definitions create new case identities rather than silently reusing old results.

## Aggregate without hiding failures

Use returned labels to join data with parameters. Keep failed cases explicit; missing data is neither zero nor an optimum. Compare the same output, reference impedance, mode/polarity and frequency definition across members. Recheck the selected candidate with finer mesh/appropriate decay and an independent physical expectation.

Done when the requested parameter set is accounted for, each case has a result or explicit failure, and any ranking preserves its validation limits. See results.

Sources: [Parameter sweep example](https://docs.flexcompute.com/rf/latest/examples/rf-parameter-sweep/), [web workflow](https://docs.flexcompute.com/rf/latest/user_guide/web_workflow/).
