"""依城市狀態抽取事件，並以玩家選項結算資源與民心。"""
from dataclasses import dataclass
import random

from .buildings import Building
from .city import City
from .countries import WorldDiplomacy
from .population import food_demand
from .resources import add, spend


@dataclass(frozen=True)
class EventOption:
    key: str
    label: str
    costs: dict[str, float]
    gains: dict[str, float]
    stability_delta: int
    result: str
    ration_days: int = 0
    drought_days: int = 0
    drought_penalty: float = 0.0
    sick_count: int = 0
    epidemic_days: int = 0


@dataclass(frozen=True)
class GameEvent:
    key: str
    title: str
    description: str
    options: tuple[EventOption, ...]


CARAVAN = GameEvent(
    key="caravan",
    title="商隊抵達",
    description="一支北境商隊帶著糧食和木材來到灰燼邊城，商人正等候王室開價。",
    options=(
        EventOption("buy_food", "購買糧食 20（黃金 -8）", {"黃金": 8}, {"糧食": 20}, 1,
                    "你以 8 枚黃金向商隊買下糧食，城中存糧增加 20。"),
        EventOption("sell_wood", "出售木材 10（黃金 +12）", {"木材": 10}, {"黃金": 12}, 0,
                    "商隊買下 10 單位木材，國庫收入 12 枚黃金。"),
        EventOption("dismiss", "婉拒交易", {}, {}, 0, "你婉拒這次交易，商隊在日落前離開。"),
    ),
)

RAIDERS = GameEvent(
    key="raiders",
    title="邊境劫掠",
    description="守衛發現一夥劫掠者正逼近城外的木材車隊。你要調度軍需，還是保存實力？",
    options=(
        EventOption("pay_guard", "支付守衛軍餉（黃金 -8）", {"黃金": 8}, {}, 3,
                    "守衛獲得增援，成功護送車隊返回；民心提升。"),
        EventOption("mobilize", "召集民兵（糧食 -12）", {"糧食": 12}, {}, 1,
                    "民兵守住城外道路，糧食 -12。"),
        EventOption("yield_wood", "交出木材 8，避免傷亡", {"木材": 8}, {}, -1,
                    "你交出 8 單位木材換取和平，城民免於傷亡。"),
        EventOption("retreat", "下令守軍撤回城內（民心 -6）", {}, {}, -6,
                    "守軍撤回城內，避免正面衝突，但城民對王室的信任下降。"),
    ),
)

SHORTAGE = GameEvent(
    key="shortage",
    title="糧倉告急",
    description="存糧已接近短期口糧需求。商人願意提供緊急補給，工匠也能協助開倉調度。",
    options=(
        EventOption("buy_reserve", "向商人購糧 24（黃金 -10）", {"黃金": 10}, {"糧食": 24}, 2,
                    "你以 10 枚黃金購得 24 單位糧食，緩解了眼前短缺。"),
        EventOption("open_silo", "動用木料修復舊糧窖（木材 -5，糧食 +12）",
                    {"木材": 5}, {"糧食": 12}, 1,
                    "工匠修復舊糧窖，找回 12 單位封存糧食。"),
        EventOption("ration", "發布三日配給令（民心 -4）", {}, {}, -4,
                    "你發布三日配給令，口糧需求暫減 25%，城中民心略受影響。",
                    ration_days=3),
    ),
)

REBELLION = GameEvent(
    key="rebellion",
    title="城中民變",
    description="糧價與連日徵調引發城民不滿，集會已聚集在王城廣場。你的處置會影響城市穩定。",
    options=(
        EventOption("relief_grain", "開倉發糧 18（民心 +10）", {"糧食": 18}, {}, 10,
                    "你下令開倉賑濟，集會逐漸散去，城市穩定度提升。"),
        EventOption("relief_gold", "以黃金補助街區 8（民心 +6）", {"黃金": 8}, {}, 6,
                    "王室補助安撫了幾個街區，緊張局勢暫時緩和。"),
        EventOption("refuse", "拒絕讓步（民心 -8）", {}, {}, -8,
                    "你拒絕讓步，集會散去，但民眾對王室更加不滿。"),
    ),
)

