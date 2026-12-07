import importlib
from pathlib import Path
import sys
import types

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sanityChecker.libs.enums import CategoryGroups, SeverityLevels, Status
from sanityChecker.libs.summary import (
    CheckResultSnapshot,
    extract_node_names,
    summarize_category,
)


# ----------------------------------------------------------------------------------------
# Pure Qt-free aggregation helper tests
# ----------------------------------------------------------------------------------------


def test_summarize_counts_multiple_nodes_in_single_check():
    """Multiple failed nodes in one check should each be counted."""
    summary = summarize_category(
        [
            CheckResultSnapshot(
                level=SeverityLevels.HIGH.value,
                failed_nodes=('pCube1', 'pCube2', 'pCube3'),
                has_run=True,
            )
        ]
    )

    assert summary.failed_node_count == 3
    assert summary.failed_nodes == frozenset({'pCube1', 'pCube2', 'pCube3'})
    assert summary.severity_status == {
        SeverityLevels.CRITICAL: Status.PASS,
        SeverityLevels.HIGH: Status.FAIL,
        SeverityLevels.MODERATE: Status.PASS,
    }


def test_summarize_deduplicates_same_node_across_checks():
    """The same node flagged by multiple checks is counted once."""
    summary = summarize_category(
        [
            CheckResultSnapshot(
                level=SeverityLevels.CRITICAL.value,
                failed_nodes=('pCube1', 'pCube2'),
                has_run=True,
            ),
            CheckResultSnapshot(
                level=SeverityLevels.HIGH.value,
                failed_nodes=('pCube2', 'pSphere1', 'pCube2'),
                has_run=True,
            ),
            CheckResultSnapshot(
                level=SeverityLevels.LOW.value,
                failed_nodes=('pCube1', 'pCone1'),
                has_run=True,
            ),
        ]
    )

    assert summary.failed_node_count == 4
    assert summary.failed_nodes == frozenset({'pCube1', 'pCube2', 'pSphere1', 'pCone1'})
    assert summary.severity_status == {
        SeverityLevels.CRITICAL: Status.FAIL,
        SeverityLevels.HIGH: Status.FAIL,
        SeverityLevels.MODERATE: Status.PASS,
    }


def test_summarize_unrun_and_empty_categories_stay_stand_by():
    """Unrun or empty categories must not report severity icons as passed."""
    unrun = summarize_category(
        [
            CheckResultSnapshot(
                level=SeverityLevels.CRITICAL.value, failed_nodes=(), has_run=False
            ),
            CheckResultSnapshot(
                level=SeverityLevels.HIGH.value, failed_nodes=(), has_run=False
            ),
        ]
    )
    assert unrun.failed_node_count == 0
    assert unrun.severity_status == {
        SeverityLevels.CRITICAL: Status.STAND_BY,
        SeverityLevels.HIGH: Status.STAND_BY,
        SeverityLevels.MODERATE: Status.STAND_BY,
    }

    empty = summarize_category(())
    assert empty.failed_node_count == 0
    assert empty.severity_status == {
        SeverityLevels.CRITICAL: Status.STAND_BY,
        SeverityLevels.HIGH: Status.STAND_BY,
        SeverityLevels.MODERATE: Status.STAND_BY,
    }


def test_summarize_partial_run_severity_semantics():
    """Partial runs mark failed severities FAIL and unrun severities STAND_BY."""
    partial = summarize_category(
        [
            CheckResultSnapshot(
                level=SeverityLevels.CRITICAL.value, failed_nodes=(), has_run=True
            ),
            CheckResultSnapshot(
                level=SeverityLevels.CRITICAL.value, failed_nodes=(), has_run=False
            ),
            CheckResultSnapshot(
                level=SeverityLevels.HIGH.value,
                failed_nodes=('pCube1',),
                has_run=True,
            ),
            CheckResultSnapshot(
                level=SeverityLevels.MODERATE.value, failed_nodes=(), has_run=True
            ),
        ]
    )

    assert partial.failed_node_count == 1
    assert partial.severity_status == {
        SeverityLevels.CRITICAL: Status.STAND_BY,
        SeverityLevels.HIGH: Status.FAIL,
        SeverityLevels.MODERATE: Status.PASS,
    }


def test_extract_node_names_uses_reported_name_without_maya():
    """extract_node_names reads node.name() or falls back to string conversion."""
    node_obj = types.SimpleNamespace(name=lambda: 'pCube1')
    assert extract_node_names([node_obj, 'pSphere1']) == ('pCube1', 'pSphere1')


