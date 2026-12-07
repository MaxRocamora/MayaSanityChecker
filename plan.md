Remaining plan

1. Finish result handling — done
Group icon refreshes after an individual check runs, is fixed, or raises (failed / passed / stand-by).
Failed node count keeps unique reported names; short and long names for the same node may count separately.
No further execution/presentation split: the widgets plus the Qt-free summary helper are simple enough.

2. Migrate to PySide6 only — done (v5.0.0)
Removed PySide2/shiboken2 imports and version switches; tests stub PySide6 only.
Minimum Maya 2025 (Python 3.11); load(), custom checks and configuration unchanged.
Verified offscreen with real PySide6 6.5.3 (ui load + tree build).
Pending: validate inside Maya 2025 and 2026.

3. Simplify startup and logging
Check launch, close and relaunch behavior; prevent duplicate windows, handlers and messages.

4. Improve documentation
Update the README’s installation, configuration, custom-check and testing instructions.
Document verified Maya support and check the shelf integration.
Update the hub role doc separately, with approval.