"""Bonus scenarios: edge cases beyond the seven public cases."""
from pathlib import Path
import unittest

from htn_starter.planner import greedy_plan, plan
from htn_starter.scenarios import load_scenario
from htn_starter.trace import Trace
from htn_starter.validation import validate_plan
from htn_starter.world import bridge_mission_success, mission_success

EXTRA = Path(__file__).resolve().parents[1] / "scenarios_extra"


def _load(name: str):
    return load_scenario(EXTRA / name)


class BonusScenarioTests(unittest.TestCase):
    def test_extra_scenarios_supplies_mission(self):
        paths = sorted(EXTRA.glob("*.json"))
        self.assertGreaterEqual(len(paths), 7)
        for path in paths:
            scenario = load_scenario(path)
            with self.subTest(scenario=scenario.name):
                result = plan(scenario.state, ["retrieve_supplies"], Trace())
                if scenario.expected_solvable:
                    self.assertIsNotNone(result)
                    final = validate_plan(scenario.state, result)
                    self.assertTrue(mission_success(final))
                else:
                    self.assertIsNone(result)

    def test_store_surplus_forces_backtracking_to_repair(self):
        scenario = _load("10_store_surplus_repair.json")
        trace = Trace()
        result = plan(scenario.state, ["retrieve_supplies"], trace)
        self.assertIsNotNone(result)
        self.assertIn("repair_bridge", result)
        self.assertNotIn("build_raft", result)
        self.assertIn("reach_island_raft_new", trace.render())
        self.assertIn("backtrack", trace.render())

    def test_store_raft_roundtrip(self):
        scenario = _load("12_store_raft_roundtrip.json")
        result = plan(scenario.state, ["retrieve_supplies"], Trace())
        self.assertIsNotNone(result)
        self.assertIn("build_raft", result)
        self.assertEqual(result.count("cross_raft"), 2)

    def test_return_only_plan(self):
        scenario = _load("11_return_from_island_collected.json")
        result = plan(scenario.state, ["retrieve_supplies"], Trace())
        self.assertEqual(result, ["cross_bridge", "move_to_camp"])

    def test_existing_bridge_is_preferred(self):
        scenario = _load("13_bridge_preferred.json")
        trace = Trace()
        result = plan(scenario.state, ["retrieve_supplies"], trace)
        self.assertIsNotNone(result)
        self.assertNotIn("build_raft", result)
        self.assertNotIn("reach_island_raft_new", trace.render())
        final = validate_plan(scenario.state, result)
        self.assertEqual((final.wood, final.rope), (1, 1))

    def test_repair_mission_from_store(self):
        scenario = _load("14_repair_mission_store.json")
        self.assertIsNone(plan(scenario.state, ["retrieve_supplies"], Trace()))
        trace = Trace()
        result = plan(scenario.state, ["repair_bridge_and_return"], trace)
        self.assertIsNotNone(result)
        final = validate_plan(scenario.state, result, goal=bridge_mission_success)
        self.assertTrue(bridge_mission_success(final))

    def test_greedy_fails_on_store_surplus(self):
        scenario = _load("10_store_surplus_repair.json")
        self.assertIsNotNone(plan(scenario.state, ["retrieve_supplies"], Trace()))
        self.assertIsNone(greedy_plan(scenario.state, ["retrieve_supplies"], Trace()))


if __name__ == "__main__":
    unittest.main()
