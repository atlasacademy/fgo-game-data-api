from app.core.nice.enemy import EnemyDeckInfo, get_enemies_in_stage
from app.schemas.nice import DeckType
from app.schemas.raw import MstStage
from app.schemas.rayshift import DeckSvt


def test_missing_stage_call_keeps_resolvable_enemies() -> None:
    stage = MstStage(
        questId=94085901,
        questPhase=1,
        wave=1,
        npcDeckIds=[940859001, 1000],
        script={"call": [94085904, 94085905, 94085906, 94085907, 94085908]},
        enemyInfo=1,
        bgmId=3,
        startEffectId=2,
    )
    enemy = DeckSvt(
        uniqueId=14,
        npcId=94051036,
        roleType=2,
        index=0,
        id=1,
        userSvtId=1,
        isFollowerSvt=False,
        npcFollowerSvtId=0,
    )
    main = EnemyDeckInfo(DeckType.ENEMY, enemy)
    decks: dict[DeckType, dict[int, DeckSvt]] = {DeckType.CALL: {}, DeckType.SHIFT: {}}
    assert get_enemies_in_stage(stage, [main], decks) == [main]

    called = enemy.model_copy(
        update={"id": 2, "npcId": 94085905, "enemyScript": {"shift": [10, 11]}}
    )
    shifted = enemy.model_copy(update={"id": 3, "npcId": 11})
    decks[DeckType.CALL][called.npcId] = called
    decks[DeckType.SHIFT][shifted.npcId] = shifted
    assert get_enemies_in_stage(stage, [main], decks) == [
        main,
        EnemyDeckInfo(DeckType.CALL, called),
        EnemyDeckInfo(DeckType.SHIFT, shifted),
    ]
