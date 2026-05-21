from fastapi import APIRouter

from services.game_service import DEFAULT_MAINLINES, MAINLINE_SWITCH_AGES
from utils import make_resp

router = APIRouter(prefix="/api/life", tags=["life"])


@router.get("/mainlines/{world}")
async def get_mainlines_endpoint(world: str):
    if world not in ("modern", "xianxia", "bazi"):
        return make_resp(400, msg="无效世界类型")
    mainlines = DEFAULT_MAINLINES.get(world, [])
    return make_resp(data={"mainlines": mainlines})


@router.get("/mainline-switch-ages")
async def get_mainline_switch_ages_endpoint():
    return make_resp(data={"switchAges": MAINLINE_SWITCH_AGES})
