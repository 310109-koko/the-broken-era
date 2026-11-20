"""城市市場：供需定價與跨國資源交換。"""
from dataclasses import dataclass, field
from .countries import Nation, WorldDiplomacy
from .resources import RESOURCE_NAMES, add, spend

BASE_PRICES = {"糧食": 2.0, "木材": 3.0, "石材": 4.0, "鐵礦": 6.0, "黃金": 1.0}
TARGET_STOCK = {"糧食": 150.0, "木材": 70.0, "石材": 45.0, "鐵礦": 28.0, "黃金": 50.0}
TRADEABLE_RESOURCES = ("糧食", "木材", "石材", "鐵礦")


@dataclass
class MarketState:
    prices: dict[str, float] = field(default_factory=lambda: dict(BASE_PRICES))

    def update(self, inventory: dict[str, float]) -> None:
        """根據庫存相對於目標存量調價，並用平滑係數避免每日價格劇烈跳動。"""
        # for 迴圈逐項比較資源供給與目標庫存，缺貨漲價、過剩降價並保留價格慣性。
        for resource in RESOURCE_NAMES:
            target = TARGET_STOCK[resource]
            shortage = max(-1.0, min(1.5, (target - inventory.get(resource, 0.0)) / target))
            desired = BASE_PRICES[resource] * (1.0 + shortage * 0.45)
            self.prices[resource] = max(BASE_PRICES[resource] * 0.5,
                                        self.prices[resource] * 0.75 + desired * 0.25)


def trade(city, world: WorldDiplomacy, nation: Nation, resource: str,
          quantity: float, direction: str, market: MarketState) -> tuple[bool, str]:
    """在有市場且有條約時買入或賣出固定數量，交易雙方都更新庫存。"""
    if not any(building.kind == "市場" for building in city.buildings):
        return False, "先建造市場，才能進行跨國貿易。"
    if world.treaties.get(nation.name) not in ("貿易", "同盟"):
        return False, f"需要先與{nation.name}建立貿易關係。"
    if resource not in TRADEABLE_RESOURCES or quantity <= 0:
        return False, "交易品項或數量無效。"
    unit_price = market.prices[resource]
    if direction == "buy":
        if nation.resources.get(resource, 0.0) < quantity:
            return False, f"{nation.name}的{resource}存量不足。"
        cost = unit_price * quantity * (1.0 - city.technology_modifiers.get("交易折扣", 0.0))
        if not spend(city.resources, {"黃金": cost}):
            return False, f"黃金不足，需要 {cost:.1f}。"
        nation.resources[resource] -= quantity
        nation.resources["黃金"] = nation.resources.get("黃金", 0.0) + cost
        add(city.resources, resource, quantity)
        return True, f"向{nation.name}買入{quantity:g}{resource}，花費黃金 {cost:.1f}。"
    if direction == "sell":
        revenue = unit_price * quantity * 0.9
        if nation.resources.get("黃金", 0.0) < revenue:
            return False, f"{nation.name}的黃金不足，無法收購。"
        if not spend(city.resources, {resource: quantity}):
            return False, f"城市的{resource}不足，無法出售。"
        nation.resources[resource] = nation.resources.get(resource, 0.0) + quantity
        nation.resources["黃金"] -= revenue
        add(city.resources, "黃金", revenue)
        return True, f"賣給{nation.name}{quantity:g}{resource}，收入黃金 {revenue:.1f}。"
    return False, "未知的交易方向。"
