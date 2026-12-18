"""Opt in to local operator events on stderr."""

import logging
import sys
from argparse import ArgumentParser
from contextlib import contextmanager

LOG = logging.getLogger("score.operator")
WORKER_LOG = logging.getLogger("score.sandbox")


def add_diagnostic_option(parser: ArgumentParser) -> None:
    parser.add_argument(
        "--diagnostic-log",
        action="store_true",
        help="Write operator and worker diagnostics to stderr.",
    )


@contextmanager
def diagnostic_logging(enabled: bool):
    if not enabled:
        yield
        return

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(message)s"))
    # Apply this handler to the reviewed operator and worker events.
    loggers = (LOG, WORKER_LOG)
    previous = [(logger.level, logger.propagate) for logger in loggers]
    for logger in loggers:
        logger.setLevel(logging.INFO)
        logger.propagate = False
        logger.addHandler(handler)
    try:
        yield
    finally:
        for logger, (level, propagate) in zip(loggers, previous):
            logger.removeHandler(handler)
            logger.setLevel(level)
            logger.propagate = propagate
        handler.close()
