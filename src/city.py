"""單機遊戲的城市狀態；模型不依賴 Pygame，方便之後測試與擴充同步層。"""
from dataclasses import dataclass, field
from .buildings import Building
from .population import Resident, assign_workers, create_starting_population
from .resources import STARTING_STOCK


@dataclass
class City:
    name: str = "灰燼邊城"
    day: int = 1
    resources: dict[str, float] = field(default_factory=lambda: dict(STARTING_STOCK))
    residents: list[Resident] = field(default_factory=create_starting_population)
    buildings: list[Building] = field(default_factory=lambda: [
        Building("農田", (0, 2)), Building("伐木場", (0, 0)), Building("住宅", (3, 2)),
    ])
    defense_posture: str = "日常"
    stability: int = 65
    rationing_days: int = 0
    drought_days: int = 0
    drought_penalty: float = 0.0
    sick_residents: int = 0
    epidemic_days: int = 0
    last_event_day: int = 0
    technology_modifiers: dict[str, float] = field(default_factory=dict)
    researched_technologies: set[str] = field(default_factory=set)
    active_research: str | None = None
    research_days_remaining: int = 0
    last_report: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        # 建立新城市時先分配初始工作，讓第一個畫面就能正確顯示就業與生產人力。
        assign_workers(self.residents, self.buildings)

    @property
    def population(self) -> int:
        return len(self.residents)

    @property
    def defense_score(self) -> int:
        """由兵營人力和防務姿態計算城市防衛值，供後續危機判定使用。"""
        score = 0
        # for 迴圈統計各兵營等級與受訓人力，反映城市實際可用的守備力量。
        for building in self.buildings:
            if building.kind == "兵營":
                score += building.level * 8 + building.workers_assigned * 2
        posture_bonus = {"日常": 0, "警戒": 5, "戒備": 12}
        return score + posture_bonus.get(self.defense_posture, 0) + int(
            self.technology_modifiers.get("防衛加成", 0)
        )
