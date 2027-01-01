import argparse
import keyword
import re

from black import FileMode, format_str

PYTHON_NAME_JSON_NAME_OVERRIDE = {
    "UPPER": "upper_",
    "LOWER": "lower_",
    "SELF": "self_",
    "CENTER": "center_",
    "SET": "set_",
    "NAME": "name_",
    "JOIN": "join_",
    "FIND": "find_",
    "TITLE": "title_",
}


def convert_name(name: str) -> str:
    if name in PYTHON_NAME_JSON_NAME_OVERRIDE:
        return PYTHON_NAME_JSON_NAME_OVERRIDE[name]
    elif name and any(char.islower() for char in name) and "_" not in name:
        return name[0].lower() + name[1:] if len(name) > 1 else name.lower()
    else:
        words = name.split("_")
        return "".join([words[0].lower()] + [w.title() for w in words[1:]])


RAW_NAME_OVERRIDE = {
    "SvtFrameType": {"DEFAULT": "SILVER"},
    "SvtClassAttriType": {"ASSASIN": "ASSASSIN"},
    "MissionType": {"HELISH_ORDEAL": "HELLISH_ORDEAL"},
}


# Some master scripts refer to runtime enum values by a different name.
RAW_NAME_ALIASES = {
    "BattleBranchSkillCondBranchType": {"None_": "None", "CondType3": "CondType_3"},
}


RAW_EXTRA_ITEMS = {
    "CardType": {104: "EXTRA2", 21: "WEAKALT1", 22: "WEAKALT2", 60: "BUSTERALT1"}
}


def enum_to_dict(cstype: list[str], raw_class_name: str) -> dict[int, str]:
    enum_dict: dict[int, str] = {}
    for enum_item in cstype:
        enum_item = enum_item.split(";")[0]
        splitted = enum_item.split(" = ")
        i = int(splitted[1])
        enum_item = splitted[0].split()[-1].strip()
        enum_item = RAW_NAME_OVERRIDE.get(raw_class_name, {}).get(
            enum_item, enum_item
        )
        if keyword.iskeyword(enum_item):
            enum_item += "_"
        enum_dict[i] = enum_item
    enum_dict |= RAW_EXTRA_ITEMS.get(raw_class_name, {})
    return {k: enum_dict[k] for k in sorted(enum_dict.keys(), key=abs)}


def out_intenum(input_dict: dict[int, str], className: str) -> list[str]:
    intenum_lines = [f"class {className}(IntEnum):\n"]
    for enumint, enumstr in input_dict.items():
        intenum_lines.append(f"    {enumstr} = {enumint}\n")
    aliases = RAW_NAME_ALIASES.get(className, {})
    for enumstr in input_dict.values():
        if alias := aliases.get(enumstr):
            intenum_lines.append(f"{className}.{enumstr}._add_alias_({alias!r})\n")
    return intenum_lines


EXTRA_STR_NAME = {
    "NiceStatusRank": {-1: "UNKNOWN"},
    "NiceSvtFlag": {
        0: "NORMAL",
        63: "GOETIA",
        64: "MAT_DROP_RATE_UP_CE",
        -1: "UNKNOWN",
    },
    "NiceAiActNum": {-9999: "UNKNOWN"},
    "NicePurchaseType": {13: "KIARA_PUNISHER_RESET"},
    "NiceVoiceCondType": {
        27: "UNKNOWN_27",
        30: "UNKNOWN_30",
        32: "UNKNOWN_32",
        34: "UNKNOWN_34",
        35: "UNKNOWN_35",
        37: "UNKNOWN_37",
        38: "UNKNOWN_38",
        40: "UNKNOWN_40",
        -1: "UNKNOWN",
    },
    "NiceEventType": {27: "FORTUNE_CAMPAIGN", 28: "GENDER_SELECTION"},
    "NiceBuffType": {
        20: "UP_SELFDAMAGE",
        21: "DOWN_SELFDAMAGE",
        214: "UP_SELFDAMAGE",
        215: "DOWN_SELFDAMAGE",
        67: "DOWN_COMMANSTAR",
        68: "DOWN_COMMANDNP",
    },
    "NiceItemType": {9999: "NETMARBLE_CHARGE_STONE"},
    "NiceQuestGroupType": {19: "UNKNOWN_19"}
}


