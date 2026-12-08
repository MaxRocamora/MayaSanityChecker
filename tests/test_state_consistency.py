import importlib
from pathlib import Path
import sys
import types

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sanityChecker.libs.enums import CategoryGroups, SeverityLevels, Status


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


class FakeTreeWidget:
    def __init__(self):
        """Initialize a minimal QTreeWidget stub."""
        self._children = []

    def clear(self):
        """Remove all top-level items."""
        self._children.clear()

    def addChild(self, child):
        """Attach a top-level item."""
        if child not in self._children:
            self._children.append(child)

    def topLevelItems(self):
        """Return top-level items."""
        return list(self._children)


class FakeTreeWidgetItem:
    def __init__(self, parent=None, *args):
        """Initialize a minimal QTreeWidgetItem stub."""
        self._parent = parent
        self._children = []
        self._texts = {}
        self._icons = {}
        self._foregrounds = {}
        self._backgrounds = {}
        self._expanded = False
        if parent is not None:
            parent.addChild(self)

    def parent(self):
        """Return parent item."""
        return self._parent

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

    def setBackground(self, column, brush):
        """Set background brush for a column."""
        self._backgrounds[column] = brush

    def setExpanded(self, expanded):
        """Record expanded state."""
        self._expanded = bool(expanded)

    def addChild(self, child):
        """Add a child item if not already attached."""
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


class FakeTreeWidgetItemIterator:
    All = 0

    def __init__(self, tree, flags=0):
        """Flatten all items in tree for iteration."""
        self._items = []
        self._index = 0

        def walk(item):
            self._items.append(item)
            for i in range(item.childCount()):
                walk(item.child(i))

        for top in tree.topLevelItems():
            walk(top)

    def value(self):
        """Return current item or None when exhausted."""
        if self._index < len(self._items):
            return self._items[self._index]
        return None

    def __iadd__(self, step):
        """Advance iterator."""
        self._index += step
        return self


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _install_qt_and_maya_stubs(monkeypatch):
    qt_name = 'PySide6'
    qt_widgets = types.ModuleType(f'{qt_name}.QtWidgets')
    qt_widgets.QTreeWidget = FakeTreeWidget
    qt_widgets.QTreeWidgetItem = FakeTreeWidgetItem
    qt_widgets.QTreeWidgetItemIterator = FakeTreeWidgetItemIterator
    qt_widgets.QMainWindow = object
    qt_widgets.QMenu = object
    qt_widgets.QPushButton = object
    qt_widgets.QGraphicsDropShadowEffect = object

    qt_gui = types.ModuleType(f'{qt_name}.QtGui')
    qt_gui.QColor = FakeColor
    qt_gui.QBrush = FakeBrush
    qt_gui.QIcon = FakeIcon
    qt_gui.QPixmap = FakeIcon
    qt_gui.QCursor = object
    qt_gui.QAction = object

    qt_core = types.ModuleType(f'{qt_name}.QtCore')
    qt_core.Qt = types.SimpleNamespace(WA_DeleteOnClose=1, CustomContextMenu=2)

    qt_ui_tools = types.ModuleType(f'{qt_name}.QtUiTools')

    pyside = types.ModuleType(qt_name)
    pyside.QtWidgets = qt_widgets
    pyside.QtGui = qt_gui
    pyside.QtCore = qt_core
    pyside.QtUiTools = qt_ui_tools

    maya_cmds = types.ModuleType('maya.cmds')
    maya_cmds.select = lambda *args, **kwargs: None
    maya_cmds.ls = lambda *args, **kwargs: []
    maya_pkg = types.ModuleType('maya')
    maya_pkg.cmds = maya_cmds

    monkeypatch.setitem(sys.modules, qt_name, pyside)
    monkeypatch.setitem(sys.modules, f'{qt_name}.QtWidgets', qt_widgets)
    monkeypatch.setitem(sys.modules, f'{qt_name}.QtGui', qt_gui)
    monkeypatch.setitem(sys.modules, f'{qt_name}.QtCore', qt_core)
    monkeypatch.setitem(sys.modules, f'{qt_name}.QtUiTools', qt_ui_tools)
    monkeypatch.setitem(sys.modules, 'maya', maya_pkg)
    monkeypatch.setitem(sys.modules, 'maya.cmds', maya_cmds)

    resources = types.ModuleType('sanityChecker.resources.resources')
    resources.Icons = types.SimpleNamespace(
        app=FakeIcon('app'),
        button_run=FakeIcon('button_run'),
        button_clear=FakeIcon('button_clear'),
        menu_fix=FakeIcon('menu_fix'),
        menu_hint=FakeIcon('menu_hint'),
        widget_category=FakeIcon('category'),
        widget_group=FakeIcon('group'),
        widget_check=FakeIcon('check'),
        widget_node=FakeIcon('node'),
        check=FakeIcon('running'),
        passed=FakeIcon('passed'),
        failed=FakeIcon('failed'),
        fail=FakeIcon('fail'),
        stand_by=FakeIcon('stand_by'),
        **{'pass': FakeIcon('pass')},
    )
    resources.PIXMAP = {
        'stand_by': FakeIcon('stand_by'),
        'pass': FakeIcon('passed'),
        'fail': FakeIcon('failed'),
    }
    resources.ui_style_button = lambda *args, **kwargs: None

    warnings = []
    done_messages = []
    log = types.SimpleNamespace(
        info=lambda *args: None,
        done=lambda msg: done_messages.append(msg),
        warning=lambda msg: warnings.append(msg),
        hint=lambda *args: None,
        process=lambda *args: None,
    )
    logger = types.ModuleType('sanityChecker.resources.logger')
    logger.sanity_stream_logger = lambda name: log

    loader_maya = types.ModuleType('sanityChecker.resources.loader_maya')
    loader_maya.get_maya_window = lambda: None

    log_widget = types.ModuleType('sanityChecker.resources.log_widget')
    log_widget.QtLogger = object

    monkeypatch.setitem(sys.modules, 'sanityChecker.resources.resources', resources)
    monkeypatch.setitem(sys.modules, 'sanityChecker.resources.logger', logger)
    monkeypatch.setitem(sys.modules, 'sanityChecker.resources.loader_maya', loader_maya)
    monkeypatch.setitem(sys.modules, 'sanityChecker.resources.log_widget', log_widget)

    return warnings, done_messages


