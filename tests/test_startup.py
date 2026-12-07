import importlib
import logging
import os
from pathlib import Path
import sys
import types

import pytest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
QtWidgets = pytest.importorskip('PySide6.QtWidgets')
from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402
import shiboken6  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class _MayaStub(types.ModuleType):
    def __getattr__(self, name):
        """Return a no-op callable for any Maya API attribute."""
        return lambda *args, **kwargs: []


@pytest.fixture
def startup_env(monkeypatch):
    """Import the real sanityChecker package with Maya stubbed and a Qt parent."""
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    maya_pkg = _MayaStub('maya')
    for sub in ('cmds', 'mel', 'OpenMaya', 'OpenMayaUI'):
        module = _MayaStub(f'maya.{sub}')
        setattr(maya_pkg, sub, module)
        monkeypatch.setitem(sys.modules, f'maya.{sub}', module)
    monkeypatch.setitem(sys.modules, 'maya', maya_pkg)
    for name in [m for m in sys.modules if m.split('.')[0] == 'sanityChecker']:
        monkeypatch.delitem(sys.modules, name)

    logger = logging.getLogger('SanityChecker')
    saved_handlers = list(logger.handlers)
    saved_state = vars(logger).copy()

    main = importlib.import_module('sanityChecker.main')
    parent = QtWidgets.QMainWindow()
    monkeypatch.setattr(main, 'get_maya_window', lambda: parent)

    yield types.SimpleNamespace(app=app, main=main, parent=parent, logger=logger)

    for window in parent.findChildren(QtWidgets.QMainWindow, main.__qt__):
        window.close()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    parent.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    logger.handlers[:] = saved_handlers
    vars(logger).clear()
    vars(logger).update(saved_state)


def _handlers(logger, class_name):
    return [h for h in logger.handlers if type(h).__name__ == class_name]


def _open_windows(env):
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return [
        w
        for w in env.parent.findChildren(QtWidgets.QMainWindow, env.main.__qt__)
        if w.isVisible()
    ]


def test_logger_configures_once_across_calls_and_reloads(startup_env):
    """Repeated setup or module reload never duplicates stream handlers."""
    logger_mod = importlib.import_module('sanityChecker.resources.logger')
    log = logger_mod.sanity_stream_logger('SanityChecker')
    log = importlib.reload(logger_mod).sanity_stream_logger('SanityChecker')

    assert len(_handlers(log, 'StreamHandler')) == 1
    assert not hasattr(logging.getLoggerClass(), 'DONE')

    records = []
    capture = logging.Handler()
    capture.emit = records.append
    log.addHandler(capture)
    try:
        log.done('d')
        log.hint('h %s', 'arg')
        log.process('p')
    finally:
        log.removeHandler(capture)
    assert [(r.levelname, r.getMessage()) for r in records] == [
        ('DONE', 'd'),
        ('HINT', 'h arg'),
        ('PROCESS', 'p'),
    ]


def test_relaunch_keeps_single_window_and_log_handler(startup_env):
    """Launching repeatedly replaces the window without duplicating handlers."""
    main, logger = startup_env.main, startup_env.logger

    main.load()
    main.load()
    window = main.load()

    assert _open_windows(startup_env) == [window]
    assert len(_handlers(logger, 'QtLogger')) == 1
    assert len(_handlers(logger, 'StreamHandler')) == 1

    logger.info('ping-after-relaunch')
    assert window.loggers.widget.toPlainText().count('ping-after-relaunch') == 1

    window.close()
    assert _open_windows(startup_env) == []
    assert _handlers(logger, 'QtLogger') == []


def test_relaunch_drops_handler_leaked_by_window_deleted_without_close(startup_env):
    """A window destroyed without closeEvent (e.g. deleteUI) leaks no handler."""
    main, logger = startup_env.main, startup_env.logger

    shiboken6.delete(main.load())
    assert len(_handlers(logger, 'QtLogger')) == 1

    window = main.load()

    assert _open_windows(startup_env) == [window]
    assert _handlers(logger, 'QtLogger') == [window.loggers]
