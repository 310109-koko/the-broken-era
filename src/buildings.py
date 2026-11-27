"""可建造建築規格、地形限制、生產、維護與升級。"""
from dataclasses import dataclass
from .resources import add, spend


@dataclass(frozen=True)
class BuildingSpec:
    name: str
    costs: dict[str, float]
    production: dict[str, float]
    maintenance: dict[str, float]
    workers: int
    terrains: tuple[str, ...]


@dataclass
class Building:
    kind: str
    tile: tuple[int, int]
    level: int = 1
    workers_assigned: int = 0

    @property
    def spec(self) -> BuildingSpec:
        return BUILDING_TYPES[self.kind]

    @property
    def workers_required(self) -> int:
        return self.spec.workers * self.level


BUILDING_TYPES: dict[str, BuildingSpec] = {
    "農田": BuildingSpec("農田", {"木材": 18, "石材": 4}, {"糧食": 14}, {"黃金": 0.2}, 4, ("草地",)),
    "伐木場": BuildingSpec("伐木場", {"木材": 12, "石材": 3}, {"木材": 5}, {"黃金": 0.15}, 3, ("森林",)),
    "採石場": BuildingSpec("採石場", {"木材": 16, "石材": 5}, {"石材": 4}, {"黃金": 0.15}, 3, ("山地",)),
    "鐵礦場": BuildingSpec("鐵礦場", {"木材": 20, "石材": 8}, {"鐵礦": 2.5}, {"黃金": 0.25}, 4, ("山地",)),
    "住宅": BuildingSpec("住宅", {"木材": 24, "石材": 10}, {}, {"木材": 0.15}, 0, ("草地", "荒地")),
    "兵營": BuildingSpec("兵營", {"木材": 28, "石材": 18, "鐵礦": 6}, {}, {"糧食": 1.0}, 3, ("草地", "荒地")),
    "醫院": BuildingSpec("醫院", {"木材": 24, "石材": 22, "黃金": 8}, {}, {"黃金": 0.4}, 2, ("草地", "荒地")),
    "市場": BuildingSpec("市場", {"木材": 22, "石材": 14, "黃金": 8}, {}, {"黃金": 0.25}, 2, ("草地", "荒地")),
}

# 從規格表挑選已接上遊戲效果的建築，避免 UI 顯示尚未實作的選項。
# 生成式迴圈從規格表挑選目前已實作的建築，避免 UI 顯示尚未接上功能的選項。
ACTIVE_BUILDINGS = {kind: BUILDING_TYPES[kind] for kind in (
    "農田", "伐木場", "採石場", "鐵礦場", "住宅", "兵營", "醫院", "市場",
)}


def building_at(buildings: list[Building], tile: tuple[int, int]) -> Building | None:
    """尋找指定地圖格上的建築。"""
    # for 迴圈逐棟比對座標，用於建造佔地檢查和升級目標查找。
    for building in buildings:
        if building.tile == tile:
            return building
    return None


def construction_error(kind: str, tile: tuple[int, int], terrain: str,
                       buildings: list[Building]) -> str | None:
    """驗證建築種類、地形與格位；回傳錯誤文字供 UI 顯示。"""
    spec = BUILDING_TYPES.get(kind)
    if spec is None:
        return "找不到這種建築。"
    if kind not in ACTIVE_BUILDINGS:
        return f"{kind}會在其所屬遊戲系統完成後開放。"
    if terrain not in spec.terrains:
        allowed = "、".join(spec.terrains)
        return f"{kind}只能建在{allowed}。"
    if building_at(buildings, tile) is not None:
        return "這個地圖格已經有建築。"
    return None


def construct(kind: str, tile: tuple[int, int], terrain: str,
              buildings: list[Building], inventory: dict[str, float],
              modifiers: dict[str, float] | None = None) -> tuple[Building | None, str]:
    """通過檢查並支付成本後建造，資源不足時不改變城市。"""
    error = construction_error(kind, tile, terrain, buildings)
    if error:
        return None, error
    spec = BUILDING_TYPES[kind]
    discount = max(0.0, min(0.5, (modifiers or {}).get("建造成本折扣", 0.0)))
    costs = {resource: amount * (1.0 - discount) for resource, amount in spec.costs.items()}
    if not spend(inventory, costs):
        return None, f"資源不足，無法建造{kind}。"
    building = Building(kind=kind, tile=tile)
    buildings.append(building)
    return building, f"已在地圖上建造{kind}。"


def upgrade(building: Building, inventory: dict[str, float],
            modifiers: dict[str, float] | None = None) -> tuple[bool, str]:
    """升級建築，提高產出、住房容量或服務能力。"""
    cost_scale = 0.6 + 0.4 * building.level
    costs: dict[str, float] = {}
    # for 迴圈按目前等級計算各種升級費用，讓更高等級逐步增加資源門檻。
    for resource, amount in building.spec.costs.items():
        discount = max(0.0, min(0.5, (modifiers or {}).get("建造成本折扣", 0.0)))
        costs[resource] = amount * cost_scale * (1.0 - discount)
    if not spend(inventory, costs):
        return False, "資源不足，無法升級。"
    building.level += 1
    return True, f"{building.kind}升至 Lv.{building.level}。"


def daily_building_effects(buildings: list[Building], inventory: dict[str, float],
                           modifiers: dict[str, float] | None = None) -> tuple[list[str], list[str]]:
    """依序支付維護，再按工作人力比例生產，回傳停工與產出摘要。"""
    shortages: list[str] = []
    production_notes: list[str] = []
    # for 迴圈逐棟結算維護和產出；維護付不起時該棟暫停，避免資源庫存出現負值。
    for building in buildings:
        spec = building.spec
        maintenance: dict[str, float] = {}
        for resource, amount in spec.maintenance.items():
            maintenance[resource] = amount * building.level
        if not spend(inventory, maintenance):
            shortages.append(f"{building.kind}維護不足，今日停工")
            continue
        worker_ratio = 1.0 if spec.workers == 0 else min(1.0, building.workers_assigned / building.workers_required)
        if worker_ratio <= 0:
            if spec.production:
                shortages.append(f"{building.kind}缺少工人")
            continue
        level_multiplier = 1.0 + 0.5 * (building.level - 1)
        for resource, base_amount in spec.production.items():
            amount = base_amount * level_multiplier * worker_ratio
            if resource == "糧食" and modifiers:
                amount *= 1.0 + modifiers.get("糧食產量加成", 0.0)
            add(inventory, resource, amount)
            production_notes.append(f"{resource} +{amount:.1f}")
    return shortages, production_notes