@pytest.fixture
def tree_env(monkeypatch):
    """Load TreeController and widgets with stubbed Qt and Maya modules."""
    warnings, done_messages = _install_qt_and_maya_stubs(monkeypatch)

    maya_node_mod = _load_module(
        '_test_sc_maya_node', 'sanityChecker/widgets/maya_node.py'
    )
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.maya_node', maya_node_mod)
    check_widget_mod = _load_module('_test_sc_check_w', 'sanityChecker/widgets/check.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.check', check_widget_mod)
    group_widget_mod = _load_module('_test_sc_group_w', 'sanityChecker/widgets/group.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.group', group_widget_mod)
    cat_widget_mod = _load_module('_test_sc_cat_w', 'sanityChecker/widgets/category.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.category', cat_widget_mod)

    flag_node_mod = _load_module('_test_sc_flag_node', 'sanityChecker/libs/flag_node.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.flag_node', flag_node_mod)
    check_base_mod = _load_module('_test_sc_check_base', 'sanityChecker/libs/check.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.check', check_base_mod)

    check_loader_mod = types.ModuleType('sanityChecker.libs.check_loader')
    check_loader_mod.check_loader = lambda: []
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.check_loader', check_loader_mod)

    tc_mod = _load_module('_test_sc_tc', 'sanityChecker/libs/tree_controller.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.tree_controller', tc_mod)

    main_mod = _load_module('_test_sc_main', 'sanityChecker/main.py')

    return types.SimpleNamespace(
        Check=check_base_mod.Check,
        TreeController=tc_mod.TreeController,
        tc_mod=tc_mod,
        main_mod=main_mod,
        warnings=warnings,
        done=done_messages,
    )


def _make_check_class(base_cls, check_filename, display_name, flagged_nodes=None):
    nodes_to_flag = list(flagged_nodes or [])

    class DummyCheck(base_cls):
        def __init__(self):
            """Initialize dummy check with zero arguments."""
            super().__init__(
                display_name,
                CategoryGroups.MESHES,
                f'{display_name} desc',
                SeverityLevels.HIGH,
                False,
                f'{display_name} hint',
            )

        def filename(self):
            """Return configured check filename key."""
            return check_filename

        def run(self):
            """Flag configured nodes."""
            self.reset()
            for node in nodes_to_flag:
                self.add_failed_node(node)

    return DummyCheck


