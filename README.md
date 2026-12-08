Maya Sanity Checker
-------------------

![preview](sanityChecker/resources/images/tool_img.png)

# Description
This tool aims to check the sanity of the scene in Maya.  
It checks for common issues that can cause problems in the scene.  
The checks are divided into categories and groups, each category can have multiple checks.  
The checks can be added or removed from the configuration file, same for categories.  
**The best use case for this tool is to check the scene before publishing or sharing it with others.**  
**Note:** Most of the checks are configured to my day to day needs, but you can edit the checks as per your requirements.

## Requirements

- Maya 2025 or 2026 (Python 3.11, PySide6 6.5 bundled with Maya).
- PySide2 and Maya 2024 or older are not supported since v5.0.0; use v4.4.0 for them.

## Install

Make the `sanityChecker` package importable in Maya using one of these options:

- **Scripts folder:** copy the `sanityChecker` folder into your Maya user scripts folder
  (for example `Documents/maya/2026/scripts`).
- **Maya.env:** add the repository root (the folder that contains `sanityChecker`) to
  `PYTHONPATH`, for example `PYTHONPATH = D:/tools/MayaSanityChecker`.
- **Arcane3 pipeline:** the Arcane Maya plugin adds every subfolder of
  `ARCANE_EXTRA_TOOLS_MAYA` to the Python path, so placing this repository as
  `{ARCANE_EXTRA_TOOLS_MAYA}/MayaSanityChecker` is enough. The Arcane shelf already
  includes a **Sanity Checker** button.

## Launch

Run this Python command, or use it as a shelf button command:

```python
import sanityChecker.main as sanity_checker
sanity_checker.load()
```

Launching again closes the open window and opens a fresh one.

---

# Checks
This section will list all the checks that are currently available in the sanity checker.
The checks are divided into categories and groups, each category can have multiple checks.
Some checks have an automatic fix, which can be applied by right clicking on the check.
I recommend editing the checks as per your requirements.

### *(Checks Documentation still in progress)*

## SCENE Group

- Arnold Texture Memory Limit
- AOV in Scene
- Atmosphere Nodes
- Custom User View on scene
- DisplayLayers
- Empty Namespace
- Existing Namespace
- Legacy RenderLayers
- Multiple Arcane ContextNode
- Visible View Nodes on scene

## NODES Group

- blindDataTemplate Node
- Unconnected createColorSet Nodes
- GroupID Nodes
- Scene Total Nodes: Limit of 2000 (fails at 2000 or more; fix manually)
- Model Orphan Nodes
- Scene Orphan Nodes
- Unconnected Nodes
- Unknown Nodes
- XGen Nodes in Scene

## MESHES Group

- Animation Curves on meshes
- Empty UVSet on Mesh
- Hidden Faces or defaultHideFaceDataSet Node
- History on Mesh
- LaminaFaces
- Mesh missing map1 UVSet
- Display Smoothness Enabled
- Multiple Shapes on the same Transform Node
- Multiple UV Sets on meshes
- No Shading Group on mesh
- Non Manifold Geometry
- Non Zero Pivot on Mesh
- Non Zero Transforms
- NGonSide Polygon on Mesh
- Arnold Max Subdivisions Iterations
- Visibility Off

## NAMING Group

- Duplicate Names
- Invalid Shape Names
- Invalid StandIn Shape Names
- Meshes Names ending with numbers
- Meshes with invalid pipeline suffixes.

## MAPS Group

- Alpha Luminance Attribute
- ignoreColorSpaceFileRules Attribute Enabled
- Files Colorspaces
- Auto Generate Tx Attribute
- Texture File with old colorspace
- HDRI ColorSpace
- Arnold MipmapBias Attribute at 0
- Missing Filemaps
- Missing TX Filemaps


# Configuration

Categories and their checks are defined in the `CHECKS` dictionary in
`sanityChecker/config/config.py`:

```python
CHECKS = {
    'scene': ['history', 'unknown_nodes'],
    'my_test_suite': ['subdivision_limit'],
}
```

- Each key is a category shown at the top level of the tree.
- Each value lists check names. A check name is the file name of its module in
  `sanityChecker/maya_checks`, without `.py`.
- A check can appear in several categories; each category gets its own instance.
- Inside a category, checks are grouped by the `group` defined in each check.
- On launch, the log reports how many checks were loaded and warns about any configured
  name that does not match a check module.

# UI

- Select a category, group or check and press the run button, or use the right-click menu.
- Right-click a check to **Fix & Re-Run this check** (checks with autofix only) or **Show Hint**.
- Failed checks list the flagged nodes; click a node to select it in Maya.
- Group icons and the category summary update after every run or fix.
- The category summary **Failed Nodes** counter reports the number of unique failed node
  names returned by checks in the active category (deduplicated by reported name string
  without extra Maya calls to resolve short/long paths).
- The clear button resets all results.

# Custom Checks

1. Create a new module in `sanityChecker/maya_checks`, for example `my_check.py`.
   Files starting with `_` are ignored.
2. Define a class named `Check` that subclasses `sanityChecker.libs.check.Check`.
3. Implement `run()`: call `self.reset()`, then `self.add_failed_node(node_name)` for
   every problem found.
4. If the check can be fixed automatically, set `autofix = True` and implement `fix()`
   using `node.name()` for each node in `self.nodes()`.
5. Add the module name (`my_check`) to one or more categories in `config.py`.

```python
import maya.cmds as cmds

from sanityChecker.libs.check import Check
from sanityChecker.libs.enums import CategoryGroups, SeverityLevels
from sanityChecker.maya.helpers import get_scene_mesh_transform_nodes

name = 'History on Mesh'
group = CategoryGroups.MESHES  # SCENE, NODES, MESHES, NAMING or MAPS
description = 'Mesh with history nodes'
level = SeverityLevels.HIGH  # LOW, MODERATE, HIGH or CRITICAL
autofix = True
hint = 'Delete the history of your meshes'


class Check(Check):
    def __init__(self):
        super().__init__(name, group, description, level, autofix, hint)

    def run(self):
        self.reset()
        for node in get_scene_mesh_transform_nodes():
            history = cmds.listHistory(node)
            if history and len(history) > 1:
                self.add_failed_node(node)

    def fix(self):
        for node in self.nodes():
            cmds.delete(node.name(), constructionHistory=True)
```

Modules that fail to import or have no `Check` class are skipped with a warning in the log.

# Testing

Unit tests run outside Maya with [uv](https://docs.astral.sh/uv/). Maya is stubbed, and
PySide6 6.5 is installed only as a development dependency:

```shell
uv sync
uv run pytest
```

Maya scenes for manually testing individual checks are in `sanityChecker/tests`
(see its `readme.md`).

## Changelog (v5.0.0)

- Dropped PySide2/shiboken2 support; PySide6 only, minimum Maya 2025.
- Failed Nodes counter reports unique failed node names per category.
- Category summary and group icons refresh after running or fixing a single check or group.
- Relaunching closes the previous window; no duplicated windows, log handlers or messages.
- Maya main window is resolved at launch instead of import; logger setup no longer patches the global logging class.

## Changelog (v4.4.0)

- Fixed viewport smooth autofix execution.
- Fixed right-click context menu crash when no tree item is selected.
- Fixed logger handler cleanup when closing the UI.
- Fixed severity color mapping for check level progress bar.
- Fixed scene config typo for viewport smooth check key.
- Improved dynamic check loading with safer error handling.
- Added startup self-check logs (loaded checks, unresolved config entries, shared checks).
- Standardized autofix methods to use explicit flagged node names.
- Replaced legacy `%s`/`.format(...)` string formatting with f-strings.