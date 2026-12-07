Remaining plan

1. Finish result handling
Refresh the group icon after an individual check runs or is fixed.
Keep counting unique reported names; short and long names for the same node may count separately.
Separate execution from presentation further only if it makes the tool simpler.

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