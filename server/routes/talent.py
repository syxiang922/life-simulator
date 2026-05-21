import logging
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from database import get_db
from models.game import Game, Talent
from utils import make_resp

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/life", tags=["life"])


@router.get("/talents")
async def list_talents(req: Request, db: Session = Depends(get_db)):
    world = req.query_params.get("world", "")
    query = db.query(Talent).filter(Talent.is_active == 1)
    if world:
        query = query.filter(Talent.world == world)
    rows = query.all()
    return make_resp(data=[{
        "id": r.id, "talent_id": r.talent_id, "world": r.world,
        "name": r.name, "grade": r.grade, "description": r.description,
        "age_group": r.age_group, "polarity": r.polarity,
    } for r in rows])
