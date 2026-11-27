"""事件抽取和資源結算的純模型測試。"""
import random
import unittest

from src.buildings import Building
from src.city import City
from src.countries import create_world
from src.events import CARAVAN, DROUGHT, EPIDEMIC, RAIDERS, REBELLION, SHORTAGE, resolve_event, roll_daily_event
from src.population import food_demand
from src.time_system import advance_day


class AlwaysRoll(random.Random):
    def random(self) -> float:
        return 0.0


class EventTests(unittest.TestCase):
    def test_shortage_event_depends_on_food_stock(self) -> None:
        city = City(day=12)
        city.resources["糧食"] = 0
        self.assertIs(roll_daily_event(city, AlwaysRoll()), SHORTAGE)
        self.assertEqual(city.last_event_day, city.day)

    def test_caravan_requires_market_and_safe_border(self) -> None:
        city = City(day=12, defense_posture="戒備")
        city.buildings = [building for building in city.buildings if building.kind != "農田"]
        city.buildings.append(Building("市場", (1, 1)))
        self.assertIs(roll_daily_event(city, AlwaysRoll()), CARAVAN)

    def test_raid_is_conditioned_by_low_defense(self) -> None:
        city = City(day=12)
        city.buildings = [building for building in city.buildings if building.kind != "農田"]
        self.assertIs(roll_daily_event(city, AlwaysRoll()), RAIDERS)

    def test_high_world_border_threat_can_trigger_raid_against_defended_city(self) -> None:
        city = City(day=12, defense_posture="戒備")
        city.buildings = [building for building in city.buildings if building.kind != "農田"]
        world = create_world()
        nation = world.nations[0].name
        world.threats[nation] = 70
        self.assertIs(roll_daily_event(city, AlwaysRoll(), world), RAIDERS)

    def test_rebellion_is_conditioned_by_low_stability(self) -> None:
        city = City(day=12, stability=20, defense_posture="戒備")
        self.assertIs(roll_daily_event(city, AlwaysRoll()), REBELLION)
        self.assertTrue(resolve_event(city, REBELLION, "relief_gold")[0])
        self.assertEqual(city.stability, 26)

    def test_drought_reduces_farm_output_for_selected_duration(self) -> None:
        city = City(day=12)
        self.assertIs(roll_daily_event(city, AlwaysRoll()), DROUGHT)
        self.assertTrue(resolve_event(city, DROUGHT, "endure_drought")[0])
        self.assertEqual(city.drought_days, 3)
        rng = random.Random(31)
        for expected_remaining in (2, 1, 0):
            demand = food_demand(city.residents)
            food_before = city.resources["糧食"]
            advance_day(city, rng)
            self.assertAlmostEqual(city.resources["糧食"] - food_before, 14 * 0.65 - demand)
            self.assertEqual(city.drought_days, expected_remaining)
        self.assertEqual(city.drought_penalty, 0)

    def test_epidemic_treatment_and_hospital_recover_patients(self) -> None:
        city = City(day=12, defense_posture="戒備")
        city.buildings = [building for building in city.buildings
                           if building.kind not in {"農田", "市場"}]
        self.assertIs(roll_daily_event(city, AlwaysRoll()), EPIDEMIC)
        self.assertTrue(resolve_event(city, EPIDEMIC, "treat")[0])
        self.assertEqual(city.sick_residents, 3)
        advance_day(city, random.Random(5))
        self.assertEqual(city.sick_residents, 0)
        self.assertEqual(city.epidemic_days, 0)

    def test_hospital_building_treats_more_patients_per_day(self) -> None:
        from src.buildings import Building
        city = City(day=12, sick_residents=5, epidemic_days=3)
        city.buildings.append(Building("醫院", (1, 1), workers_assigned=2))
        advance_day(city, random.Random(5))
        self.assertEqual(city.sick_residents, 3)

    def test_event_cooldown_prevents_daily_chain(self) -> None:
        city = City(day=12, last_event_day=10)
        city.resources["糧食"] = 0
        self.assertIsNone(roll_daily_event(city, AlwaysRoll()))

    def test_unaffordable_choice_changes_nothing(self) -> None:
        city = City()
        city.resources["黃金"] = 2
        before = dict(city.resources)
        resolved, _ = resolve_event(city, CARAVAN, "buy_food")
        self.assertFalse(resolved)
        self.assertEqual(city.resources, before)

    def test_choice_applies_cost_gain_and_clamped_stability(self) -> None:
        city = City()
        city.resources["黃金"] = 8
        city.stability = 99
        resolved, _ = resolve_event(city, RAIDERS, "pay_guard")
        self.assertTrue(resolved)
        self.assertEqual(city.resources["黃金"], 0)
        self.assertEqual(city.stability, 100)

    def test_ration_choice_reduces_demand_for_three_days(self) -> None:
        city = City()
        city.resources["糧食"] = 100
        resolved, _ = resolve_event(city, SHORTAGE, "ration")
        self.assertTrue(resolved)
        self.assertEqual(city.rationing_days, 3)
        rng = random.Random(19)
        for expected_remaining in (2, 1, 0):
            demand = food_demand(city.residents) * 0.75
            food_before = city.resources["糧食"]
            advance_day(city, rng)
            self.assertEqual(city.rationing_days, expected_remaining)
            self.assertAlmostEqual(city.resources["糧食"] - food_before, 14 - demand)

    def test_raid_always_has_a_zero_cost_fallback(self) -> None:
        city = City()
        city.resources.update({"糧食": 0, "木材": 0, "黃金": 0})
        retreat = next(option for option in RAIDERS.options if option.key == "retreat")
        self.assertTrue(resolve_event(city, RAIDERS, retreat.key)[0])
        self.assertEqual(city.stability, 59)


if __name__ == "__main__":
    unittest.main()