def test_summarize_ignores_nodes_from_unrun_snapshots():
    """Unrun snapshots must not contribute failed nodes or FAIL severity."""
    summary = summarize_category(
        [
            CheckResultSnapshot(
                level=SeverityLevels.CRITICAL.value,
                failed_nodes=('pCube1',),
                has_run=False,
            ),
            CheckResultSnapshot(
                level=SeverityLevels.HIGH.value,
                failed_nodes=('pSphere1',),
                has_run=True,
            ),
        ]
    )

    assert summary.failed_node_count == 1
    assert summary.failed_nodes == frozenset({'pSphere1'})
    assert summary.severity_status == {
        SeverityLevels.CRITICAL: Status.STAND_BY,
        SeverityLevels.HIGH: Status.FAIL,
        SeverityLevels.MODERATE: Status.STAND_BY,
    }


# ----------------------------------------------------------------------------------------
# UI summary integration tests with Qt/Maya stubs
# ----------------------------------------------------------------------------------------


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


class FakeLabel:
    def __init__(self):
        """Initialize minimal QLabel stub."""
        self.text_value = ''
        self.pixmap_value = None
        self.tooltip_value = ''

    def setText(self, text):
        """Store label text."""
        self.text_value = text

    def setPixmap(self, pixmap):
        """Store label pixmap."""
        self.pixmap_value = pixmap

    def setToolTip(self, text):
        """Store tooltip text."""
        self.tooltip_value = text


class FakeGroupBox:
    def __init__(self):
        """Initialize minimal QGroupBox stub."""
        self.title_value = ''

    def setTitle(self, title):
        """Store group title."""
        self.title_value = title


class FakeTextEdit:
    def __init__(self):
        """Initialize minimal QTextEdit stub."""
        self.text_value = ''

    def clear(self):
        """Clear stored text."""
        self.text_value = ''

    def setText(self, text):
        """Store text."""
        self.text_value = text


class FakeProgressBar:
    def __init__(self):
        """Initialize minimal QProgressBar stub."""
        self.visible = False
        self.value = 0
        self.style = ''

    def setVisible(self, visible):
        """Store visibility."""
        self.visible = bool(visible)

    def setValue(self, value):
        """Store value."""
        self.value = value

    def setStyleSheet(self, style):
        """Store stylesheet."""
        self.style = style


class FakeTreeWidget:
    def __init__(self):
        """Initialize minimal QTreeWidget stub."""
        self._children = []
        self._selected = []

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

    def selectedItems(self):
        """Return currently selected items."""
        return list(self._selected)


class FakeTreeWidgetItem:
    def __init__(self, parent=None, *args):
        """Initialize minimal QTreeWidgetItem stub."""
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

    def setTextColor(self, column, color):
        """Set text color for a column (PySide2 API)."""
        self._foregrounds[column] = color

    def setBackground(self, column, brush):
        """Set background brush for a column."""
        self._backgrounds[column] = brush

    def setBackgroundColor(self, column, color):
        """Set background color for a column (PySide2 API)."""
        self._backgrounds[column] = color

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


