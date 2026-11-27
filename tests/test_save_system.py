"""存檔版本、完整狀態往返與損壞資料處理。"""
import json
from pathlib import Path
import random
import tempfile
import unittest

from src.city import City
from src.countries import create_world
from src.economy import MarketState
from src.events import CARAVAN
from src.save_system import SaveFormatError, load_game, save_game
from src.technology import start_research, advance_research


class SaveSystemTests(unittest.TestCase):
    def test_round_trip_restores_complete_state_and_rng(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            city = City(day=9)
            city.name = "霧河城"
            city.resources["糧食"] = 73.5
            city.drought_days = 2
            city.drought_penalty = 0.15
            city.sick_residents = 4
            city.epidemic_days = 2
            city.residents[0].hungry_days = 2
            city.buildings[0].level = 2
            city.buildings[0].workers_assigned = 3
            self.assertTrue(start_research(city, "輪作農法")[0])
            advance_research(city)
            world = create_world()
            world.treaties[world.nations[0].name] = "貿易"
            world.player_relations[world.nations[0].name] = 42
            world.nations[0].resources["糧食"] = 123.5
            world.turn_log = ["使節抵達"]
            market = MarketState()
            market.prices["糧食"] = 3.25
            rng = random.Random(417)
            rng.random()
            expected_rng_state = rng.getstate()
            expected_next_random = rng.random()
            rng.setstate(expected_rng_state)

            save_game(path, city, world, market, rng, CARAVAN)
            loaded = load_game(path)
            restored_rng = random.Random()
            restored_rng.setstate(loaded.rng_state)

            self.assertEqual(loaded.city.name, "霧河城")
            self.assertEqual(loaded.city.day, 9)
            self.assertEqual(loaded.city.resources["糧食"], 73.5)
            self.assertEqual(loaded.city.drought_days, 2)
            self.assertEqual(loaded.city.drought_penalty, 0.15)
            self.assertEqual(loaded.city.sick_residents, 4)
            self.assertEqual(loaded.city.epidemic_days, 2)
            self.assertEqual(loaded.city.residents[0].hungry_days, 2)
            self.assertEqual(loaded.city.buildings[0].level, 2)
            self.assertEqual(loaded.city.buildings[0].workers_assigned, 3)
            self.assertEqual(loaded.city.active_research, "輪作農法")
            self.assertEqual(loaded.city.research_days_remaining, 2)
            self.assertEqual(loaded.world.treaties[world.nations[0].name], "貿易")
            self.assertEqual(loaded.world.player_relations[world.nations[0].name], 42)
            self.assertEqual(loaded.world.nations[0].resources["糧食"], 123.5)
            self.assertEqual(loaded.world.turn_log, ["使節抵達"])
            self.assertEqual(loaded.market.prices["糧食"], 3.25)
            self.assertIs(loaded.pending_event, CARAVAN)
            self.assertEqual(restored_rng.random(), expected_next_random)

    def test_unsupported_version_and_malformed_json_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaises(SaveFormatError):
                load_game(path)
            path.write_text(json.dumps({"version": 99}), encoding="utf-8")
            with self.assertRaises(SaveFormatError):
                load_game(path)

    def test_missing_required_data_is_reported_without_partial_state(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            path.write_text(json.dumps({"version": 1}), encoding="utf-8")
            with self.assertRaises(SaveFormatError):
                load_game(path)

    def test_invalid_unknown_building_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            city = City()
            world = create_world()
            save_game(path, city, world, MarketState(), random.Random(1))
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["city"]["buildings"].append({
                "kind": "未知建築", "tile": [1, 1], "level": 1, "workers_assigned": 0,
            })
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SaveFormatError):
                load_game(path)

    def test_inconsistent_timed_weather_state_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            save_game(path, City(), create_world(), MarketState(), random.Random(1))
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["city"]["drought_days"] = 2
            payload["city"]["drought_penalty"] = 0
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SaveFormatError):
                load_game(path)

    def test_inconsistent_epidemic_state_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            save_game(path, City(), create_world(), MarketState(), random.Random(1))
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["city"]["sick_residents"] = 1
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SaveFormatError):
                load_game(path)


if __name__ == "__main__":
    unittest.main()
