# ----------------------------------------------------------------------------------------
# Maya Sanity Checker / Maximiliano Rocamora
# https://github.com/MaxRocamora/SanityChecker
# ----------------------------------------------------------------------------------------
import functools
import logging

# Additional Message types
DONE_LEVEL = 55
DONE_LEVEL_NAME = 'DONE'
HINT_LEVEL = 57
HINT_LEVEL_NAME = 'HINT'  # yellow
PROCESS_LEVEL = 65
PROCESS_LEVEL_NAME = 'PROCESS'  # cyan


def sanity_stream_logger(name: str) -> logging.Logger:
    """Return the named logger with done/process/hint helpers.

    Configuration (stream handler, level, helpers) is applied once per logger, so
    repeated calls from many modules or module reloads never duplicate handlers.
    """
    logging.addLevelName(DONE_LEVEL, DONE_LEVEL_NAME)
    logging.addLevelName(PROCESS_LEVEL, PROCESS_LEVEL_NAME)
    logging.addLevelName(HINT_LEVEL, HINT_LEVEL_NAME)

    log = logging.getLogger(name)
    if getattr(log, '_sanity_configured', False):
        return log

    log.propagate = False
    log.setLevel(logging.DEBUG)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(
        logging.Formatter(name + ' - %(levelname)-7s | %(message)s')
    )
    log.addHandler(stream_handler)

    log.done = functools.partial(log.log, DONE_LEVEL)
    log.process = functools.partial(log.log, PROCESS_LEVEL)
    log.hint = functools.partial(log.log, HINT_LEVEL)
    log._sanity_configured = True
    return log


if __name__ == '__main__':
    log = sanity_stream_logger('test')
    log.info('test info')
    log.warning('test warning')
    log.error('test error')
    log.critical('test critical')
    log.debug('test debug')
    log.hint('test hint')
    log.process('test process')
    log.done('test done')