@pytest.fixture(params=[2, 6], ids=['pyside2', 'pyside6'])
def ui_env(monkeypatch, request):
    """Load SanityChecker and TreeController with stubbed Qt and Maya modules."""
    qt_name = f'PySide{request.param}'
    qt_widgets = types.ModuleType(f'{qt_name}.QtWidgets')
    qt_widgets.QTreeWidget = FakeTreeWidget
    qt_widgets.QTreeWidgetItem = FakeTreeWidgetItem
    qt_widgets.QTreeWidgetItemIterator = FakeTreeWidgetItemIterator
    qt_widgets.QMainWindow = object
    qt_widgets.QMenu = object
    qt_widgets.QAction = object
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

    other_qt = 'PySide6' if request.param == 2 else 'PySide2'
    for suffix in ('', '.QtWidgets', '.QtGui', '.QtCore', '.QtUiTools'):
        monkeypatch.setitem(sys.modules, other_qt + suffix, None)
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
        'pass': FakeIcon('pass'),
        'fail': FakeIcon('fail'),
    }
    resources.ui_style_button = lambda *args, **kwargs: None

    log = types.SimpleNamespace(
        info=lambda *args: None,
        done=lambda *args: None,
        warning=lambda *args: None,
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

    maya_node_mod = _load_module(
        '_test_sum_maya_node', 'sanityChecker/widgets/maya_node.py'
    )
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.maya_node', maya_node_mod)
    check_widget_mod = _load_module('_test_sum_check_w', 'sanityChecker/widgets/check.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.check', check_widget_mod)
    group_widget_mod = _load_module('_test_sum_group_w', 'sanityChecker/widgets/group.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.group', group_widget_mod)
    cat_widget_mod = _load_module('_test_sum_cat_w', 'sanityChecker/widgets/category.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.widgets.category', cat_widget_mod)

    flag_node_mod = _load_module('_test_sum_flag_node', 'sanityChecker/libs/flag_node.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.flag_node', flag_node_mod)
    check_base_mod = _load_module('_test_sum_check_base', 'sanityChecker/libs/check.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.check', check_base_mod)

    check_loader_mod = types.ModuleType('sanityChecker.libs.check_loader')
    check_loader_mod.check_loader = lambda: []
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.check_loader', check_loader_mod)

    tc_mod = _load_module('_test_sum_tc', 'sanityChecker/libs/tree_controller.py')
    monkeypatch.setitem(sys.modules, 'sanityChecker.libs.tree_controller', tc_mod)

    main_mod = _load_module('_test_sum_main', 'sanityChecker/main.py')

    return types.SimpleNamespace(
        Check=check_base_mod.Check,
        TreeController=tc_mod.TreeController,
        tc_mod=tc_mod,
        main_mod=main_mod,
    )


def _make_check_cls(
    base_cls,
    key,
    display_name,
    group,
    level,
    scan_results,
    autofix=False,
):
    results_sequence = [list(r) for r in scan_results]

    class ConfigurableCheck(base_cls):
        def __init__(self):
            """Initialize configurable test check."""
            super().__init__(
                display_name,
                group,
                f'{display_name} desc',
                level,
                autofix,
                f'{display_name} hint',
            )
            self._results = [list(r) for r in results_sequence]

        def filename(self):
            """Return configured key."""
            return key

        def run(self):
            """Flag next configured set of nodes."""
            self.reset()
            current = self._results.pop(0) if len(self._results) > 1 else self._results[0]
            for node_name in current:
                self.add_failed_node(node_name)

        def fix(self):
            """No-op fix; next scan result simulates fix outcome."""
            pass

    return ConfigurableCheck


def _build_app(ui_env, monkeypatch, checks, config):
    monkeypatch.setattr(ui_env.tc_mod, 'check_loader', lambda: [cls() for cls in checks])
    monkeypatch.setattr(ui_env.tc_mod, 'CHECKS', config)

    tree = FakeTreeWidget()
    controller = ui_env.TreeController(tree)

    app = object.__new__(ui_env.main_mod.SanityChecker)
    app.tree_controller = controller
    app.ui = types.SimpleNamespace(
        main_tree=tree,
        grp_category=FakeGroupBox(),
        lbl_failed_nodes=FakeLabel(),
        lbl_icon_1=FakeLabel(),
        lbl_icon_2=FakeLabel(),
        lbl_icon_3=FakeLabel(),
        lbl_check_name=FakeLabel(),
        lbl_check_level=FakeLabel(),
        pb_error_level=FakeProgressBar(),
        te_error_description=FakeTextEdit(),
    )
    app.clear_ui()
    return app, tree


def _icons(app):
    return (
        app.ui.lbl_icon_1.pixmap_value.path,
        app.ui.lbl_icon_2.pixmap_value.path,
        app.ui.lbl_icon_3.pixmap_value.path,
    )


def _find_group(category_item, group_enum):
    return next(g for g in category_item.get_children() if g.name() == group_enum.value)


def test_category_run_counts_unique_failed_nodes_and_sets_severity_icons(
    ui_env, monkeypatch
):
    """Category run counts unique failed nodes across checks and sets severity icons."""
    check_a = _make_check_cls(
        ui_env.Check,
        'check_a',
        'Check A',
        CategoryGroups.MESHES,
        SeverityLevels.CRITICAL,
        [['pCube1', 'pCube2']],
    )
    check_b = _make_check_cls(
        ui_env.Check,
        'check_b',
        'Check B',
        CategoryGroups.NAMING,
        SeverityLevels.HIGH,
        [['pCube2', 'pSphere1']],
    )
    check_c = _make_check_cls(
        ui_env.Check,
        'check_c',
        'Check C',
        CategoryGroups.SCENE,
        SeverityLevels.MODERATE,
        [[]],
    )

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [check_a, check_b, check_c],
        {'scene': ['check_a', 'check_b', 'check_c']},
    )
    scene_cat = tree.topLevelItems()[0]

    app.run_category(scene_cat)

    assert app.ui.grp_category.title_value == 'scene'
    assert app.ui.lbl_failed_nodes.text_value == '3'
    assert _icons(app) == ('fail', 'fail', 'pass')


