"""居民資料、生活需求與勞動分配。"""
from dataclasses import dataclass, field
import random

FIRST_NAMES = ("艾琳", "洛恩", "米拉", "凱爾", "薇拉", "伊凡", "諾亞", "希妲", "塔恩", "露西")
FAMILY_NAMES = ("灰石", "河灣", "霧林", "北風", "銅手", "晨星", "黑麥", "遠橋")


@dataclass
class Resident:
    name: str
    occupation: str
    age: int
    needs: dict[str, float] = field(default_factory=lambda: {"糧食": 0.75, "住房": 1.0})
    hungry_days: int = 0
    homeless_days: int = 0
    days_lived: int = 0


def create_starting_population(count: int = 24, seed: int = 31) -> list[Resident]:
    """建立可重現的初始居民名冊，方便測試及平衡遊戲數值。"""
    rng = random.Random(seed)
    residents: list[Resident] = []
    # for 迴圈建立每位初始居民的姓名、職業與年齡，形成城市可逐人模擬的人口名冊。
    for index in range(count):
        name = f"{FAMILY_NAMES[index % len(FAMILY_NAMES)]}{FIRST_NAMES[index % len(FIRST_NAMES)]}"
        residents.append(Resident(name=name, occupation="待分配", age=rng.randint(18, 55)))
    return residents


def food_demand(residents: list[Resident]) -> float:
    """逐位居民加總生活需求，供每日糧食結算使用。"""
    demand = 0.0
    # for 迴圈逐一讀取居民的糧食需求；人口增加時，總需求會自然隨之增加。
    for resident in residents:
        demand += resident.needs.get("糧食", 0.75)
    return demand


def house_capacity(buildings: list[object]) -> int:
    """加總住宅類建築提供的容納人口。"""
    capacity = 0
    # for 迴圈遍歷城市建築，只累計住宅容量，不把生產建築誤算成住所。
    for building in buildings:
        if building.kind == "住宅":
            capacity += 30 * building.level
    return capacity


def assign_workers(residents: list[Resident], buildings: list[object]) -> None:
    """依建築順序分配勞動人口；每日重新計算可反映建築增減與升級。"""
    # for 迴圈先重設居民職業，避免已拆除建築留下不存在的工作。
    for resident in residents:
        resident.occupation = "待分配"
    # 巢狀 for 依序遍歷建築與居民，將居民分派到各建築尚缺的工作崗位。
    for building in buildings:
        building.workers_assigned = 0
        required = building.workers_required
        if required <= 0:
            continue
        for resident in residents:
            if resident.occupation == "待分配" and building.workers_assigned < required:
                resident.occupation = building.kind
                building.workers_assigned += 1


def update_hunger(residents: list[Resident], food_satisfaction: float, rng: random.Random) -> int:
    """記錄飢餓天數並處理長期缺糧離城，回傳流失人口數。"""
    remaining: list[Resident] = []
    lost = 0
    # for 迴圈逐位更新居民的飢餓狀態；連續缺糧才提高離城機率，避免單日波動造成驟減。
    for resident in residents:
        resident.days_lived += 1
        if resident.days_lived % 365 == 0:
            resident.age += 1
        if food_satisfaction >= 0.95:
            resident.hungry_days = 0
        else:
            resident.hungry_days += 1
        departure_chance = min(0.35, max(0, resident.hungry_days - 3) * 0.08)
        if departure_chance > 0 and rng.random() < departure_chance:
            lost += 1
        else:
            remaining.append(resident)
    residents[:] = remaining
    return lost


def update_housing(residents: list[Resident], capacity: int, rng: random.Random) -> int:
    """住房長期不足時，逐步提高居民離城機率；住房恢復後清除壓力。"""
    if len(residents) <= capacity:
        # for 迴圈在住房回到足夠後清除居民累積的無家可住天數。
        for resident in residents:
            resident.homeless_days = 0
        return 0
    remaining: list[Resident] = []
    lost = 0
    # for 迴圈逐位追蹤無家可住天數；只有持續超出住房容量才可能流失人口。
    for resident in residents:
        resident.homeless_days += 1
        departure_chance = min(0.2, max(0, resident.homeless_days - 3) * 0.04)
        if departure_chance > 0 and rng.random() < departure_chance:
            lost += 1
        else:
            remaining.append(resident)
    residents[:] = remaining
    return lost


def natural_growth(residents: list[Resident], capacity: int, food_satisfaction: float,
                   rng: random.Random) -> int:
    """糧食穩定且住房寬裕時，小機率增加一位居民。"""
    if food_satisfaction < 0.95 or len(residents) >= int(capacity * 0.9) or capacity <= 0:
        return 0
    # for 迴圈讓每位居民各自參與低機率的自然成長判定，而不是以展示用固定速度加人口。
    for resident in residents:
        if rng.random() < 0.0005:
            residents.append(Resident(
                name=f"新居民{rng.randint(100, 999)}", occupation="待分配", age=18,
            ))
            return 1
    return 0
