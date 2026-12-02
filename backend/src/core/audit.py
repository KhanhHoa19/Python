"""The administrators' action log: one line per change to the shared content."""

from __future__ import annotations

import logging

from sqlalchemy import Engine

from src.core.auth.users import User
from src.core.storage.repositories import SqlAuditRepository

logger = logging.getLogger(__name__)


def audit(engine: Engine, user: User, action: str, target: str = "") -> None:
    """Write the line when `user` is an administrator (a member's own edits are not the system's business).
    A failure to log never undoes or blocks the change itself."""
    if not user.is_admin:
        return
    try:
        SqlAuditRepository(engine).record(user.id, user.full_name or user.username, action, target)
    except Exception:  # noqa: BLE001
        logger.exception("Could not write the audit log")