def test_group_check_and_autofix_refresh_category_summary(ui_env, monkeypatch):
    """Group run, single check run, and autofix all keep category summary current."""
    crit_check = _make_check_cls(
        ui_env.Check,
        'crit_check',
        'Crit Check',
        CategoryGroups.MESHES,
        SeverityLevels.CRITICAL,
        [['pCube1', 'pCube2'], ['pCube1', 'pCube2'], []],
        autofix=True,
    )
    high_check = _make_check_cls(
        ui_env.Check,
        'high_check',
        'High Check',
        CategoryGroups.NAMING,
        SeverityLevels.HIGH,
        [['pCube2', 'pSphere1']],
    )
    mod_check = _make_check_cls(
        ui_env.Check,
        'mod_check',
        'Mod Check',
        CategoryGroups.SCENE,
        SeverityLevels.MODERATE,
        [[]],
    )

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [crit_check, high_check, mod_check],
        {'scene': ['crit_check', 'high_check', 'mod_check']},
    )
    scene_cat = tree.topLevelItems()[0]
    meshes_group = _find_group(scene_cat, CategoryGroups.MESHES)
    naming_group = _find_group(scene_cat, CategoryGroups.NAMING)
    scene_group = _find_group(scene_cat, CategoryGroups.SCENE)
    crit_item = meshes_group.get_children()[0]
    high_item = naming_group.get_children()[0]

    # Run a single check via Run Selected button
    tree._selected = [crit_item]
    app.run_category_button()
    assert app.ui.grp_category.title_value == 'scene'
    assert app.ui.lbl_failed_nodes.text_value == '2'
    assert _icons(app) == ('fail', 'stand_by', 'stand_by')

    # Run another group (shares pCube2 with crit_item)
    tree._selected = [naming_group]
    app.run_category_button()
    assert app.ui.lbl_failed_nodes.text_value == '3'
    assert _icons(app) == ('fail', 'fail', 'stand_by')

    # Autofix crit_item -> pCube1 cleared, pCube2 still flagged by high_item
    app.fix_check(crit_item)
    assert app.ui.lbl_failed_nodes.text_value == '2'
    assert _icons(app) == ('pass', 'fail', 'stand_by')

    # Run remaining moderate group -> moderate transitions from stand_by to pass
    app.run_group(scene_group)
    assert app.ui.lbl_failed_nodes.text_value == '2'
    assert _icons(app) == ('pass', 'fail', 'pass')
    assert high_item.status() == Status.FAIL


def test_single_check_run_and_fix_refresh_group_icon(ui_env, monkeypatch):
    """Group icon follows individual check runs, fixes, and partial results."""
    fixable = _make_check_cls(
        ui_env.Check,
        'fixable',
        'Fixable',
        CategoryGroups.MESHES,
        SeverityLevels.CRITICAL,
        [['pCube1'], ['pCube1'], []],
        autofix=True,
    )
    clean = _make_check_cls(
        ui_env.Check,
        'clean',
        'Clean',
        CategoryGroups.MESHES,
        SeverityLevels.HIGH,
        [[]],
    )

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [fixable, clean],
        {'scene': ['fixable', 'clean']},
    )
    meshes_group = _find_group(tree.topLevelItems()[0], CategoryGroups.MESHES)
    fixable_item, clean_item = meshes_group.get_children()

    app.run_check(clean_item)
    assert meshes_group._icons[0].path == 'group'

    app.run_check(fixable_item)
    assert meshes_group._icons[0].path == 'failed'

    app.fix_check(fixable_item)
    assert meshes_group._icons[0].path == 'passed'

    monkeypatch.setattr(
        clean_item.check, 'run', lambda: (_ for _ in ()).throw(RuntimeError('boom'))
    )
    with pytest.raises(RuntimeError, match='boom'):
        app.run_check(clean_item)
    assert meshes_group._icons[0].path == 'group'


