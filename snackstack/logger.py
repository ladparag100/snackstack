"""Logging helpers for SnackStack."""

from __future__ import annotations

import logging


def setup_logger(name: str = "snackstack", verbose: bool = False) -> logging.Logger:
    """Create a consistently formatted console logger."""

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
        logger.addHandler(handler)

    logger.propagate = False
    return logger
