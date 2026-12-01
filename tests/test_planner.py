"""Planner acceptance tests: scenarios, backtracking, contract, greedy, missions."""
from pathlib import Path
import unittest

from htn_starter.domain import METHODS
from htn_starter.planner import MAX_DEPTH, greedy_plan, plan
from htn_starter.scenarios import load_scenario
from htn_starter.trace import Trace
from htn_starter.validation import PlanValidationError, validate_plan
from htn_starter.world import State, bridge_mission_success, mission_success

SCENARIOS = Path(__file__).resolve().parents[1] / "scenarios"


def _load(name: str):
    return load_scenario(SCENARIOS / name)


class PlannerTests(unittest.TestCase):
    def test_public_scenarios(self):
        paths = sorted(SCENARIOS.glob("*.json"))
        self.assertEqual(len(paths), 7)
        for path in paths:
            scenario = load_scenario(path)
            with self.subTest(scenario=scenario.name):
                start = scenario.state
                tasks = ["retrieve_supplies"]
                trace = Trace()
                result = plan(start, tasks, trace)
                self.assertEqual(start, scenario.state)
                self.assertEqual(tasks, ["retrieve_supplies"])
                if scenario.expected_solvable:
                    self.assertIsNotNone(result)
                    final = validate_plan(start, result)
                    self.assertTrue(mission_success(final))
                else:
                    self.assertIsNone(result)

    def test_backtracking_trace(self):
        scenario = _load("02_bridge_repair.json")
        trace = Trace()
        result = plan(scenario.state, ["retrieve_supplies"], trace)
        self.assertIsNotNone(result)
        rendered = trace.render()
        self.assertIn("backtrack", rendered)
        self.assertIn("reach_island_raft_new", rendered)
        self.assertIn("reach_island_bridge_repair", rendered)
        self.assertIn("need at least one rope", rendered)
        self.assertNotIn("build_raft", result)
        final = validate_plan(scenario.state, result)
        self.assertTrue(mission_success(final))
        self.assertGreaterEqual(final.rope, 1)

    def test_planner_contract(self):
        start = State()
        trace = Trace()
        self.assertEqual(plan(start, [], trace), [])
        self.assertIn("[plan] []", trace.render())

        tasks = ["retrieve_supplies"]
        original_tasks = list(tasks)
        plan(start, tasks, trace)
        self.assertEqual(tasks, original_tasks)
        self.assertEqual(start, State())

        self.assertIsNone(plan(start, ["no_such_task"], Trace()))
        self.assertIsNone(plan(State(), ["reach_island"], Trace()))

        done = State(location="camp", supplies_collected=True)
        self.assertEqual(plan(done, ["retrieve_supplies"], Trace()), [])
        with self.assertRaises(PlanValidationError):
            validate_plan(State(), [])

    def test_search_safeguards(self):
        too_long = ["move_to_riverbank", "move_to_camp"] * (MAX_DEPTH // 2 + 10)
        trace = Trace()
        self.assertIsNone(plan(State(), too_long, trace))
        self.assertIn("search safeguard: depth limit exceeded", trace.render())

        def loop_method(state):
            return ["loop_task"]

        METHODS["loop_task"] = [loop_method]
        try:
            cycle_trace = Trace()
            self.assertIsNone(plan(State(), ["loop_task"], cycle_trace))
            self.assertIn("cycle detected", cycle_trace.render())
        finally:
            del METHODS["loop_task"]

    def test_greedy_comparison(self):
        scenario = _load("02_bridge_repair.json")
        htn_trace = Trace()
        greedy_trace = Trace()
        htn_result = plan(scenario.state, ["retrieve_supplies"], htn_trace)
        greedy_result = greedy_plan(scenario.state, ["retrieve_supplies"], greedy_trace)
        self.assertIsNotNone(htn_result)
        self.assertIsNone(greedy_result)
        self.assertIn("reach_island_raft_new", greedy_trace.render())
        self.assertNotIn("reach_island_bridge_repair", greedy_trace.render())
        self.assertIn("reach_island_bridge_repair", htn_trace.render())

        working = _load("01_working_bridge.json")
        self.assertIsNotNone(greedy_plan(working.state, ["retrieve_supplies"], Trace()))

    def test_second_mission(self):
        start = State(wood=2)
        trace = Trace()
        result = plan(start, ["repair_bridge_and_return"], trace)
        self.assertIsNotNone(result)
        final = validate_plan(start, result, goal=bridge_mission_success)
        self.assertTrue(bridge_mission_success(final))

        already = State(bridge_usable=True)
        self.assertEqual(plan(already, ["repair_bridge_and_return"], Trace()), [])
        self.assertEqual(validate_plan(already, [], goal=bridge_mission_success), already)

        from_bank = State(location="riverbank", bridge_usable=True)
        self.assertEqual(plan(from_bank, ["repair_bridge_and_return"], Trace()), ["move_to_camp"])

        self.assertIsNone(plan(State(wood=1), ["repair_bridge_and_return"], Trace()))

        stored = State(store_wood=2)
        stored_result = plan(stored, ["repair_bridge_and_return"], Trace())
        self.assertIsNotNone(stored_result)
        validate_plan(stored, stored_result, goal=bridge_mission_success)


if __name__ == "__main__":
    unittest.main()
