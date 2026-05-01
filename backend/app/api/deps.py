from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from ..core.security import require_token
from ..db.session import get_db


def db_dep() -> Session:  # placeholder for typing
    ...


DB = Depends(get_db)
Auth = Depends(require_token)