STR_NAME_OVERRIDE = {
    "NiceGender": {"other": "unknown"},
    "Attribute": {"ground": "earth"},
    "NiceStatusRank": {
        "a": "A",
        "aPlus": "A+",
        "aPlus2": "A++",
        "aMinus": "A-",
        "aPlus3": "A+++",
        "aQuestion": "A?",
        "aB": "A(B)",
        "aC": "A(C)",
        "aD": "A(D)",
        "aE": "A(E)",
        "b": "B",
        "bPlus": "B+",
        "bPlus2": "B++",
        "bMinus": "B-",
        "bPlus3": "B+++",
        "bQuestion": "B?",
        "bA": "B(A)",
        "bC": "B(C)",
        "bD": "B(D)",
        "bE": "B(E)",
        "c": "C",
        "cPlus": "C+",
        "cPlus2": "C++",
        "cMinus": "C-",
        "cPlus3": "C+++",
        "cQuestion": "C?",
        "cA": "C(A)",
        "cB": "C(B)",
        "cD": "C(D)",
        "cE": "C(E)",
        "d": "D",
        "dPlus": "D+",
        "dPlus2": "D++",
        "dMinus": "D-",
        "dPlus3": "D+++",
        "dQuestion": "D?",
        "dA": "D(A)",
        "dB": "D(B)",
        "dC": "D(C)",
        "dE": "D(E)",
        "e": "E",
        "ePlus": "E+",
        "ePlus2": "E++",
        "eMinus": "E-",
        "ePlus3": "E+++",
        "eQuestion": "E?",
        "eA": "E(A)",
        "eB": "E(B)",
        "eC": "E(C)",
        "eD": "E(D)",
        "ex": "EX",
        "question": "?",
        "none": "None",
        "unknown": "Unknown",
    },
}


def out_strenum(
    input_dict: dict[int, str], nice_class: str, nice_class_title: str
) -> list[str]:
    strenum_lines = [
        f"class {nice_class}(StrEnum):\n",
        f'    """{nice_class_title}"""\n',
        "\n",
    ]

    extra_str_names = []
    for extra_str in list(EXTRA_STR_NAME.get(nice_class, {}).values()):
        if extra_str not in extra_str_names:
            extra_str_names.append(extra_str)

    deduped_original_list = [
        str_name
        for str_name in list(input_dict.values())
        if str_name not in extra_str_names
    ]

    for enumstr in deduped_original_list + extra_str_names:
        json_name = convert_name(enumstr)

        if nice_class == "NiceCardType":
            input_dict_reverse = {v: k for k, v in input_dict.items()}
            str_name = str(input_dict_reverse[enumstr])
        else:
            str_name = (
                STR_NAME_OVERRIDE.get(nice_class, {})
                .get(json_name, json_name)
                .removesuffix("_")
            )

        strenum_lines.append(f'    {json_name} = "{str_name}"\n')
    return strenum_lines


EXTRA_ENUM_DICT = {"NiceEventType": {21: "COMEBACK_CAMPAIGN"}}


def out_enumdict(
    input_dict: dict[int, str], nice_class: str, dict_name: str
) -> list[str]:
    strenumdict_lines = [f"{dict_name}: dict[int, {nice_class}] = {{\n"]
    for enumint, enumstr in (
        [
            (k, v)
            for k, v in input_dict.items()
            if k not in EXTRA_STR_NAME.get(nice_class, {})
        ]
        + list(EXTRA_STR_NAME.get(nice_class, {}).items())
        + list(EXTRA_ENUM_DICT.get(nice_class, {}).items())
    ):
        json_name = convert_name(enumstr)
        strenumdict_lines.append(f"    {enumint}: {nice_class}.{json_name},\n")
    strenumdict_lines.append("}\n")
    return strenumdict_lines


def cs_enums_to_lines(
    cs_enums: list[str],
    raw_class: str,
    nice_class: str,
    nice_class_title: str,
    dict_name: str,
) -> list[str]:
    enum_dict = enum_to_dict(cs_enums, raw_class)
    if raw_class == "DataValsType":
        return out_intenum(enum_dict, raw_class)
    else:
        return (
            out_intenum(enum_dict, raw_class)
            + ["\n"] * 2
            + out_strenum(enum_dict, nice_class, nice_class_title)
            + ["\n"] * 2
            + out_enumdict(enum_dict, nice_class, dict_name)
        )


