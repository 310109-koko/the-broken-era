"""科技研究的資料、起始條件與逐日進度。"""
from dataclasses import dataclass

from .city import City
from .resources import spend


@dataclass(frozen=True)
class TechnologySpec:
    name: str
    days: int
    costs: dict[str, float]
    effect_key: str
    effect_value: float
    description: str


TECHNOLOGIES = {
    item.name: item for item in (
        TechnologySpec("輪作農法", 3, {"木材": 12, "黃金": 8},
                       "糧食產量加成", 0.2, "農田糧食產量提高 20%。"),
        TechnologySpec("城防操練", 4, {"鐵礦": 8, "糧食": 12},
                       "防衛加成", 5, "城市防衛值提高 5。"),
        TechnologySpec("市場金融", 4, {"石材": 8, "黃金": 16},
                       "交易折扣", 0.1, "跨國買入成本降低 10%。"),
        TechnologySpec("建築工藝", 4, {"木材": 16, "石材": 12, "黃金": 8},
                       "建造成本折扣", 0.1, "建造與升級成本降低 10%。"),
        TechnologySpec("草藥療法", 4, {"木材": 12, "黃金": 12},
                       "醫療效率", 1, "醫院每日可治療的病患增加 1 人。"),
    )
}


def start_research(city: City, name: str) -> tuple[bool, str]:
    """驗證科技與資源後開始研究；同時只能研究一項科技。"""
    spec = TECHNOLOGIES.get(name)
    if spec is None:
        return False, "找不到這項科技。"
    if name in city.researched_technologies:
        return False, f"{name}已經完成研究。"
    if city.active_research:
        return False, f"目前正在研究{city.active_research}。"
    if not spend(city.resources, spec.costs):
        return False, f"資源不足，無法開始研究{name}。"
    city.active_research = name
    city.research_days_remaining = spec.days
    return True, f"開始研究{name}，預計需要 {spec.days} 日。"


def advance_research(city: City) -> str | None:
    """每日推進研究並在完成時將效果寫入城市共用科技修正。"""
    if not city.active_research:
        return None
    spec = TECHNOLOGIES[city.active_research]
    city.research_days_remaining = max(0, city.research_days_remaining - 1)
    if city.research_days_remaining:
        return f"研究進度：{spec.name}尚需 {city.research_days_remaining} 日。"
    city.researched_technologies.add(spec.name)
    city.technology_modifiers[spec.effect_key] = (
        city.technology_modifiers.get(spec.effect_key, 0.0) + spec.effect_value
    )
    city.active_research = None
    return f"科技研究完成：{spec.name}。{spec.description}"
