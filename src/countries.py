"""世界國家與遊戲中的外交狀態資料。"""
from dataclasses import dataclass, field


@dataclass
class Nation:
    name: str
    economy: int
    military: int
    diplomacy: int
    trade_focus: int
    expansionism: int
    terrain: str
    resources: dict[str, float] = field(default_factory=dict)
    capital: str = ""
    last_action: str = "整頓內政"


@dataclass
class WorldDiplomacy:
    nations: list[Nation]
    relations: dict[tuple[str, str], int]
    player_relations: dict[str, int]
    treaties: dict[str, str]
    threats: dict[str, int]
    turn_log: list[str] = field(default_factory=list)


def create_world() -> WorldDiplomacy:
    """建立七個各具經濟、軍事和外交取向的鄰近國家。"""
    nations = [
        Nation("燼冠公國", 62, 72, 44, 38, 76, "荒地", {"鐵礦": 45, "糧食": 32}, "灰燼堡"),
        Nation("霜河聯邦", 78, 48, 73, 82, 26, "河谷", {"糧食": 70, "木材": 34}, "霜河城"),
        Nation("綠脊部族盟", 47, 81, 39, 53, 69, "森林", {"木材": 72, "糧食": 42}, "靜木圍"),
        Nation("金港自由城", 91, 36, 84, 95, 18, "海港", {"黃金": 88, "石材": 28}, "琥珀港"),
        Nation("赤谷王領", 69, 76, 51, 42, 58, "山谷", {"石材": 60, "鐵礦": 52}, "赤嶺城"),
        Nation("玻璃荒原同盟", 55, 65, 61, 48, 64, "荒原", {"鐵礦": 68, "黃金": 44}, "鏡砂城"),
        Nation("曙光神殿國", 73, 54, 92, 59, 22, "高原", {"糧食": 46, "黃金": 55}, "曙光城"),
    ]
    # for 迴圈確保每個國家都能以黃金完成跨國交易，即使其主力物產不是黃金。
    for nation in nations:
        nation.resources.setdefault("黃金", 35.0)

    relations: dict[tuple[str, str], int] = {}
    rivalries = {
        frozenset(("燼冠公國", "赤谷王領")),
        frozenset(("綠脊部族盟", "玻璃荒原同盟")),
    }
    # 巢狀 for 逐對初始化國家關係，每一組只計算一次並保持雙向好感一致。
    for index, nation in enumerate(nations):
        for other in nations[index + 1:]:
            score = 28 + (nation.diplomacy + other.diplomacy) // 12
            if frozenset((nation.name, other.name)) in rivalries:
                score -= 30
            relations[tuple(sorted((nation.name, other.name)))] = max(-60, min(80, score))

    player_relations: dict[str, int] = {}
    treaties: dict[str, str] = {}
    threats: dict[str, int] = {}
    # for 迴圈為每個國家建立玩家關係、條約和邊境威脅的初始狀態。
    for nation in nations:
        player_relations[nation.name] = 12
        treaties[nation.name] = "無"
        threats[nation.name] = 0
    return WorldDiplomacy(
        nations=nations,
        relations=relations,
        player_relations=player_relations,
        treaties=treaties,
        threats=threats,
    )
