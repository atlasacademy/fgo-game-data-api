import time
from typing import Optional, Union

import httpx
from fastapi import HTTPException
from httpx import Client
from loguru import logger
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncConnection

from ..config import Settings
from ..db.helpers.rayshift import (
    get_rayshift_quest_db,
    insert_rayshift_quest_db,
    insert_rayshift_quest_hash_db,
)
from ..schemas.common import Region
from ..schemas.rayshift import (
    BaseRayshiftResponse,
    QuestDetail,
    QuestList,
    QuestListRayshiftResponse,
    QuestRayshiftResponse,
    QuestResponse,
)

settings = Settings()

NO_API_KEY = settings.rayshift_api_key.get_secret_value() == ""
QUEST_ENDPOINT = f"{settings.rayshift_api_url}/avalon-data-export/quests"
REGION_ENUM = {Region.JP: 1, Region.NA: 2}
DEFAULT_WAIT_SEC = 15


async def get_quest_response(
    region: Region, quest_id: int, phase: int
) -> Optional[QuestResponse]:
    if NO_API_KEY or region not in REGION_ENUM:  # pragma: no cover
        return None

    async with httpx.AsyncClient(follow_redirects=True) as client:
        params: dict[str, Union[str, int]] = {
            "apiKey": settings.rayshift_api_key.get_secret_value(),
            "region": REGION_ENUM[region],
            "questId": quest_id,
            "questPhase": phase,
            "showNpcSupport": "true",
        }
        try:
            r = await client.get(f"{QUEST_ENDPOINT}/get", params=params)
        except httpx.RequestError:  # pragma: no cover
            return None
        if r.status_code == httpx.codes.OK:
            return QuestRayshiftResponse.parse_raw(r.content).response
        elif r.status_code == httpx.codes.TOO_MANY_REQUESTS:  # pragma: no cover
            rate_limit = BaseRayshiftResponse.parse_raw(r.content)
            wait_seconds = rate_limit.wait + 1 if rate_limit.wait else DEFAULT_WAIT_SEC
            raise HTTPException(
                status_code=r.status_code,
                detail=f"Please wait {wait_seconds} seconds until you make the next quest request",
                headers={"Retry-After": str(wait_seconds)},
            )
        else:
            return None


async def get_quest_detail(
    conn: AsyncConnection,
    region: Region,
    quest_id: int,
    phase: int,
    questSelect: list[int],
    questHash: str | None = None,
    rayshift_fallback: bool = True,
    stage_call_ids: set[int] | None = None,
) -> list[QuestDetail]:
    db_quest_detail = await get_rayshift_quest_db(
        conn, quest_id, phase, questSelect, questHash, stage_call_ids=stage_call_ids
    )
    if db_quest_detail:
        return db_quest_detail
    elif rayshift_fallback:
        quest_response = await get_quest_response(region, quest_id, phase)
        if quest_response and quest_response.questDetails:
            await insert_rayshift_quest_db(conn, quest_response.questDetails)
            await insert_rayshift_quest_hash_db(conn, quest_response.questDetails)
            quest_detail = next(iter(quest_response.questDetails.values()))
            if (
                questSelect and quest_detail.questSelect not in questSelect
            ):  # pragma: no cover
                return []
            return [quest_detail]

    return []


def get_multiple_quests(
    client: Client, region: Region, query_ids: list[int]
) -> dict[int, QuestDetail]:
    if NO_API_KEY or region not in REGION_ENUM:  # pragma: no cover
        return {}

    params: dict[str, Union[str, int, list[int]]] = {
        "apiKey": settings.rayshift_api_key.get_secret_value(),
        "region": REGION_ENUM[region],
        "showNpcSupport": "true",
    }
    if len(query_ids) == 0:
        return {}
    elif len(query_ids) == 1:
        params["id"] = query_ids[0]
    else:
        params["ids"] = query_ids

    r = client.get(f"{QUEST_ENDPOINT}/get", params=params)
    if r.status_code == httpx.codes.TOO_MANY_REQUESTS:  # pragma: no cover
        sleep_time = r.json().get("wait", DEFAULT_WAIT_SEC - 1) + 1
        logger.info(f"Sleeping {sleep_time} seconds for RayShift API")
        time.sleep(sleep_time)
        r = client.get(f"{QUEST_ENDPOINT}/get", params=params)

    try:
        return QuestRayshiftResponse.parse_raw(r.content).response.questDetails
    except ValidationError as e:  # pragma: no cover
        logger.exception(e)
        logger.exception(r.text)
        return {}


def get_all_quest_lists(
    client: Client, region: Region
) -> list[QuestList]:  # pragma: no cover
    if NO_API_KEY or region not in REGION_ENUM:
        return []

    params: dict[str, Union[str, int]] = {
        "apiKey": settings.rayshift_api_key.get_secret_value(),
        "region": REGION_ENUM[region],
    }
    r = client.get(f"{QUEST_ENDPOINT}/list", params=params, follow_redirects=True)
    if r.status_code != httpx.codes.OK:
        return []

    return QuestListRayshiftResponse.parse_raw(r.content).response.quests