def test_selection_and_clear_never_show_other_category_or_false_pass(ui_env, monkeypatch):
    """Switching categories or clearing resets summary to the selected category state."""
    check_a = _make_check_cls(
        ui_env.Check,
        'check_a',
        'Check A',
        CategoryGroups.MESHES,
        SeverityLevels.HIGH,
        [['pCube1', 'pCube2']],
    )
    check_b = _make_check_cls(
        ui_env.Check,
        'check_b',
        'Check B',
        CategoryGroups.MESHES,
        SeverityLevels.CRITICAL,
        [['pSphere1']],
    )

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [check_a, check_b],
        {'scene': ['check_a'], 'model': ['check_b']},
    )
    scene_cat, model_cat = tree.topLevelItems()
    scene_check = _find_group(scene_cat, CategoryGroups.MESHES).get_children()[0]

    # Run scene category
    app.run_category(scene_cat)
    assert app.ui.grp_category.title_value == 'scene'
    assert app.ui.lbl_failed_nodes.text_value == '2'
    assert _icons(app) == ('pass', 'fail', 'pass')

    # Click unrun model category -> must show 0 and stand_by, never scene's count or pass
    app.item_clicked(model_cat, 0)
    assert app.ui.grp_category.title_value == 'model'
    assert app.ui.lbl_failed_nodes.text_value == '0'
    assert _icons(app) == ('stand_by', 'stand_by', 'stand_by')

    # Click a check inside scene -> restores scene summary
    app.item_clicked(scene_check, 0)
    assert app.ui.grp_category.title_value == 'scene'
    assert app.ui.lbl_failed_nodes.text_value == '2'
    assert _icons(app) == ('pass', 'fail', 'pass')

    # Clear UI -> resets everything to stand_by and 0
    app.clear_ui()
    assert app.ui.grp_category.title_value == 'Category'
    assert app.ui.lbl_failed_nodes.text_value == '0'
    assert _icons(app) == ('stand_by', 'stand_by', 'stand_by')
    assert scene_check.has_run is False

    # Clicking scene after clear must remain stand_by, not pass
    app.item_clicked(scene_cat, 0)
    assert app.ui.grp_category.title_value == 'scene'
    assert app.ui.lbl_failed_nodes.text_value == '0'
    assert _icons(app) == ('stand_by', 'stand_by', 'stand_by')


def test_scan_raising_after_flagging_node_propagates_and_leaves_stand_by(
    ui_env, monkeypatch
):
    """Scan raising after flagging a node propagates and leaves standby state."""

    class RaisingScanCheck(ui_env.Check):
        def __init__(self):
            """Initialize check whose scan flags a node then raises."""
            super().__init__(
                'Raising Scan',
                CategoryGroups.MESHES,
                'Raising Scan desc',
                SeverityLevels.CRITICAL,
                False,
                'Raising Scan hint',
            )

        def filename(self):
            """Return configured key."""
            return 'raising_scan'

        def run(self):
            """Flag a partial finding and then fail mid-scan."""
            self.reset()
            self.add_failed_node('pCube1')
            raise RuntimeError('scan boom')

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [RaisingScanCheck],
        {'scene': ['raising_scan']},
    )
    scene_cat = tree.topLevelItems()[0]
    check_item = _find_group(scene_cat, CategoryGroups.MESHES).get_children()[0]

    with pytest.raises(RuntimeError, match='scan boom'):
        app.run_check(check_item)

    assert check_item.has_run is False
    assert len(check_item.check.nodes()) == 0
    assert check_item.childCount() == 0
    assert check_item.text(0) == 'Raising Scan'
    assert check_item._icons[0].path == 'stand_by'
    assert app.ui.lbl_failed_nodes.text_value == '0'
    assert _icons(app) == ('stand_by', 'stand_by', 'stand_by')


