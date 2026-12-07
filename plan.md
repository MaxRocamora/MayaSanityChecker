Remaining plan

1. Finish result handling — done
Group icon refreshes after an individual check runs, is fixed, or raises (failed / passed / stand-by).
Failed node count keeps unique reported names; short and long names for the same node may count separately.
No further execution/presentation split: the widgets plus the Qt-free summary helper are simple enough.

2. Migrate to PySide6 only
Remove PySide2 and shiboken2 compatibility.
Preserve load(), custom checks, configuration and Python 3.11 compatibility.
Decide first: supported Maya versions and whether to bump to v5.0.0.
Validate in Maya 2025 and 2026 where available.

3. Simplify startup and logging
Check launch, close and relaunch behavior; prevent duplicate windows, handlers and messages.

4. Improve documentation
Update the README’s installation, configuration, custom-check and testing instructions.
Document verified Maya support and check the shelf integration.
Update the hub role doc separately, with approval.