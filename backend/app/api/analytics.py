from fastapi import APIRouter, Depends

from backend.app.database.db import Database
from backend.app.utils.dependencies import get_database

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("")
def analytics(database: Database = Depends(get_database)):
    return database.analytics()
