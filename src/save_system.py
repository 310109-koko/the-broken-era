"""版本化 JSON 存檔；先驗證完整資料，再以同目錄原子取代寫入。"""
from dataclasses import asdict, dataclass
import json
import math
import os
from pathlib import Path
import random
import tempfile
from typing import Any

from .buildings import BUILDING_TYPES, Building
from .city import City
from .countries import Nation, WorldDiplomacy
from .economy import MarketState
from .events import EVENTS_BY_KEY, GameEvent
from .population import Resident
from .resources import RESOURCE_NAMES
from .technology import TECHNOLOGIES

SAVE_VERSION = 1


class SaveFormatError(ValueError):
    """存檔格式、版本或資料內容不支援。"""


@dataclass
class LoadedGame:
    city: City
    world: WorldDiplomacy
    market: MarketState
    rng_state: tuple[Any, ...]
    pending_event: GameEvent | None


def _expect_dict(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SaveFormatError(f"{label}必須是物件。")
    return value


def _expect_list(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise SaveFormatError(f"{label}必須是陣列。")
    return value


def _expect_number(value: Any, label: str, *, minimum: float = 0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SaveFormatError(f"{label}必須是數值。")
    if not math.isfinite(value) or value < minimum:
        raise SaveFormatError(f"{label}超出有效範圍。")
    return float(value)


def _to_lists(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_to_lists(item) for item in value]
    if isinstance(value, list):
        return [_to_lists(item) for item in value]
    return value


def _to_tuples(value: Any) -> Any:
    if isinstance(value, list):
        return tuple(_to_tuples(item) for item in value)
    return value


def _city_payload(city: City) -> dict[str, Any]:
    return {
        "name": city.name,
        "day": city.day,
        "resources": city.resources,
        "residents": [asdict(resident) for resident in city.residents],
        "buildings": [asdict(building) for building in city.buildings],
        "defense_posture": city.defense_posture,
        "stability": city.stability,
        "rationing_days": city.rationing_days,
        "drought_days": city.drought_days,
        "drought_penalty": city.drought_penalty,
        "sick_residents": city.sick_residents,
        "epidemic_days": city.epidemic_days,
        "last_event_day": city.last_event_day,
        "technology_modifiers": city.technology_modifiers,
        "researched_technologies": sorted(city.researched_technologies),
        "active_research": city.active_research,
        "research_days_remaining": city.research_days_remaining,
        "last_report": city.last_report,
    }


def _world_payload(world: WorldDiplomacy) -> dict[str, Any]:
    return {
        "nations": [asdict(nation) for nation in world.nations],
        "relations": [
            {"first": pair[0], "second": pair[1], "score": score}
            for pair, score in sorted(world.relations.items())
        ],
        "player_relations": world.player_relations,
        "treaties": world.treaties,
        "threats": world.threats,
        "turn_log": world.turn_log,
    }


def save_game(path: str | Path, city: City, world: WorldDiplomacy,
              market: MarketState, rng: random.Random,
              pending_event: GameEvent | None = None) -> None:
    """將完整遊戲狀態寫成 UTF-8 JSON，避免中斷時留下半份正式存檔。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": SAVE_VERSION,
        "city": _city_payload(city),
        "world": _world_payload(world),
        "market": {"prices": market.prices},
        "rng_state": _to_lists(rng.getstate()),
        "pending_event": pending_event.key if pending_event else None,
    }
    temp_path: Path | None = None
    try:
        # 暫存檔與目標檔置於同一資料夾，確保 replace 是同磁碟原子操作。
        fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp",
                                         dir=target.parent)
        temp_path = Path(temp_name)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, target)
    except Exception:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        raise


def _decode_city(data: Any) -> City:
    row = _expect_dict(data, "城市")
    day = row.get("day")
    if isinstance(day, bool) or not isinstance(day, int) or day < 1:
        raise SaveFormatError("遊戲日期無效。")
    resources = _expect_dict(row.get("resources"), "城市資源")
    if set(resources) != set(RESOURCE_NAMES):
        raise SaveFormatError("城市資源欄位缺漏或包含未知資源。")
    stock = {name: _expect_number(resources.get(name, 0), name) for name in RESOURCE_NAMES}

    residents: list[Resident] = []
    # for 迴圈逐位還原居民資料，避免缺欄或錯誤型別進入遊戲狀態。
    for item in _expect_list(row.get("residents"), "居民"):
        resident = _expect_dict(item, "居民資料")
        needs = _expect_dict(resident.get("needs", {}), "居民需求")
        residents.append(Resident(
            name=str(resident["name"]), occupation=str(resident["occupation"]),
            age=int(resident["age"]), needs={key: _expect_number(value, "居民需求")
                                             for key, value in needs.items()},
            hungry_days=int(resident.get("hungry_days", 0)),
            homeless_days=int(resident.get("homeless_days", 0)),
            days_lived=int(resident.get("days_lived", 0)),
        ))

    buildings: list[Building] = []
    # for 迴圈驗證建築種類、座標及等級後重建物件，保留工作分派狀態。
    for item in _expect_list(row.get("buildings"), "建築"):
        building = _expect_dict(item, "建築資料")
        kind = str(building.get("kind", ""))
        tile = _expect_list(building.get("tile"), "建築座標")
        if kind not in BUILDING_TYPES or len(tile) != 2:
            raise SaveFormatError("建築種類或座標無效。")
        if any(isinstance(coordinate, bool) or not isinstance(coordinate, int) for coordinate in tile):
            raise SaveFormatError("建築座標必須是整數。")
        level = int(building.get("level", 0))
        workers = int(building.get("workers_assigned", 0))
        if level < 1 or workers < 0:
            raise SaveFormatError("建築等級或工作人數無效。")
        buildings.append(Building(kind, (tile[0], tile[1]), level, workers))

    modifiers = _expect_dict(row.get("technology_modifiers", {}), "科技效果")
    for value in modifiers.values():
        _expect_number(value, "科技效果", minimum=-100)
    researched = set(_expect_list(row.get("researched_technologies", []), "已完成科技"))
    if researched - set(TECHNOLOGIES):
        raise SaveFormatError("存檔包含未知科技。")
    active = row.get("active_research")
    remaining = int(row.get("research_days_remaining", 0))
    if active is not None and (active not in TECHNOLOGIES or remaining < 1):
        raise SaveFormatError("目前研究資料無效。")
    if active is None and remaining != 0:
        raise SaveFormatError("沒有進行中的研究，但剩餘日數不為零。")
    drought_days = int(row.get("drought_days", 0))
    drought_penalty = _expect_number(row.get("drought_penalty", 0.0), "旱災減產")
    if drought_days < 0 or drought_penalty > 1 or (drought_days == 0) != (drought_penalty == 0):
        raise SaveFormatError("旱災持續時間或減產比例無效。")
    sick_residents = int(row.get("sick_residents", 0))
    epidemic_days = int(row.get("epidemic_days", 0))
    if (sick_residents < 0 or sick_residents > len(residents) or epidemic_days < 0
            or (sick_residents == 0) != (epidemic_days == 0)):
        raise SaveFormatError("疫情病患數或持續時間無效。")
    report = _expect_list(row.get("last_report", []), "每日紀事")
    city = City(
        name=str(row.get("name", "灰燼邊城")), day=day, resources=stock,
        residents=[], buildings=[],
        defense_posture=str(row.get("defense_posture", "日常")),
        stability=max(0, min(100, int(row.get("stability", 65)))),
        rationing_days=max(0, int(row.get("rationing_days", 0))),
        drought_days=drought_days,
        drought_penalty=drought_penalty,
        sick_residents=sick_residents,
        epidemic_days=epidemic_days,
        last_event_day=max(0, int(row.get("last_event_day", 0))),
        technology_modifiers=dict(modifiers), researched_technologies=researched,
        active_research=active, research_days_remaining=remaining,
        last_report=[str(item) for item in report],
    )
    # City.__post_init__ 會重派工作；讀檔後覆回存檔中的居民與建築，以保留原職業和工人配置。
    city.residents = residents
    city.buildings = buildings
    return city


def _decode_world(data: Any) -> WorldDiplomacy:
    row = _expect_dict(data, "世界")
    nations: list[Nation] = []
    # for 迴圈還原各國屬性和庫存，維持外交與跨國交易的一致性。
    for item in _expect_list(row.get("nations"), "國家"):
        nation = _expect_dict(item, "國家資料")
        resources = _expect_dict(nation.get("resources", {}), "國家資源")
        if set(resources) - set(RESOURCE_NAMES):
            raise SaveFormatError("國家包含未知資源。")
        nations.append(Nation(
            name=str(nation["name"]), economy=int(nation["economy"]),
            military=int(nation["military"]), diplomacy=int(nation["diplomacy"]),
            trade_focus=int(nation["trade_focus"]), expansionism=int(nation["expansionism"]),
            terrain=str(nation["terrain"]),
            resources={key: _expect_number(value, "國家資源") for key, value in resources.items()},
            capital=str(nation.get("capital", "")), last_action=str(nation.get("last_action", "整頓內政")),
        ))
    names = {nation.name for nation in nations}
    if len(names) != len(nations):
        raise SaveFormatError("國家名稱重複。")
    relations: dict[tuple[str, str], int] = {}
    # for 迴圈還原國家雙邊關係，並拒絕指向不存在國家的資料。
    for item in _expect_list(row.get("relations"), "國家關係"):
        relation = _expect_dict(item, "關係資料")
        pair = (str(relation.get("first", "")), str(relation.get("second", "")))
        if pair[0] not in names or pair[1] not in names or pair[0] == pair[1]:
            raise SaveFormatError("國家關係對象無效。")
        relations[tuple(sorted(pair))] = int(relation["score"])
    player_relations = _expect_dict(row.get("player_relations"), "玩家外交關係")
    treaties = _expect_dict(row.get("treaties"), "外交條約")
    threats = _expect_dict(row.get("threats"), "邊境威脅")
    if any(set(mapping) != names for mapping in (player_relations, treaties, threats)):
        raise SaveFormatError("外交資料必須完整對應所有國家。")
    expected_relations = len(nations) * (len(nations) - 1) // 2
    if len(relations) != expected_relations:
        raise SaveFormatError("國家雙邊關係資料不完整。")
    return WorldDiplomacy(
        nations=nations, relations=relations,
        player_relations={key: int(value) for key, value in player_relations.items()},
        treaties={key: str(value) for key, value in treaties.items()},
        threats={key: int(value) for key, value in threats.items()},
        turn_log=[str(item) for item in _expect_list(row.get("turn_log", []), "外交紀事")],
    )


def load_game(path: str | Path) -> LoadedGame:
    """驗證版本與所有核心資料後還原遊戲；損壞檔不會改動目前遊戲。"""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise SaveFormatError("存檔不是有效的 UTF-8 JSON。") from error
    root = _expect_dict(payload, "存檔")
    if type(root.get("version")) is not int or root.get("version") != SAVE_VERSION:
        raise SaveFormatError(f"不支援的存檔版本：{root.get('version')}。")
    try:
        city = _decode_city(root.get("city"))
        world = _decode_world(root.get("world"))
        market_data = _expect_dict(root.get("market"), "市場")
        prices = _expect_dict(market_data.get("prices"), "市場價格")
        if set(prices) != set(RESOURCE_NAMES):
            raise SaveFormatError("市場價格欄位缺漏或包含未知資源。")
        if set(prices) - set(RESOURCE_NAMES):
            raise SaveFormatError("市場包含未知資源。")
        market = MarketState(prices={
            key: _expect_number(value, "市場價格", minimum=0.001)
            for key, value in prices.items()
        })
        event_key = root.get("pending_event")
        if event_key is not None and event_key not in EVENTS_BY_KEY:
            raise SaveFormatError("待處理事件不存在。")
        rng_state = _to_tuples(root.get("rng_state"))
        # 使用暫存 RNG 驗證狀態格式，避免錯誤存檔破壞執行中的亂數產生器。
        random.Random().setstate(rng_state)
    except SaveFormatError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise SaveFormatError("存檔內容缺漏或資料格式錯誤。") from error
    return LoadedGame(city, world, market, rng_state,
                      EVENTS_BY_KEY[event_key] if event_key is not None else None)