def cs_enum_to_ts(cs_enums: list[str], raw_class: str, nice_class: str) -> list[str]:
    enum_dict = enum_to_dict(cs_enums, raw_class)
    ts_enum_lines = [f"export enum {nice_class} {{\n"]
    for enumstr in list(enum_dict.values()) + list(
        EXTRA_STR_NAME.get(nice_class, {}).values()
    ):
        json_name = convert_name(enumstr)
        str_name = (
            STR_NAME_OVERRIDE.get(nice_class, {})
            .get(json_name, json_name)
            .removesuffix("_")
        )
        ts_enum_lines.append(f'    {enumstr} = "{str_name}",\n')
    ts_enum_lines.append("}\n")
    return ts_enum_lines


ENUMS: list[tuple[str, str, str, str, str]] = [
    ("Gender.Type", "GenderType", "NiceGender", "Gender Enum", "GENDER_TYPE_NAME"),
    ("SvtType.Type", "SvtType", "NiceSvtType", "Servant Type Enum", "SVT_TYPE_NAME"),
    (
        "ServantEntity.FlagField",
        "SvtFlag",
        "NiceSvtFlag",
        "Servant Flag Enum",
        "SVT_FLAG_NAME",
    ),
    (
        "ServantEntity.FlagField",
        "SvtFlagOriginal",
        "NiceSvtFlagOriginal",
        "Original Servant Flag Enum",
        "SVT_FLAG_ORIGINAL_NAME",
    ),
    (
        "FuncList.TYPE",
        "FuncType",
        "NiceFuncType",
        "Function Type Enum",
        "FUNC_TYPE_NAME",
    ),
    (
        "Target.TYPE",
        "FuncTargetType",
        "NiceFuncTargetType",
        "Function Target Type Enum",
        "FUNC_TARGETTYPE_NAME",
    ),
    (
        "Target.FunctionApplyTargetType",
        "FuncApplyTargetType",
        "NiceFuncApplyTargetType",
        "Function Apply Target Type Enum",
        "FUNC_APPLY_TARGET_TYPE_NAME",
    ),
    ("BuffList.TYPE", "BuffType", "NiceBuffType", "Buff Type Enum", "BUFF_TYPE_NAME"),
    (
        "BuffList.ACTION",
        "BuffAction",
        "NiceBuffAction",
        "Buff Action Type Enum",
        "BUFF_ACTION_NAME",
    ),
    (
        "BuffList.LIMIT",
        "BuffLimit",
        "NiceBuffLimit",
        "Buff Limit Enum",
        "BUFF_LIMIT_NAME",
    ),
    (
        "DataVals.TYPE",
        "DataValsType",
        "NiceDataValsType",
        "DataVals Enum",
        "DATA_VALS_TYPE_NAME",
    ),
    (
        "ClassRelationOverwriteEntity.TYPE",
        "ClassRelationOverwriteType",
        "NiceClassRelationOverwriteType",
        "Class Relation Overwrite Type Enum",
        "CLASS_OVERWRITE_NAME",
    ),
    ("ItemType.Type", "ItemType", "NiceItemType", "Item Type Enum", "ITEM_TYPE_NAME"),
    ("Gift.Type", "GiftType", "NiceGiftType", "Gift Type Enum", "GIFT_TYPE_NAME"),
    ("ShopType.Type", "ShopType", "NiceShopType", "Shop Type Enum", "SHOP_TYPE_NAME"),
    ("PayType.Type", "PayType", "NicePayType", "Pay Type Enum", "PAY_TYPE_NAME"),
    (
        "GamePurchase.Type",
        "PurchaseType",
        "NicePurchaseType",
        "Purchase Type Enum",
        "PURCHASE_TYPE_NAME",
    ),
    (
        "BattleCommand.TYPE",
        "CardType",
        "NiceCardType",
        "Card Type Enum",
        "CARD_TYPE_NAME",
    ),
    (
        "CondType.Kind",
        "CondType",
        "NiceCondType",
        "Condition Type Enum",
        "COND_TYPE_NAME",
    ),
    (
        "VoiceCondType.Type",
        "VoiceCondType",
        "NiceVoiceCondType",
        "Voice Condition Type Enum",
        "VOICE_COND_NAME",
    ),
    (
        "SvtVoiceType.Type",
        "SvtVoiceType",
        "NiceSvtVoiceType",
        "Servant Voice Type Enum",
        "VOICE_TYPE_NAME",
    ),
    (
        "QuestEntity.enType",
        "QuestType",
        "NiceQuestType",
        "Quest Type Enum",
        "QUEST_TYPE_NAME",
    ),
    (
        "QuestEntity.ConsumeType",
        "QuestConsumeType",
        "NiceConsumeType",
        "Consume Type Enum",
        "QUEST_CONSUME_TYPE_NAME",
    ),
    (
        "QuestEntity.enAfterClear",
        "QuestAfterClearType",
        "NiceQuestAfterClearType",
        "Quest After Clear Enum",
        "QUEST_AFTER_CLEAR_NAME",
    ),
    (
        "QuestEntity.Flag",
        "QuestFlag",
        "NiceQuestFlag",
        "Quest Flag Enum",
        "Quest_FLAG_NAME",
    ),
    (
        "QuestGroupType.Type",
        "QuestGroupType",
        "NiceQuestGroupType",
        "Quest Group Type",
        "QUEST_GROUP_TYPE_NAME",
    ),
    (
        "StatusRank.Kind",
        "StatusRank",
        "NiceStatusRank",
        "Status Rank Enum",
        "STATUS_RANK_NAME",
    ),
    (
        "GameEventType.TYPE",
        "EventType",
        "NiceEventType",
        "Event Type Enum",
        "EVENT_TYPE_NAME",
    ),
    (
        "EventDetailEntity.Flag",
        "EventFlag",
        "NiceEventFlag",
        "Event Flag Enum",
        "EVENT_FLAG_NAME",
    ),
    (
        "EventAddEntity.OverwriteType",
        "EventOverwriteType",
        "NiceEventOverwriteType",
        "Event Overwrite Type Enum",
        "EVENT_OVERWRITE_TYPE_NAME",
    ),
    (
        "WarEntity.Flag",
        "WarEntityFlag",
        "NiceWarFlag",
        "War Flag Enum",
        "WAR_FLAG_NAME",
    ),
    (
        "WarEntity.StartType",
        "WarEntityStartType",
        "NiceWarStartType",
        "War Start Type Enum",
        "WAR_START_TYPE_NAME",
    ),
    (
        "WarAddEntity.WarOverwriteType",
        "WarOverwriteType",
        "NiceWarOverwriteType",
        "War Overwrite Type Enum",
        "WAR_OVERWRITE_TYPE_NAME",
    ),
    ("Ai.COND", "AiCond", "NiceAiCond", "AI Cond Enum", "AI_COND_NAME"),
    (
        "AiAct.TYPE",
        "AiActType",
        "NiceAiActType",
        "AI Act Type Enum",
        "AI_ACT_TYPE_NAME",
    ),
    (
        "AiAct.TARGET",
        "AiActTarget",
        "NiceAiActTarget",
        "AI Act Target Enum",
        "AI_ACT_TARGET_NAME",
    ),
    ("Ai.ACT_NUM", "AiActNum", "NiceAiActNum", "AI Act Num Enum", "AI_ACT_NUM_NAME"),
    (
        "MissionType.Type",
        "MissionType",
        "NiceMissionType",
        "Mission Type Enum",
        "MISSION_TYPE_NAME",
    ),
    (
        "RewardType.Type",
        "MissionRewardType",
        "NiceMissionRewardType",
        "Mission Reward Type Enum",
        "MISSION_REWARD_TYPE_NAME",
    ),
    (
        "MissionProgressType.Type",
        "MissionProgressType",
        "NiceMissionProgressType",
        "Mission Progress Type Enum",
        "MISSION_PROGRESS_TYPE_NAME",
    ),
    (
        "BoxGachaEntity.Flag",
        "BoxGachaFlag",
        "NiceLotteryFlag",
        "Event Lottery Flag",
        "EVENT_LOTTERY_FLAG_NAME",
    ),
    ("BgmEntity.Flag", "BgmFlag", "NiceBgmFlag", "Bgm Flag", "BGM_FLAG_NAME"),
    (
        "AtlasManager.FrameType",
        "SvtFrameType",
        "NiceSvtFrameType",
        "Servant Frame Type",
        "SERVANT_FRAME_TYPE_NAME",
    ),
    (
        "CommonConsumeEntity.CommonConsumeType",
        "CommonConsumeType",
        "NiceCommonConsumeType",
        "Common Consume Type",
        "COMMON_CONSUME_TYPE_NAME",
    ),
    (
        "EventRewardSceneEntity.Flag",
        "EventRewardSceneFlag",
        "NiceEventRewardSceneFlag",
        "Event Reward Scene Flag",
        "EVENT_REWARD_SCENE_FLAG",
    ),
    (
        "ConditionsInformation.TARGET",
        "AiCondTarget",
        "NiceAiCondTarget",
        "Ai Condition Target",
        "AI_COND_TARGET_NAME",
    ),
    (
        "ConditionsInformation.PARAMATER",
        "AiCondParameter",
        "NiceAiCondParameter",
        "Ai Condition Parameter",
        "AI_COND_PARAMETER_NAME",
    ),
    (
        "ConditionsInformation.REFINE",
        "AiRefineTarget",
        "NiceAiCondRefine",
        "Ai Condition Refine",
        "AI_COND_REFINE_NAME",
    ),
    (
        "ConditionsInformation.CHECK",
        "AiCheckTarget",
        "NiceAiCondCheck",
        "Ai Condition Check",
        "AI_COND_CHECK_NAME",
    ),
    (
        "TreasureDvcEntity.EffectFlag",
        "TreasureDeviceEffectFlag",
        "NiceTdEffectFlag",
        "Treasure Device Effect Flag",
        "TREASURE_DEVICE_EFFECT_FLAG_NAME",
    ),
    (
        "CombineAdjustTarget.TYPE",
        "CombineAdjustTargetType",
        "NiceCombineAdjustTarget",
        "Combine Adjust Target Type",
        "COMBINE_ADJUST_TARGET_TYPE_NAME",
    ),
    (
        "EventCombineEntity.CalcType",
        "EventCombineEntityCalcType",
        "NiceEventCombineCalc",
        "Event Combine Calc Type",
        "EVENT_COMBINE_CALC_TYPE_NAME",
    ),
    (
        "EventWorkType.Type",
        "EventWorkType",
        "NiceEventWorkType",
        "Event Fortification Work Type",
        "EVENT_WORK_TYPE_NAME",
    ),
    (
        "EventFortificationDataLogic.SvtType",
        "EventFortificationSvtType",
        "NiceEventFortificationSvtType",
        "Event Fortification Servant Type",
        "EVENT_FORTIFICATION_SVT_TYPE_NAME",
    ),
    (
        "EventTradeGoodsEntity.TradeGoodsBoardType",
        "EventTradeGoodsBoardType",
        "NiceEventTradeGoodsBoardType",
        "Event Trade Goods Board Type",
        "EVENT_TRADE_GOODS_BOARD_TYPE",
    ),
    (
        "ServantClassEntity.SupportGroupType",
        "ServantClassSupportGroupType",
        "NiceSvtClassSupportGroupType",
        "Servant Class Support Group Type",
        "SVT_CLASS_SUPPORT_GROUP_TYPE_NAME",
    ),
    (
        "Restriction.Type",
        "RestrictionType",
        "NiceRestrictionType",
        "Restriction Type",
        "RESTRICTION_TYPE_NAME",
    ),
    (
        "Restriction.RangeType",
        "RestrictionRangeType",
        "NiceRestrictionRangeType",
        "Restriction Range Type",
        "RESTRICTION_RANGE_TYPE_NAME",
    ),
    (
        "Frequency.Type",
        "FrequencyType",
        "NiceFrequencyType",
        "Frequency Type",
        "FREQUENCY_TYPE_NAME",
    ),
    (
        "ServantCardEntity.CommandCardAttackType",
        "CommandCardAttackType",
        "NiceCommandCardAttackType",
        "Command Card Attack Type",
        "COMMAND_CARD_ATK_TYPE_NAME",
    ),
    (
        "SpotAddEntity.SpotOverwriteType",
        "SpotOverwriteType",
        "NiceSpotOverwriteType",
        "Spot Overwrite Type",
        "SPOT_OVERWRITE_TYPE_NAME",
    ),
    (
        "BuffConvertEntity.ConvertType",
        "BuffConvertType",
        "NiceBuffConvertType",
        "Buff Convert Type",
        "BUFF_CONVERT_TYPE_NAME",
    ),
    (
        "BuffConvertEntity.BuffLimitType",
        "BuffConvertLimitType",
        "NiceBuffConvertLimitType",
        "Buff Convert Limit Type",
        "BUFF_CONVERT_LIMIT_TYPE_NAME",
    ),
    (
        "NpcServantFollowerEntity.FlagField",
        "NpcServantFollowerFlag",
        "NiceNpcServantFollowerFlag",
        "NPC Servant Follower Flag",
        "NPC_SERVANT_FOLLOWER_FLAG_NAME",
    ),
    (
        "ClassBoardSquareEntity.Flag",
        "ClassBoardSquareFlag",
        "NiceClassBoardSquareFlag",
        "Class Board Square Flag",
        "CLASS_BOARD_SQUARE_FLAG_NAME",
    ),
    (
        "ClassBoardSkillType",
        "ClassBoardSkillType",
        "NiceClassBoardSkillType",
        "Class Board Skill Type",
        "CLASS_BOARD_SKILL_TYPE_NAME",
    ),
    (
        "WarBoardStageLayoutEntity.Type",
        "WarBoardStageLayoutType",
        "NiceWarBoardStageSquareType",
        "War Board Stage Square Type",
        "WAR_BOARD_STAGE_SQUARE_TYPE_NAME",
    ),
    (
        "WarBoardTreasureComponent.Rarity",
        "WarBoardTreasureRarity",
        "NiceWarBoardTreasureRarity",
        "War Board Treasure Rarity",
        "WAR_BOARD_TREASURE_RARITY_NAME",
    ),
    (
        "BattleFieldEnvironmentData.GrantType",
        "BattleFieldEnvironmentDataGrantType",
        "NiceBattleFieldEnvironmentGrantType",
        "Battle Field Environment Grant Type",
        "BATTLE_ENVIRONMENT_GRANT_TYPE_NAME",
    ),
    (
        "ServantOverwriteEntity.ServantOverwriteType",
        "ServantOverwriteType",
        "NiceServantOverwriteType",
        "Servant Overwrite Type",
        "SERVANT_OVERWRITE_TYPE_NAME",
    ),
    (
        "GachaEntity.Flag",
        "GachaFlag",
        "NiceGachaFlag",
        "Gacha Flag",
        "GACHA_FLAG_NAME",
    ),
    (
        "EventServantEntity.TYPE",
        "EventSvtType",
        "NiceEventSvtType",
        "Event Svt Type",
        "EVENT_SVT_TYPE_NAME",
    ),
    (
        "BattleServantData.DEADTYPE",
        "SvtDeadType",
        "NiceSvtDeadType",
        "Svt Dead Type",
        "SVT_DEAD_TYPE_NAME",
    ),
    (
        "AiAllocationInfo.ApplySvtFlag",
        "AiAllocationSvtFlag",
        "NiceAiAllocationSvtFlag",
        "AI Allocation Svt Flag",
        "AI_ALLOCATION_SVT_FLAG_NAME",
    ),
    (
        "SvtMultiPortraitEntity.SceneOverwriteType",
        "SvtMultiPortraitSceneOverwriteType",
        "NiceSvtMultiPortraitType",
        "Svt Multi Portrait Scene Overwrite Type",
        "SVT_MULTI_PORTRAIT_SCENE_TYPE_NAME",
    ),
    (
        "NpcFollowerEntity.Flag",
        "NpcFollowerEntityFlag",
        "NiceNpcFollowerEntityFlag",
        "NPC Follower Flag",
        "NPC_FOLLOWER_FLAG_NAME",
    ),
    (
        "SvtAttri.TYPE",
        "SvtAttribute",
        "Attribute",
        "Svt Attribute",
        "ATTRIBUTE_NAME",
    ),
    (
        "BattlePointEntity.FlagType",
        "BattlePointFlag",
        "NiceBattlePointFlag",
        "Battle Point Flag",
        "BATTLE_POINT_FLAG_NAME",
    ),
    (
        "ItemTransitionType.Type",
        "ItemTransitionType",
        "NiceItemTransitionType",
        "Item Transition Type",
        "ITEM_TRANSITION_TYPE_NAME",
    ),
    (
        "ItemTransitionType.TargetValueType",
        "ItemTransitionTargetValue",
        "NiceItemTransitionTargetValue",
        "Item Transition Target Value",
        "ITEM_TRANSITION_TARGET_VALUE",
    ),
    (
        "WarReleaseEntity.WarDisplayType",
        "WarReleaseDisplayType",
        "NiceWarReleaseDisplayType",
        "War Release Display Type",
        "WAR_RELEASE_DISPLAY_TYPE_NAME",
    ),
    (
        "GainNpIndividualSum.GainIndividualTarget",
        "GainNpIndividualSumGainIndividualTarget",
        "NiceGainNpIndividualSumTarget",
        "Gain NP Individual Sum Target",
        "GAIN_NP_INDIVIDUAL_SUM_TARGET_NAME",
    ),
    (
        "SvtClassGroupType.TYPE",
        "SvtClassGroupType",
        "NiceSvtClassGroupType",
        "Svt Class Group Type",
        "SVT_CLASS_GROUP_TYPE_NAME",
    ),
    (
        "SvtClassAttri.TYPE",
        "SvtClassAttriType",
        "NiceSvtClassAttriType",
        "Svt Class Attri Type",
        "SVT_CLASS_ATTRI_TYPE_NAME",
    ),
    (
        "EventMissionCondDetailEntity.MissionCondType",
        "EventMissionCondDetailType",
        "NiceEventMissionCondDetailType",
        "Event Mission Cond Detail Type",
        "EVENT_MISSION_COND_DETAIL_TYPE_NAME",
    ),
    (
        "ServantCardAddEntity.POSITION_DAMAGE_RATES_SLIDE_TYPE",
        "SvtCardPositionDamageRatesSlideType",
        "NiceSvtCardPositionDamageRatesSlideType",
        "Servant Card Position Damage Rates Slide Type",
        "SVT_CARD_POSITION_DAMAGE_RATES_SLIDE_TYPE_NAME",
    ),
    (
        "QuestExtensionEntity.QuestSubType",
        "QuestExtensionSubType",
        "NiceQuestExtensionSubType",
        "Quest Extension Sub Type",
        "QUEST_EXTENSION_SUB_TYPE_NAME",
    ),
    (
        "BattleBranchSkillInfoData.CondBranchType",
        "BattleBranchSkillCondBranchType",
        "NiceBattleBranchSkillCondBranchType",
        "Battle Branch Skill Cond Branch Type",
        "BATTLE_BRANCH_SKILL_COND_BRANCH_TYPE_NAME",
    ),
    (
        "Target.FunctionTriggerActorTargetFlag",
        "FuncTriggerActorTargetFlag",
        "NiceFuncTriggerActorTargetFlag",
        "Function Trigger Actor Target Flag",
        "FUNC_TRIGGER_ACTOR_TARGET_FLAG_NAME",
    ),
    # Below is only for tracking now.
    (
        "BuffList.CONDITIONS",
        "BuffConditionType",
        "NiceBuffConditionType",
        "Condition Type for Conditional Battle Buff",
        "BUFF_CONDITION_TYPE_NAME",
    ),
    (
        "BuffList.ConditionTargetType",
        "BuffConditionTargetType",
        "NiceBuffConditionTargetType",
        "Buff Condition Target Type",
        "BUFF_CONDITION_TARGET_TYPE_NAME",
    ),
    (
        "QuestAfterAction.COMMAND",
        "QuestAfterActionCommand",
        "NiceQuestAfterActionCommand",
        "Quest After Action Command",
        "QUEST_AFTER_ACTION_COMMAND_NAME",
    ),
    (
        "UserServantEntity.StatusFlag",
        "UserSvtStatusFlag",
        "NiceUserSvtStatusFlag",
        "User Servant Status Flag",
        "USER_SVT_STATUS_FLAG_NAME",
    ),
    (
        "BattleBuffData.BuffData.FieldBuffApplyTargetType",
        "FieldBuffApplyTargetType",
        "NiceFieldBuffApplyTargetType",
        "Field Buff Apply Target Type",
        "FIELD_BUFF_APPLY_TARGET_TYPE_NAME",
    ),
    (
        "CollectionStatus.Kind",
        "SvtCollectionStatus",
        "NiceSvtCollectionStatus",
        "Servant Collection Status",
        "SVT_COLLECTION_STATUS_NAME",
    ),
    (
        "UserStatusFlag.Kind",
        "UserStatusFlagKind",
        "NiceUserStatusFlagKind",
        "User Status Flag Kind",
        "USER_STATUS_FLAG_KIND_NAME",
    ),
    (
        "BattleScriptAction.Type",
        "BattleScriptActionType",
        "NiceBattleScriptActionType",
        "Battle Script Action Type",
        "BATTLE_SCRIPT_ACTION_TYPE_NAME",
    ),
    (
        "BattleScriptAction.ActorType",
        "BattleScriptActionActorType",
        "NiceBattleScriptActionActorType",
        "Battle Script Action Actor Type",
        "BATTLE_SCRIPT_ACTION_ACTOR_TYPE_NAME",
    ),
    (
        "UserQuestEntity.StatusFlag",
        "UserQuestStatusFlag",
        "NiceUserQuestStatusFlag",
        "User Quest Status Flag",
        "USER_QUEST_STATUS_FLAG_NAME",
    ),
    (
        "EventStatus.Type",
        "EventStatusType",
        "NiceEventStatusType",
        "Event Status Type",
        "EVENT_STATUS_TYPE_NAME",
    ),
    (
        "OpeningMovieEntity.Flag",
        "OpeningMovieFlag",
        "NiceOpeningMovieFlag",
        "Opening Movie Flag",
        "OPENING_MOVIE_FLAG_NAME",
    ),
    (
        "OpeningMovieEntity.MaterialPosType",
        "OpeningMovieMaterialPosType",
        "NiceOpeningMovieMaterialPosType",
        "Opening Movie Material Position Type",
        "OPENING_MOVIE_MATERIAL_POS_TYPE_NAME",
    ),
    (
        "OpeningMovieMaster.Timing",
        "OpeningMovieTiming",
        "NiceOpeningMovieTiming",
        "Opening Movie Timing",
        "OPENING_MOVIE_TIMING_NAME",
    ),
]


