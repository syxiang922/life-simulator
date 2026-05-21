from fastapi import APIRouter, Request
from sqlalchemy.orm import Session
from fastapi import Depends

from database import get_db
from systems.analytics import get_diary_entries
from systems.relationship import get_all_relationships
from utils import make_resp

router = APIRouter(prefix="/api/life", tags=["life"])


@router.get("/diary/{game_id}")
async def diary_endpoint(game_id: str, req: Request):
    limit = int(req.query_params.get("limit", "50"))
    entries = get_diary_entries(game_id, limit=limit)
    return make_resp(data={"entries": entries})


@router.get("/relations/{game_id}")
async def relations_endpoint(game_id: str):
    relationships = get_all_relationships(game_id)
    return make_resp(data={"relationships": relationships})
