"""城市資源庫存的共用規則，讓人口、建築與市場使用一致的收支邏輯。"""
from collections.abc import Mapping

RESOURCE_NAMES = ("糧食", "木材", "石材", "鐵礦", "黃金")
STARTING_STOCK = {"糧食": 180.0, "木材": 75.0, "石材": 35.0, "鐵礦": 18.0, "黃金": 45.0}


def can_afford(inventory: Mapping[str, float], costs: Mapping[str, float]) -> bool:
    """檢查一筆交易所需的每種資源是否都足夠。"""
    # 生成式迴圈逐項比對成本清單，只有全部資源足夠才允許交易。
    return all(inventory.get(resource, 0.0) >= amount for resource, amount in costs.items())


def spend(inventory: dict[str, float], costs: Mapping[str, float]) -> bool:
    """原子式扣除資源；資源不足時不扣除任何一項。"""
    if not can_afford(inventory, costs):
        return False
    # for 迴圈在整筆交易通過檢查後才扣除各項資源，避免部分扣款。
    for resource, amount in costs.items():
        inventory[resource] = max(0.0, inventory.get(resource, 0.0) - amount)
    return True


def add(inventory: dict[str, float], resource: str, amount: float) -> None:
    """增加有效資源數量，拒絕未知資源及負數產出。"""
    if resource not in RESOURCE_NAMES:
        raise ValueError(f"未知資源：{resource}")
    if amount < 0:
        raise ValueError("資源增加量不可為負數")
    inventory[resource] = inventory.get(resource, 0.0) + amount


def display_amount(amount: float) -> str:
    """整數資源顯示整數，小數則最多保留一位。"""
    rounded = round(amount)
    return str(rounded) if abs(amount - rounded) < 0.05 else f"{amount:.1f}"