DROUGHT = GameEvent(
    key="drought",
    title="北境旱災",
    description="數週未雨，田地龜裂，農人請求王室援助。修渠能減輕減產，但仍需一些時日才能恢復。",
    options=(
        EventOption("build_canal", "修築引水渠（木材 -10、石材 -6）", {"木材": 10, "石材": 6},
                    {}, 2, "工匠開始修築引水渠；旱害減產降低，仍會持續兩日。",
                    drought_days=2, drought_penalty=0.1),
        EventOption("endure_drought", "承受歉收（民心 -2）", {}, {}, -2,
                    "你暫緩工程，農田將在乾旱中減產三日。",
                    drought_days=3, drought_penalty=0.35),
    ),
)

EPIDEMIC = GameEvent(
    key="epidemic",
    title="灰熱病蔓延",
    description="城內出現高燒與咳嗽病例。醫師請求隔離病患，避免疫情擴大。",
    options=(
        EventOption("isolate", "隔離病患（民心 -3）", {}, {}, -3,
                    "病患移入隔離所；疫情再持續兩日。", sick_count=5, epidemic_days=2),
        EventOption("treat", "購買藥材治療（黃金 -12）", {"黃金": 12}, {}, 1,
                    "醫師以藥材治療病患；疫情持續一日。", sick_count=3, epidemic_days=1),
        EventOption("ignore", "暫不處置（民心 -1）", {}, {}, -1,
                    "病例仍在城中傳播；疫情持續四日。", sick_count=8, epidemic_days=4),
    ),
)

EVENTS_BY_KEY = {event.key: event for event in
                 (CARAVAN, RAIDERS, SHORTAGE, REBELLION, DROUGHT, EPIDEMIC)}


def roll_daily_event(city: City, rng: random.Random,
                     world: WorldDiplomacy | None = None) -> GameEvent | None:
    """按條件和機率抽取至多一件事件；新事件間隔至少三個遊戲日。"""
    if city.day - city.last_event_day < 3:
        return None

    food_warning = food_demand(city.residents) * 2
    # 事件候選依糧食危機、邊境防衛與市場條件排序；僅遍歷目前符合條件的事件。
    border_threat = max(world.threats.values(), default=0) if world else 0
    raid_chance = min(0.65, 0.08 + border_threat / 200)
    candidates: list[tuple[bool, float, GameEvent]] = [
        (city.resources.get("糧食", 0) <= food_warning, 0.22, SHORTAGE),
        (city.day >= 4 and city.stability < 35, 0.18, REBELLION),
        (city.day >= 5 and any(building.kind == "農田" for building in city.buildings),
         0.08, DROUGHT),
        (city.day >= 7 and (city.defense_score < 12 or border_threat >= 25),
         raid_chance, RAIDERS),
        (any(building.kind == "市場" for building in city.buildings), 0.10, CARAVAN),
        (city.day >= 8 and city.population >= 12, 0.06, EPIDEMIC),
    ]
    for eligible, chance, event in candidates:
        if eligible and rng.random() < chance:
            city.last_event_day = city.day
            return event
    return None


def resolve_event(city: City, event: GameEvent, option_key: str) -> tuple[bool, str]:
    """原子支付選項成本，再套用效果；資源不足時保留事件等待玩家選擇。"""
    option = next((item for item in event.options if item.key == option_key), None)
    if option is None:
        return False, "找不到這項事件選擇。"
    if not spend(city.resources, option.costs):
        return False, "資源不足，無法採取這項行動。"
    # for 迴圈將通過支付檢查的事件獎勵加回城市庫存，避免成本與獎勵部分套用。
    for resource, amount in option.gains.items():
        add(city.resources, resource, amount)
    city.stability = max(0, min(100, city.stability + option.stability_delta))
    city.rationing_days = max(city.rationing_days, option.ration_days)
    city.drought_days = max(city.drought_days, option.drought_days)
    city.drought_penalty = max(city.drought_penalty, option.drought_penalty)
    city.sick_residents = min(city.population, city.sick_residents + option.sick_count)
    city.epidemic_days = max(city.epidemic_days, option.epidemic_days)
    return True, option.result