ENUM_DECLARATION = re.compile(
    r"^(?:(?:public|private|internal|protected|file)\s+)*enum\s+(\S+)\s*$"
)
TRACKED_ENUMS: set[str] = {enum[0] for enum in ENUMS}


def main(dump_path: str, gameenums_path: str, typescript_path: str = "") -> None:
    print(f"Reading {dump_path} ...")
    with open(dump_path, "r", encoding="utf-8") as fp:
        lines = fp.readlines()

    all_cs_enums: dict[str, list[str]] = {}
    enum_lines: list[str] = []
    in_recording_signature = ""
    in_recording_mode = False

    for line in lines:
        if not in_recording_mode:
            match = ENUM_DECLARATION.match(line.strip())
            if match and match.group(1) in TRACKED_ENUMS:
                in_recording_signature = match.group(1)
                print(f"Found {in_recording_signature}")
                enum_lines = []
                in_recording_mode = True
                continue
        elif line.startswith("}"):
            all_cs_enums[in_recording_signature] = enum_lines
            in_recording_mode = False
            continue
        else:
            if "public const" in line:
                enum_lines.append(line.strip())

    not_found = TRACKED_ENUMS - all_cs_enums.keys()
    for not_found_enum in not_found:
        print(f"Can't find {not_found_enum}")

    python_lines = [
        "# This file is auto-generated by extract_enums.py in the scripts folder.\n",
        "# You shouldn't edit this file directly.\n",
        "\n",
        "\n",
        "from enum import IntEnum, StrEnum\n",
        "\n",
        "\n",
    ]
    for cs_enum, raw_class, nice_class, nice_class_title, dict_name in ENUMS:
        python_lines += cs_enums_to_lines(
            all_cs_enums[cs_enum], raw_class, nice_class, nice_class_title, dict_name
        )
        if cs_enum != ENUMS[-1][0]:
            python_lines += ["\n"] * 2

    print(f"Writing {gameenums_path} ...")
    with open(gameenums_path, "w", encoding="utf-8", newline="") as fp:
        blacked = format_str("".join(python_lines), mode=FileMode())
        fp.writelines(blacked)

    if typescript_path:
        ts_lines: list[str] = []
        for cs_enum, raw_class, nice_class, *_ in ENUMS:
            ts_lines += cs_enum_to_ts(all_cs_enums[cs_enum], raw_class, nice_class)
            if cs_enum != ENUMS[-1][0]:
                ts_lines.append("\n")

        print(f"Writing {typescript_path} ...")
        with open(typescript_path, "w", encoding="utf-8", newline="") as fp:
            fp.writelines(ts_lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract enums valus from the dump.cs file."
    )
    parser.add_argument("input", type=str, help="Path to the dump.cs file")
    parser.add_argument("output", type=str, help="Path to the gameenums.py file")
    parser.add_argument(
        "--typescript",
        "-ts",
        type=str,
        help="Write a typescript enum file",
        required=False,
        default="",
    )
    args = parser.parse_args()

    main(args.input, args.output, args.typescript)