def test_autofix_raising_after_mutation_propagates_and_clears_stale_results(
    ui_env, monkeypatch
):
    """Autofix raising after mutating scene propagates and resets stale check state."""
    mutated_nodes = []

    class RaisingFixCheck(ui_env.Check):
        def __init__(self):
            """Initialize autofixable check whose fix mutates then raises."""
            super().__init__(
                'Crit Fix',
                CategoryGroups.MESHES,
                'Crit Fix desc',
                SeverityLevels.CRITICAL,
                True,
                'Crit Fix hint',
            )

        def filename(self):
            """Return configured key."""
            return 'raising_fix'

        def run(self):
            """Flag pre-fix nodes."""
            self.reset()
            self.add_failed_node('pCube1')
            self.add_failed_node('pCube2')

        def fix(self):
            """Mutate scene state and then raise before rerun."""
            mutated_nodes.append('pCube1')
            raise RuntimeError('fix boom')

    high_check = _make_check_cls(
        ui_env.Check,
        'high_check',
        'High Check',
        CategoryGroups.NAMING,
        SeverityLevels.HIGH,
        [['pCube2', 'pSphere1']],
    )

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [RaisingFixCheck, high_check],
        {'scene': ['raising_fix', 'high_check']},
    )
    scene_cat = tree.topLevelItems()[0]
    crit_item = _find_group(scene_cat, CategoryGroups.MESHES).get_children()[0]
    high_item = _find_group(scene_cat, CategoryGroups.NAMING).get_children()[0]

    app.run_check(high_item)
    app.run_check(crit_item)
    assert app.ui.lbl_failed_nodes.text_value == '3'
    assert _icons(app) == ('fail', 'fail', 'pass')
    assert crit_item.has_run is True
    assert crit_item.childCount() == 2

    with pytest.raises(RuntimeError, match='fix boom'):
        app.fix_check(crit_item)

    assert mutated_nodes == ['pCube1']
    assert crit_item.has_run is False
    assert len(crit_item.check.nodes()) == 0
    assert crit_item.childCount() == 0
    assert crit_item.text(0) == 'Crit Fix'
    assert crit_item._icons[0].path == 'stand_by'
    assert app.ui.lbl_failed_nodes.text_value == '2'
    assert _icons(app) == ('stand_by', 'fail', 'stand_by')


def _make_raising_on_second_run_check_cls(
    base_cls,
    key,
    display_name,
    group,
    level,
    first_run_nodes,
    partial_nodes_before_error,
    error_message,
):
    first_nodes = list(first_run_nodes)
    partial_nodes = list(partial_nodes_before_error)

    class RaiseOnSecondRunCheck(base_cls):
        def __init__(self):
            """Initialize check that succeeds once then raises on second run."""
            super().__init__(
                display_name,
                group,
                f'{display_name} desc',
                level,
                False,
                f'{display_name} hint',
            )
            self._run_count = 0

        def filename(self):
            """Return configured key."""
            return key

        def run(self):
            """Flag stale findings on first run, then fail mid-run on second."""
            self._run_count += 1
            self.reset()
            if self._run_count == 1:
                for node_name in first_nodes:
                    self.add_failed_node(node_name)
                return
            for node_name in partial_nodes:
                self.add_failed_node(node_name)
            raise RuntimeError(error_message)

    return RaiseOnSecondRunCheck


def test_group_run_mid_run_failure_resets_only_failed_group_and_refreshes_summary(
    ui_env, monkeypatch
):
    """Failed group run resets all checks and icon in that group, keeping others."""
    earlier_check = _make_check_cls(
        ui_env.Check,
        'mesh_earlier',
        'Mesh Earlier',
        CategoryGroups.MESHES,
        SeverityLevels.HIGH,
        [['pEarlierStale'], ['pEarlierPartial']],
    )
    failing_check = _make_raising_on_second_run_check_cls(
        ui_env.Check,
        'mesh_failing',
        'Mesh Failing',
        CategoryGroups.MESHES,
        SeverityLevels.CRITICAL,
        ['pMiddleStale'],
        ['pMiddlePartial'],
        'group mid-run boom',
    )
    later_check = _make_check_cls(
        ui_env.Check,
        'mesh_later',
        'Mesh Later',
        CategoryGroups.MESHES,
        SeverityLevels.MODERATE,
        [['pLaterStale'], ['pLaterNext']],
    )
    other_group_check = _make_check_cls(
        ui_env.Check,
        'naming_other',
        'Naming Other',
        CategoryGroups.NAMING,
        SeverityLevels.HIGH,
        [['pOtherGroupNode']],
    )

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [earlier_check, failing_check, later_check, other_group_check],
        {
            'scene': [
                'mesh_earlier',
                'mesh_failing',
                'mesh_later',
                'naming_other',
            ]
        },
    )
    scene_cat = tree.topLevelItems()[0]
    meshes_group = _find_group(scene_cat, CategoryGroups.MESHES)
    naming_group = _find_group(scene_cat, CategoryGroups.NAMING)
    other_item = naming_group.get_children()[0]

    # Seed stale findings in both groups
    app.run_category(scene_cat)
    assert meshes_group._icons[0].path == 'failed'
    assert naming_group._icons[0].path == 'failed'
    assert app.ui.lbl_failed_nodes.text_value == '4'
    assert _icons(app) == ('fail', 'fail', 'fail')

    # Re-run only MESHES group: earlier produces partial findings, middle raises,
    # later still had stale findings prior to reset
    with pytest.raises(RuntimeError, match='group mid-run boom'):
        app.run_group(meshes_group)

    assert meshes_group._icons[0].path == 'group'
    for check_item in meshes_group.get_children():
        assert check_item.has_run is False
        assert len(check_item.check.nodes()) == 0
        assert check_item.childCount() == 0
        assert check_item.text(0) == check_item.name()
        assert check_item._icons[0].path == 'stand_by'

    # Unaffected group keeps its prior results and icon
    assert naming_group._icons[0].path == 'failed'
    assert other_item.has_run is True
    assert [n.name() for n in other_item.check.nodes()] == ['pOtherGroupNode']
    assert other_item.childCount() == 1

    # Summary refreshes to reflect only unaffected group results
    assert app.ui.grp_category.title_value == 'scene'
    assert app.ui.lbl_failed_nodes.text_value == '1'
    assert _icons(app) == ('stand_by', 'fail', 'stand_by')


