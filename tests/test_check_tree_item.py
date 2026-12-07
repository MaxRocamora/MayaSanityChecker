import importlib
from pathlib import Path
import sys
import types

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sanityChecker.libs.enums import Status


class FakeColor:
    def __init__(self, *args):
        """Store color constructor arguments."""
        self.args = args


class FakeBrush:
    def __init__(self, color):
        """Store brush color."""
        self.color = color


class FakeIcon:
    def __init__(self, path=''):
        """Store icon path."""
        self.path = path


class FakePixmap:
    def __init__(self, path=''):
        """Store pixmap path."""
        self.path = path


class FakeSize:
    def __init__(self, width, height):
        """Store size dimensions."""
        self.width = width
        self.height = height


class FakeTreeWidgetItem:
    def __init__(self, parent=None, *args):
        """Initialize a minimal QTreeWidgetItem stub."""
        self._parent = parent
        self._children = []
        self._texts = {}
        self._icons = {}
        self._foregrounds = {}
        if parent is not None:
            parent.addChild(self)

    def setText(self, column, text):
        """Set text for a column."""
        self._texts[column] = text

    def text(self, column):
        """Return text for a column."""
        return self._texts.get(column, '')

    def setIcon(self, column, icon):
        """Set icon for a column."""
        self._icons[column] = icon

    def setForeground(self, column, brush):
        """Set foreground brush for a column."""
        self._foregrounds[column] = brush

    def setTextColor(self, column, color):
        """Set text color for a column (PySide2 API)."""
        self._foregrounds[column] = color

    def addChild(self, child):
        """Add a child item if not already attached (matches Qt behavior)."""
        if child not in self._children:
            self._children.append(child)

    def removeChild(self, child):
        """Remove a child item."""
        self._children.remove(child)

    def childCount(self):
        """Return number of child items."""
        return len(self._children)

    def child(self, index):
        """Return child item at index."""
        return self._children[index]


class FakeNode:
    def __init__(self, name):
        """Initialize a flagged node stub."""
        self._name = name

    def name(self):
        """Return node name."""
        return self._name


class FakeCheck:
    def __init__(
        self,
        name='Demo Check',
        autofix=True,
        scan_results=None,
        scan_error=None,
    ):
        """Initialize a configurable check stub."""
        self._name = name
        self._autofix = autofix
        self._scan_results = list(scan_results) if scan_results is not None else [[]]
        self._scan_error = scan_error
        self._nodes = []
        self.events = []

    def name(self):
        """Return check display name."""
        return self._name

    def has_autofix(self):
        """Return whether autofix is enabled."""
        return self._autofix

    def stand_by_icon(self):
        """Return standby icon stub."""
        return FakeIcon('stand_by')

    def status_icon(self):
        """Return status icon stub."""
        return FakeIcon(self.status().value)

    def status(self):
        """Return PASS when no nodes are flagged, otherwise FAIL."""
        return Status.PASS if not self._nodes else Status.FAIL

    def status_message(self):
        """Return status summary message."""
        return f'{self._name} Test {self.status()}! ({len(self._nodes)})'

    def nodes(self):
        """Return current flagged nodes."""
        return self._nodes

    def reset(self):
        """Clear flagged nodes."""
        self._nodes = []

    def run(self):
        """Run a simulated scan."""
        self.events.append('run')
        if self._scan_error is not None:
            raise self._scan_error
        next_nodes = (
            self._scan_results.pop(0)
            if len(self._scan_results) > 1
            else self._scan_results[0]
        )
        self._nodes = [FakeNode(node_name) for node_name in next_nodes]

    def fix(self):
        """Record a simulated fix mutation."""
        self.events.append('fix')


