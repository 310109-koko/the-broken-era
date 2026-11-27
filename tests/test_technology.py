"""科技成本、研究日數與效果整合的純模型測試。"""
import unittest

from src.buildings import Building, construct, daily_building_effects, upgrade
from src.city import City
from src.technology import advance_research, start_research


class TechnologyTests(unittest.TestCase):
    def test_research_cost_is_atomic_when_unaffordable(self) -> None:
        city = City()
        city.resources["木材"] = 0
        before = dict(city.resources)
        started, _ = start_research(city, "輪作農法")
        self.assertFalse(started)
        self.assertEqual(city.resources, before)
        self.assertIsNone(city.active_research)

    def test_only_one_research_can_run_at_a_time(self) -> None:
        city = City()
        started, _ = start_research(city, "輪作農法")
        self.assertTrue(started)
        other_started, message = start_research(city, "市場金融")
        self.assertFalse(other_started)
        self.assertIn("輪作農法", message)

    def test_research_completes_and_improves_food_production(self) -> None:
        city = City()
        self.assertTrue(start_research(city, "輪作農法")[0])
        self.assertIn("尚需 2 日", advance_research(city) or "")
        advance_research(city)
        completed = advance_research(city)
        self.assertIn("提高 20%", completed or "")
        self.assertIn("輪作農法", city.researched_technologies)
        before = city.resources["糧食"]
        daily_building_effects(city.buildings, city.resources, city.technology_modifiers)
        self.assertAlmostEqual(city.resources["糧食"] - before, 16.8)

    def test_defense_technology_applies_to_city_defense_score(self) -> None:
        city = City()
        baseline = city.defense_score
        self.assertTrue(start_research(city, "城防操練")[0])
        for _ in range(4):
            advance_research(city)
        self.assertEqual(city.defense_score, baseline + 5)

    def test_completed_research_cannot_be_started_again(self) -> None:
        city = City()
        self.assertTrue(start_research(city, "市場金融")[0])
        for _ in range(4):
            advance_research(city)
        self.assertFalse(start_research(city, "市場金融")[0])

    def test_building_technology_discounts_construction_and_upgrade(self) -> None:
        city = City()
        self.assertTrue(start_research(city, "建築工藝")[0])
        for _ in range(4):
            advance_research(city)
        building, _ = construct("住宅", (1, 1), "草地", city.buildings,
                                city.resources, city.technology_modifiers)
        self.assertIsNotNone(building)
        self.assertAlmostEqual(city.resources["木材"], 75 - 16 - 24 * 0.9)
        self.assertAlmostEqual(city.resources["石材"], 35 - 12 - 10 * 0.9)
        wood_before, stone_before = city.resources["木材"], city.resources["石材"]
        self.assertTrue(upgrade(building, city.resources, city.technology_modifiers)[0])
        self.assertAlmostEqual(wood_before - city.resources["木材"], 24 * 0.9)
        self.assertAlmostEqual(stone_before - city.resources["石材"], 10 * 0.9)

    def test_herbal_medicine_research_adds_medical_efficiency(self) -> None:
        city = City()
        city.resources["木材"] = 100
        city.resources["黃金"] = 100
        self.assertTrue(start_research(city, "草藥療法")[0])
        for _ in range(4):
            advance_research(city)
        self.assertEqual(city.technology_modifiers["醫療效率"], 1)


if __name__ == "__main__":
    unittest.main()