def test_category_run_mid_run_failure_resets_entire_category_and_refreshes_summary(
    ui_env, monkeypatch
):
    """Failed category run resets all groups, checks, icons, and summary to standby."""
    scene_check = _make_check_cls(
        ui_env.Check,
        'scene_earlier',
        'Scene Earlier',
        CategoryGroups.SCENE,
        SeverityLevels.HIGH,
        [['pSceneStale'], ['pScenePartial']],
    )
    mesh_earlier = _make_check_cls(
        ui_env.Check,
        'mesh_earlier',
        'Mesh Earlier',
        CategoryGroups.MESHES,
        SeverityLevels.MODERATE,
        [['pMeshEarlierStale'], ['pMeshEarlierPartial']],
    )
    mesh_failing = _make_raising_on_second_run_check_cls(
        ui_env.Check,
        'mesh_failing',
        'Mesh Failing',
        CategoryGroups.MESHES,
        SeverityLevels.CRITICAL,
        ['pMeshFailStale'],
        ['pMeshFailPartial'],
        'category mid-run boom',
    )
    mesh_later = _make_check_cls(
        ui_env.Check,
        'mesh_later',
        'Mesh Later',
        CategoryGroups.MESHES,
        SeverityLevels.HIGH,
        [['pMeshLaterStale'], ['pMeshLaterNext']],
    )
    naming_later = _make_check_cls(
        ui_env.Check,
        'naming_later',
        'Naming Later',
        CategoryGroups.NAMING,
        SeverityLevels.MODERATE,
        [['pNamingStale'], ['pNamingNext']],
    )

    app, tree = _build_app(
        ui_env,
        monkeypatch,
        [scene_check, mesh_earlier, mesh_failing, mesh_later, naming_later],
        {
            'scene': [
                'scene_earlier',
                'mesh_earlier',
                'mesh_failing',
                'mesh_later',
                'naming_later',
            ]
        },
    )
    scene_cat = tree.topLevelItems()[0]

    # Seed stale findings across earlier, middle, and later groups
    app.run_category(scene_cat)
    assert app.ui.lbl_failed_nodes.text_value == '5'
    assert _icons(app) == ('fail', 'fail', 'fail')

    # Re-run category: earlier groups/checks produce partial results, middle raises,
    # later groups/checks still hold stale findings prior to reset
    with pytest.raises(RuntimeError, match='category mid-run boom'):
        app.run_category(scene_cat)

    assert scene_cat._icons[0].path == 'category'
    for group_item in scene_cat.get_children():
        assert group_item._icons[0].path == 'group'
        for check_item in group_item.get_children():
            assert check_item.has_run is False
            assert len(check_item.check.nodes()) == 0
            assert check_item.childCount() == 0
            assert check_item.text(0) == check_item.name()
            assert check_item._icons[0].path == 'stand_by'

    assert app.ui.grp_category.title_value == 'scene'
    assert app.ui.lbl_failed_nodes.text_value == '0'
    assert _icons(app) == ('stand_by', 'stand_by', 'stand_by')