def test_shared_checks_get_independent_instances_and_preserve_order(
    tree_env, monkeypatch
):
    """Checks in multiple categories must not share mutable state."""
    check_a_cls = _make_check_class(tree_env.Check, 'alpha_check', 'Alpha', ['pCube1'])
    check_b_cls = _make_check_class(tree_env.Check, 'beta_check', 'Beta', ['pSphere1'])

    monkeypatch.setattr(
        tree_env.tc_mod, 'check_loader', lambda: [check_a_cls(), check_b_cls()]
    )
    monkeypatch.setattr(
        tree_env.tc_mod,
        'CHECKS',
        {
            'scene': ['alpha_check', 'beta_check'],
            'model': ['alpha_check'],
        },
    )

    tree = FakeTreeWidget()
    controller = tree_env.TreeController(tree)
    assert any('unresolved configured checks: 0' in msg for msg in tree_env.done)

    scene_checks = controller.checks['scene'][CategoryGroups.MESHES.value]
    model_checks = controller.checks['model'][CategoryGroups.MESHES.value]

    assert [c.filename() for c in scene_checks] == ['alpha_check', 'beta_check']
    assert [c.filename() for c in model_checks] == ['alpha_check']

    scene_alpha = scene_checks[0]
    model_alpha = model_checks[0]
    assert scene_alpha is not model_alpha
    assert scene_alpha.name() == model_alpha.name() == 'Alpha'
    assert scene_alpha.level() == model_alpha.level() == SeverityLevels.HIGH.value

    scene_alpha.run()
    assert scene_alpha.status() == Status.FAIL
    assert len(scene_alpha.nodes()) == 1
    assert model_alpha.status() == Status.PASS
    assert len(model_alpha.nodes()) == 0


def test_duplicate_placement_instantiation_error_raises_without_false_startup(
    tree_env, monkeypatch
):
    """Instantiation failure on a second category placement must fail explicitly."""
    init_calls = 0

    class FlakyCheck(tree_env.Check):
        def __init__(self):
            """Succeed once, fail on second instantiation."""
            nonlocal init_calls
            init_calls += 1
            if init_calls > 1:
                raise ValueError('boom')
            super().__init__(
                'Flaky',
                CategoryGroups.MESHES,
                'Flaky desc',
                SeverityLevels.MODERATE,
                False,
                'hint',
            )

        def filename(self):
            """Return check key."""
            return 'flaky_check'

    monkeypatch.setattr(tree_env.tc_mod, 'check_loader', lambda: [FlakyCheck()])
    monkeypatch.setattr(
        tree_env.tc_mod,
        'CHECKS',
        {'scene': ['flaky_check'], 'model': ['flaky_check']},
    )

    tree = FakeTreeWidget()
    with pytest.raises(RuntimeError, match=r'flaky_check.*model.*boom') as exc_info:
        tree_env.TreeController(tree)

    assert isinstance(exc_info.value.__cause__, ValueError)
    assert tree_env.done == []
    assert tree.topLevelItems() == []


def test_clear_tree_resets_check_findings_and_appearance(tree_env, monkeypatch):
    """clear_tree must clear check findings as well as tree widget appearance."""
    check_cls = _make_check_class(tree_env.Check, 'alpha_check', 'Alpha', ['pCube1'])
    monkeypatch.setattr(tree_env.tc_mod, 'check_loader', lambda: [check_cls()])
    monkeypatch.setattr(tree_env.tc_mod, 'CHECKS', {'scene': ['alpha_check']})

    tree = FakeTreeWidget()
    controller = tree_env.TreeController(tree)
    category_item = tree.topLevelItems()[0]
    meshes_group = next(
        g for g in category_item.get_children() if g.name() == CategoryGroups.MESHES.value
    )
    check_item = meshes_group.get_children()[0]

    check_item.run()
    assert check_item.status() == Status.FAIL
    assert len(check_item.check.nodes()) == 1
    assert check_item.childCount() == 1

    controller.clear_tree()

    assert len(check_item.check.nodes()) == 0
    assert check_item.status() == Status.PASS
    assert check_item.childCount() == 0
    assert check_item.text(0) == 'Alpha'
    assert check_item._icons[0].path == 'stand_by'


