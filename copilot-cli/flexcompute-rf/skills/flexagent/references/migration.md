# Existing Tidy3D RF projects

Read only when the user's code uses legacy `tidy3d.rf`, its web module, or an incompatible RF import path. Inputs: current package versions, entry files, configuration mechanism, and the requested extent of migration.

The `flexcompute-rf` distribution exposes `flexcompute.rf.tidy3d` and `flexcompute.rf.web`. Migrate imports from `flex_rf` or `tidy3d.rf` explicitly. Verify installed exports and version-matched docs before translating classes.

Legacy `tidy3d.rf` is frozen rather than deprecated by this migration and can remain executable for RF-licensed users; new development belongs to Flex RF. Preserve a working existing project unless migration is requested; confirm scope before changing imports, data paths, or authentication throughout a project.

Distinguish two authentication paths:

- The SDK resolves API keys in this order: `FLEXCOMPUTE_RF_APIKEY`, RF `config.toml`, `SIMCLOUD_APIKEY`, then Tidy3D's configured key. Look for `flexcompute/rf/config.toml` under the platform's user configuration directory (`XDG_CONFIG_HOME` on Unix when set). With `FLEXCOMPUTE_RF_BASE_DIR` set, use `$FLEXCOMPUTE_RF_BASE_DIR/config/config.toml`. Inspect locations without printing keys.
- The documentation MCP has its own launcher and currently resolves `--api-key`, `SIMCLOUD_APIKEY`, or Tidy3D configuration. A working RF solver login does not prove MCP authentication works.

Use `flexcompute.rf.config` for process-local web cache and logging settings and `flexcompute-rf cache` for persistent cache settings. Inspect help and current settings before changing them.

Done when imports, SDK versions, web namespace, material/port behavior, units and result conventions are compatible and local models still construct. Use conventions and web lifecycle only for the changed behavior.

Source: [RF migration guide](https://docs.flexcompute.com/rf/v0.2.0.dev1/get_started/tidy3d_migration/).
