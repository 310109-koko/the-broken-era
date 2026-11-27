"""跨每日結算、研究、事件、外交與市場的狀態一致性檢查。"""
import math
import random
import unittest

from src.buildings import Building
from src.city import City
from src.countries import create_world
from src.diplomacy import player_diplomatic_action
from src.economy import MarketState, trade
from src.events import resolve_event, roll_daily_event
from src.npc import advance_nations
from src.resources import can_afford
from src.technology import advance_research, start_research
from src.time_system import advance_day


class DailySimulationTests(unittest.TestCase):
    def test_long_run_keeps_resources_relationships_and_events_consistent(self) -> None:
        city = City()
        city.buildings.append(Building("市場", (1, 1)))
        world = create_world()
        market = MarketState()
        rng = random.Random(9901)
        self.assertTrue(start_research(city, "輪作農法")[0])
        resolved_events = 0

        # 逐日串接人口/建築結算、研究、行情、事件選擇與每週外交，找出跨系統負庫存。
        for day_index in range(120):
            advance_day(city, rng)
            advance_research(city)
            market.update(city.resources)
            event = roll_daily_event(city, rng, world)
            if event:
                affordable = next((option for option in event.options
                                   if can_afford(city.resources, option.costs)), None)
                self.assertIsNotNone(affordable, f"{event.title} 必須永遠有可用的處置選項")
                resolved, _message = resolve_event(city, event, affordable.key)
                self.assertTrue(resolved)
                resolved_events += 1
            if city.day % 7 == 0:
                advance_nations(world, city.resources.get("糧食", 0), rng)

            self.assertEqual(city.day, day_index + 2)
            self.assertTrue(all(value >= 0 and math.isfinite(value)
                                for value in city.resources.values()))
            self.assertGreaterEqual(city.population, 0)
            self.assertTrue(0 <= city.stability <= 100)
            self.assertTrue(all(0 <= value <= 100 for value in world.threats.values()))
            self.assertTrue(all(-100 <= value <= 100 for value in world.player_relations.values()))
            self.assertTrue(all(value > 0 for value in market.prices.values()))

        self.assertGreater(resolved_events, 0)
        self.assertEqual(city.research_days_remaining, 0)

    def test_trade_updates_city_and_nation_without_negative_inventory(self) -> None:
        city = City()
        city.buildings.append(Building("市場", (1, 1)))
        city.resources["黃金"] = 500
        world = create_world()
        nation = world.nations[0]
        player_diplomatic_action(world, nation.name, "trade")
        success, _ = trade(city, world, nation, "糧食", 10, "buy", MarketState())
        self.assertTrue(success)
        self.assertTrue(all(value >= 0 for value in city.resources.values()))
        self.assertTrue(all(value >= 0 for value in nation.resources.values()))
        self.assertEqual(nation.resources["糧食"], 22)


if __name__ == "__main__":
    unittest.main()