@pytest.mark.parametrize('total', [2000, 4297])
def test_node_limit_reports_scene_failure_without_fake_node(tree_env, monkeypatch, total):
    """A scene-wide limit failure must not be resolved or selected as a Maya node."""
    node_limit = _load_module(
        '_test_sc_node_limit', 'sanityChecker/maya_checks/node_limit.py'
    )
    maya_cmds = sys.modules['maya.cmds']

    def ls(*args, **kwargs):
        assert not args and not kwargs
        return [f'node{i}' for i in range(total)]

    monkeypatch.setattr(maya_cmds, 'ls', ls)
    check = node_limit.Check()
    item = sys.modules['sanityChecker.widgets.check'].CheckTreeItem(
        None, name=check.name(), check=check
    )
    item.run()

    assert check.status() == Status.FAIL
    assert len(check.nodes()) == 0
    assert f'Scene Node Limit exceeded ({total})' in item.text(0)
    assert item.childCount() == 0
    assert not check.has_autofix()

    monkeypatch.setattr(maya_cmds, 'ls', lambda: ['node'] * (node_limit.LIMIT - 1))
    item.run()
    assert check.status() == Status.PASS
    assert item.text(0) == check.name()


def test_scene_failure_updates_group_and_category_without_counting_a_node(
    tree_env, monkeypatch
):
    """A check-level failure propagates through the group and severity summary."""
    node_limit = _load_module(
        '_test_sc_node_limit_summary', 'sanityChecker/maya_checks/node_limit.py'
    )
    monkeypatch.setattr(sys.modules['maya.cmds'], 'ls', lambda: ['node'] * 2000)
    check = node_limit.Check()
    check._level = SeverityLevels.HIGH
    group = sys.modules['sanityChecker.widgets.group'].GroupTreeItem(
        None, 'nodes', [check]
    )
    group.run()
    assert group._icons[0].path == 'failed'

    values = {}
    app = object.__new__(tree_env.main_mod.SanityChecker)
    app.ui = types.SimpleNamespace(
        grp_category=types.SimpleNamespace(setTitle=lambda value: None),
        lbl_failed_nodes=types.SimpleNamespace(
            setText=lambda value: values.update(count=value)
        ),
        lbl_icon_1=types.SimpleNamespace(setPixmap=lambda value: None),
        lbl_icon_2=types.SimpleNamespace(
            setPixmap=lambda value: values.update(high=value.path)
        ),
        lbl_icon_3=types.SimpleNamespace(setPixmap=lambda value: None),
    )
    category = types.SimpleNamespace(name=lambda: 'scene', get_children=lambda: [group])
    app.update_category_summary(category)
    assert values == {'count': '0', 'high': 'failed'}


def test_run_selected_handles_node_and_runnable_items(tree_env):
    """Run Selected should warn on a node item and retain runnable/empty behavior."""
    events = []
    app = object.__new__(tree_env.main_mod.SanityChecker)
    selected_items = []
    app.ui = types.SimpleNamespace(
        main_tree=types.SimpleNamespace(selectedItems=lambda: list(selected_items))
    )
    app.run_category = lambda item: events.append(('category', item.name))

    # Empty selection
    app.run_category_button()
    assert events == []
    assert tree_env.warnings[-1] == 'Select a category first'

    # Selected node (no run method)
    selected_items[:] = [types.SimpleNamespace(item_type='node', name='pCube1')]
    app.run_category_button()
    assert events == []
    assert tree_env.warnings[-1] == 'Select a category, group, or check to run'

    # Selected category
    selected_items[:] = [types.SimpleNamespace(item_type='category', name='scene')]
    app.run_category_button()
    assert events == [('category', 'scene')]

    # Selected group
    selected_items[:] = [
        types.SimpleNamespace(item_type='group', run=lambda: events.append(('group',)))
    ]
    app.run_category_button()
    assert events[-1] == ('group',)

    # Selected check
    selected_items[:] = [
        types.SimpleNamespace(item_type='check', run=lambda: events.append(('check',)))
    ]
    app.run_category_button()
    assert events[-1] == ('check',)
