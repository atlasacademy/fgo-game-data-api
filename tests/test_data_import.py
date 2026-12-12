from pathlib import Path

import meteorjson

from app.data.event import get_event_with_warIds
from app.data.gift import get_gift_with_index
from app.data.item import get_item_with_use

from .utils import test_gamedata


def test_append_warIds_to_event() -> None:
    eventWar = get_event_with_warIds(test_gamedata)
    oniland = next(event for event in eventWar.mstEvents if event.id == 80119)
    assert oniland.warIds == [9050]


def test_append_use_to_item() -> None:
    mstItems = get_item_with_use(test_gamedata)

    claw = next(item for item in mstItems if item.id == 6507)
    assert claw.useSkill is True
    assert claw.useAscension is True
    assert claw.useCostume is False

    feather = next(item for item in mstItems if item.id == 6501)
    assert feather.useSkill is False
    assert feather.useAscension is False
    assert feather.useCostume is True

    exchange_ticket = next(item for item in mstItems if item.id == 10005)
    assert len(exchange_ticket.mstItemSelect) == 3
    assert len(exchange_ticket.mstGift) == 3
    assert len(exchange_ticket.mstGiftAdd) == 1


def test_gift_import(tmp_path: Path) -> None:
    source = test_gamedata / "master" / "mstGift.json"
    gifts = meteorjson.loads(source.read_bytes())
    # The first two gifts share an ID but have different object IDs.
    gifts.append(gifts[0])
    master = tmp_path / "master"
    master.mkdir()
    (master / source.name).write_bytes(meteorjson.dumps(gifts))

    assert [gift.sort_id for gift in get_gift_with_index(tmp_path)] == [0, 0, 0, 1]