@pytest.fixture(params=[2, 6], ids=['pyside2', 'pyside6'])
def check_module(monkeypatch, request):
    """Import sanityChecker.widgets.check with stubbed Qt and Maya modules."""
    qt_name = f'PySide{request.param}'
    qt_widgets = types.ModuleType(f'{qt_name}.QtWidgets')
    qt_widgets.QTreeWidgetItem = FakeTreeWidgetItem
    qt_widgets.QMainWindow = object
    qt_widgets.QPushButton = object
    qt_widgets.QGraphicsDropShadowEffect = object

    qt_gui = types.ModuleType(f'{qt_name}.QtGui')
    qt_gui.QColor = FakeColor
    qt_gui.QBrush = FakeBrush
    qt_gui.QIcon = FakeIcon
    qt_gui.QPixmap = FakePixmap

    qt_core = types.ModuleType(f'{qt_name}.QtCore')
    qt_core.QSize = FakeSize

    pyside = types.ModuleType(qt_name)
    pyside.QtWidgets = qt_widgets
    pyside.QtGui = qt_gui
    pyside.QtCore = qt_core

    maya_cmds = types.ModuleType('maya.cmds')
    maya_cmds.select = lambda *args, **kwargs: None
    maya_cmds.ls = lambda *args, **kwargs: []
    maya_pkg = types.ModuleType('maya')
    maya_pkg.cmds = maya_cmds

    other_qt = 'PySide6' if request.param == 2 else 'PySide2'
    for suffix in ('', '.QtWidgets', '.QtGui', '.QtCore'):
        monkeypatch.setitem(sys.modules, other_qt + suffix, None)
    monkeypatch.setitem(sys.modules, qt_name, pyside)
    monkeypatch.setitem(sys.modules, f'{qt_name}.QtWidgets', qt_widgets)
    monkeypatch.setitem(sys.modules, f'{qt_name}.QtGui', qt_gui)
    monkeypatch.setitem(sys.modules, f'{qt_name}.QtCore', qt_core)
    monkeypatch.setitem(sys.modules, 'maya', maya_pkg)
    monkeypatch.setitem(sys.modules, 'maya.cmds', maya_cmds)

    resources = types.ModuleType('sanityChecker.resources.resources')
    resources.Icons = types.SimpleNamespace(
        widget_check=FakeIcon('check'), widget_node=FakeIcon('node')
    )
    logger = types.ModuleType('sanityChecker.resources.logger')
    log = types.SimpleNamespace(
        info=lambda *args: None, warning=lambda *args: None, hint=lambda *args: None
    )
    logger.sanity_stream_logger = lambda name: log
    monkeypatch.setitem(sys.modules, resources.__name__, resources)
    monkeypatch.setitem(sys.modules, logger.__name__, logger)

    def load_module(name, path):
        spec = importlib.util.spec_from_file_location(name, REPO_ROOT / path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    maya_node = load_module('_test_maya_node', 'sanityChecker/widgets/maya_node.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.maya_node', maya_node)
    module = load_module('_test_check', 'sanityChecker/widgets/check.py')
    assert module.PYSIDE_VERSION == request.param
    return module


def _assert_text_color(item, pyside_version, expected_rgba):
    """Assert that text color was applied using the expected Qt API."""
    foreground = item._foregrounds[0]
    if pyside_version == 2:
        assert isinstance(foreground, FakeColor)
        assert foreground.args == expected_rgba
    else:
        assert isinstance(foreground, FakeBrush)
        assert isinstance(foreground.color, FakeColor)
        assert foreground.color.args == expected_rgba


def test_fix_skips_mutation_when_fresh_scan_passes(check_module):
    """Passing fresh scan should not call check.fix() or rerun."""
    check = FakeCheck(name='Clean Check', autofix=True, scan_results=[['staleNode'], []])
    item = check_module.CheckTreeItem(None, name='Clean Check', check=check)
    item.run()
    assert item.status() == Status.FAIL
    assert item.childCount() == 1
    check.events.clear()

    item.fix()

    assert check.events == ['run']
    assert item.status() == Status.PASS
    assert item.childCount() == 0
    assert item.text(0) == 'Clean Check'
    _assert_text_color(item, check_module.PYSIDE_VERSION, (230, 255, 230))


def test_fix_runs_fix_and_single_rerun_when_scan_fails(check_module):
    """Failing fresh scan should run fix once and rerun once."""
    check = FakeCheck(
        name='Dirty Check',
        autofix=True,
        scan_results=[['pCube1', 'pCube2'], []],
    )
    item = check_module.CheckTreeItem(None, name='Dirty Check', check=check)

    item.fix()

    assert check.events == ['run', 'fix', 'run']
    assert item.status() == Status.PASS
    assert item.childCount() == 0
    assert item.text(0) == 'Dirty Check'
    _assert_text_color(item, check_module.PYSIDE_VERSION, (230, 255, 230))


def test_fix_does_not_duplicate_formatting_after_rerun(check_module):
    """Persistent failure after rerun should not duplicate child items."""
    check = FakeCheck(
        name='Persistent Check',
        autofix=True,
        scan_results=[['pCube1'], ['pCube1']],
    )
    item = check_module.CheckTreeItem(None, name='Persistent Check', check=check)

    format_calls = 0
    original_format = item.format_widget

    def counted_format():
        nonlocal format_calls
        format_calls += 1
        return original_format()

    item.format_widget = counted_format

    item.fix()

    assert check.events == ['run', 'fix', 'run']
    assert format_calls == 2
    assert item.status() == Status.FAIL
    assert item.childCount() == 1
    assert item.child(0).text(0) == 'pCube1'
    assert item.text(0) == 'Persistent Check (1)'
    _assert_text_color(item, check_module.PYSIDE_VERSION, (255, 50, 50, 255))


def test_fix_does_not_mutate_when_scan_raises(check_module):
    """An exception during the fresh scan must propagate without calling fix."""
    check = FakeCheck(name='Broken Check', autofix=True, scan_results=[['staleNode']])
    item = check_module.CheckTreeItem(None, name='Broken Check', check=check)
    item.run()
    assert item.status() == Status.FAIL
    check.events.clear()
    check._scan_error = RuntimeError('scan failed')

    with pytest.raises(RuntimeError, match='scan failed'):
        item.fix()

    assert check.events == ['run']


def test_fix_warns_and_returns_when_no_autofix(check_module, monkeypatch):
    """Checks without autofix should log a warning and skip scan and fix."""
    check = FakeCheck(name='Manual Check', autofix=False, scan_results=[['pCube1']])
    item = check_module.CheckTreeItem(None, name='Manual Check', check=check)

    warnings = []
    monkeypatch.setattr(check_module.log, 'warning', warnings.append)

    item.fix()

    assert check.events == []
    assert warnings == ['Manual Check must be fixed manually']


def test_reset_state_clears_findings_and_appearance(check_module):
    """Resetting a check item should clear both check findings and UI state."""
    check = FakeCheck(
        name='Dirty Check', autofix=True, scan_results=[['pCube1', 'pCube2']]
    )
    item = check_module.CheckTreeItem(None, name='Dirty Check', check=check)
    item.run()
    assert item.status() == Status.FAIL
    assert len(check.nodes()) == 2
    assert item.childCount() == 2

    item.reset_state()

    assert check.nodes() == []
    assert item.status() == Status.PASS
    assert item.childCount() == 0
    assert item.text(0) == 'Dirty Check'
    assert item._icons[0].path == 'stand_by'
    _assert_text_color(item, check_module.PYSIDE_VERSION, (235, 235, 235))
