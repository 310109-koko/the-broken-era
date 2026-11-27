"""集中管理每日結算，確保不同系統的更新順序固定且可理解。"""
import random
from .buildings import daily_building_effects
from .city import City
from .population import (
    assign_workers, food_demand, house_capacity, natural_growth, update_housing, update_hunger,
)
from .resources import spend


def advance_day(city: City, rng: random.Random) -> list[str]:
    """執行一天：居民需求、人口變化、職業分配、建築收支，最後更新日期。"""
    report: list[str] = []

    # 先計算每位居民的糧食需求並供應口糧；短缺會記錄到居民飢餓狀態。
    rationing_active = city.rationing_days > 0
    demand = food_demand(city.residents) * (0.75 if rationing_active else 1.0)
    available_food = city.resources.get("糧食", 0.0)
    consumed = min(demand, available_food)
    spend(city.resources, {"糧食": consumed})
    satisfaction = 1.0 if demand <= 0 else consumed / demand
    if demand > consumed:
        report.append(f"糧食短缺：需求 {demand:.1f}，供應 {consumed:.1f}")
    else:
        report.append(f"居民口糧：糧食 -{consumed:.1f}")
    if rationing_active:
        city.rationing_days -= 1
        report.append(f"配給令生效：口糧需求減少 25%，剩餘 {city.rationing_days} 日")

    posture_costs = {
        "日常": {},
        "警戒": {"糧食": 1.0},
        "戒備": {"糧食": 2.0, "黃金": 0.5},
    }
    # for 迴圈從目前防務姿態逐級嘗試供給；軍需不足時自動降級，避免資源變成負數。
    postures = ("戒備", "警戒", "日常")
    selected_index = postures.index(city.defense_posture) if city.defense_posture in postures else 2
    for posture in postures[selected_index:]:
        if spend(city.resources, posture_costs[posture]):
            if posture != city.defense_posture:
                report.append(f"軍需不足，防務姿態降至{posture}")
                city.defense_posture = posture
            break

    # for 迴圈逐位更新飢餓與年齡；連續缺糧的居民可能離城，充足住房與口糧則允許自然成長。
    lost = update_hunger(city.residents, satisfaction, rng)
    capacity = house_capacity(city.buildings)
    homeless = update_housing(city.residents, capacity, rng)
    born = natural_growth(city.residents, capacity, satisfaction, rng)
    if lost:
        report.append(f"長期缺糧：{lost} 位居民離開城市")
    if homeless:
        report.append(f"住房不足：{homeless} 位居民離開城市")
    if born:
        report.append("新居民加入城市")

    # 巢狀 for 依序把居民分配給建築所需職位；人口與建築改變時，職業會跟著更新。
    assign_workers(city.residents, city.buildings)
    farm_modifiers = dict(city.technology_modifiers)
    if city.drought_days > 0:
        farm_modifiers["糧食產量加成"] = (
            farm_modifiers.get("糧食產量加成", 0.0) - city.drought_penalty
        )
    shortages, production = daily_building_effects(
        city.buildings, city.resources, farm_modifiers,
    )
    report.extend(shortages)
    if production:
        report.append("建築生產：" + "、".join(production))
    if city.drought_days > 0:
        city.drought_days -= 1
        report.append(f"旱害持續：農田減產 {city.drought_penalty:.0%}，剩餘 {city.drought_days} 日")
        if city.drought_days == 0:
            city.drought_penalty = 0.0

    if city.sick_residents > 0:
        hospital_capacity = sum(
            min(building.workers_assigned, building.workers_required)
            for building in city.buildings if building.kind == "醫院"
        )
        hospital_capacity += int(city.technology_modifiers.get("醫療效率", 0))
        treated = min(city.sick_residents, max(1, hospital_capacity))
        city.sick_residents -= treated
        report.append(f"醫療照護：{treated} 位病患康復，尚有 {city.sick_residents} 位")
        if city.epidemic_days > 0:
            city.stability = max(0, city.stability - 1)
            city.epidemic_days -= 1
            if city.epidemic_days == 0:
                city.sick_residents = 0
                report.append("灰熱病疫情已受控")
    elif city.epidemic_days > 0:
        city.epidemic_days = 0

    city.day += 1
    city.last_report = report
    return report
