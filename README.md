# Island supplies: an HTN planner

Python 3.10+ and the standard library only. Run commands from this project directory. No installation, external services, or graphics are needed.

This project contains a complete recursive HTN planner, a greedy comparison planner, a second mission, and simulator/planner tests. Planning starts from the supplied `State`; there are no hard-coded answers for individual scenarios.

## Run

```sh
python3 --version
python3 -m htn_starter.demo
python3 -m unittest discover -s tests -v
python3 -m htn_starter.runner
python3 -m htn_starter.runner scenarios/03_new_raft.json
python3 -m htn_starter.runner scenarios/02_bridge_repair.json --mission repair_bridge_and_return
python3 -m htn_starter.runner --help
```

The demo manually executes a short action sequence and is not a planner. The test suite covers the simulator, the HTN planner, the greedy planner, and the bonus scenarios. The runner exits 0 for a validated success or an expected failure, and 1 for invalid input, an invalid plan, or a result that disagrees with the scenario expectation. For `--mission repair_bridge_and_return`, the scenario's `expected_solvable` flag is not used because it describes the default supplies mission.

## Implemented components

- `htn_starter/world.py`: immutable state, validation, display, `mission_success`, and `bridge_mission_success`.
- `htn_starter/actions.py`: all eight primitive actions and the `ACTIONS` registry.
- `htn_starter/domain.py`: compound tasks and ordered alternative methods.
- `htn_starter/planner.py`: recursive HTN search with backtracking, cycle/depth safeguards, and `greedy_plan`.
- `htn_starter/scenarios.py` and `scenarios/`: strict JSON loader and seven public cases.
- `scenarios_extra/`: seven bonus edge cases.
- `htn_starter/trace.py`: trace storage and formatting.
- `htn_starter/validation.py`: independent replay and final-goal checking.
- `htn_starter/demo.py` and `htn_starter/runner.py`: manual simulation and mission runner.
- `tests/test_simulator.py`, `tests/test_planner.py`, `tests/test_bonus_scenarios.py`: 24 tests.

## Complete world rules

Locations are `camp`, `riverbank`, and `island`. Camp and riverbank are directly connected. The riverbank and island can be crossed only using a usable bridge or a raft on your side. Materials are limited; there is no carrying limit and no replenishment.

State fields are `location`, inventory counts `wood` and `rope`, camp-store counts `store_wood` and `store_rope`, boolean `bridge_usable`, `raft_location` (`null`, `riverbank`, or `island` in JSON), and boolean `supplies_collected`. Counts must be nonnegative integers. The initial mission succeeds only when the character is at camp **and** supplies are collected.

| Action | Preconditions | Effects |
| --- | --- | --- |
| `gather_materials` | At camp; store contains wood or rope | Transfer all store materials to inventory; empty store |
| `move_to_riverbank` | At camp | Move to riverbank |
| `move_to_camp` | At riverbank | Move to camp |
| `repair_bridge` | At riverbank; bridge broken; at least 2 wood | Consume 2 wood; make bridge usable |
| `build_raft` | At riverbank; no raft anywhere; at least 1 wood and 1 rope | Consume 1 wood and 1 rope; put raft at riverbank |
| `cross_bridge` | At riverbank or island; bridge usable | Move to opposite side; consume nothing; raft stays where it is |
| `cross_raft` | At riverbank or island; raft on same side | Move character and raft to opposite side; consume nothing |
| `collect_supplies` | On island; at least 1 rope; supplies not collected | Mark supplies collected; keep the rope |

Every action checks all its preconditions before applying effects, returns a new `State` on success, and raises `ActionError` with a reason on failure. Input states never change, including after a failure.

## Task hierarchy

A task is a string. Primitive task names are keys in `ACTIONS`; compound task names are keys in `METHODS`. Each method accepts the current simulated state and returns an ordered list of subtasks, `[]` when no work is needed, or `None` when its conditions do not apply. Methods are registered in preference order.

| Compound task | Methods, in preference order | Purpose |
| --- | --- | --- |
| `retrieve_supplies` | `already_done`, `return_only`, `standard` | Main mission: reach the island, collect supplies, return to camp |
| `reach_island` | `already_there`, `bridge_existing`, `raft_existing`, `raft_new`, `bridge_repair` | Choose an available crossing strategy |
| `prepare_resources` | `gather_and_move` | Gather camp-store materials if useful, then move to the riverbank |
| `return_to_camp` | `already_there`, `bridge`, `raft` | Return from the island or riverbank |
| `repair_bridge_and_return` | `already_done`, `repair`, `no_repair` | Second mission: usable bridge and character at camp |

`prepare_resources` is intentionally reusable: it gathers only when the store is non-empty and only moves when at camp, so an empty list means "nothing to prepare".

The preference order matters. `reach_island` tries `raft_new` before `bridge_repair`. In scenario 02 this deliberately creates the rope trap: building a raft is initially legal but consumes the only rope, so `collect_supplies` later fails. The planner then backtracks and chooses bridge repair, which preserves the rope. A method's initial applicability is therefore not enough to guarantee mission success.

## Planner algorithm

`plan(state, tasks, trace)` copies the task list, then recursively processes the first task:

1. If the task list is empty, return `[]`.
2. If the task is primitive, call `apply_action` on a simulated state. A precondition failure records `condition_failed` and fails the branch. A success recurses on the remaining tasks with the new state.
3. If the task is compound, record `expand`, then try each method in order. An inapplicable method records `condition_failed` and is skipped. An applicable method records `method`, expands its subtasks before the remaining tasks, and recurses.
4. If a chosen method's subtree fails, record `backtrack` and try the next method. The failed branch never mutates the real starting state or another branch because `State` is immutable.

The search has two safeguards:

- **Cycle detection:** a compound task already active on the current decomposition path fails with `cycle detected`.
- **Depth limit:** more than `MAX_DEPTH` (100) recursive tasks fails with `search safeguard: depth limit exceeded`.

These messages distinguish a safeguard stop from an ordinary planning failure. The planner returns only primitive action names on success and `None` on failure.

Trace events are `expand`, `method`, `condition_failed`, `backtrack`, and `plan`. The final `plan` event records the validated action list or `failure`. The runner prints the full trace.

## Greedy comparison

`greedy_plan(state, tasks, trace)` uses the same task hierarchy and the same method order, but commits to the first applicable method and never revisits an earlier choice. If that method's subtree fails, greedy planning fails.

| Scenario | HTN result | Greedy result | Why |
| --- | --- | --- | --- |
| `02_bridge_repair` | Succeeds via bridge repair | Fails | Greedy commits to the new raft, consumes the only rope, then cannot collect supplies |
| `10_store_surplus_repair` | Succeeds via bridge repair | Fails | Same rope trap with materials gathered from the camp store |

This demonstrates that local feasibility does not guarantee mission success. The strategy order is not changed for the greedy run.

## Second mission

`repair_bridge_and_return` reuses the same planner and actions. Its goal is `bridge_mission_success(state)`: the bridge is usable and the character is at camp. Collecting supplies is not required. The runner exposes it with `--mission repair_bridge_and_return`, and tests pass the predicate to `validate_plan(start, plan, goal=bridge_mission_success)`.

## Tests

`tests/test_planner.py` checks all seven public scenarios, backtracking on the rope trap, the planner contract (empty tasks, unknown tasks, impossible tasks, state and task-list preservation), the cycle and depth safeguards, the greedy comparison, and the second mission.

`tests/test_bonus_scenarios.py` checks the seven bonus scenarios, including store gathering, stranded rafts, return-only plans, bridge preference, and a second-mission case.

## Verification results and demonstration

Environment: Python 3.14.5, commit `77b2eb4`. All commands were run from the project root. Outputs below are from the actual runs.

### Test suite

```text
$ python -m unittest discover -s tests -v
test_existing_bridge_is_preferred (test_bonus_scenarios.BonusScenarioTests.test_existing_bridge_is_preferred) ... ok
test_extra_scenarios_supplies_mission (test_bonus_scenarios.BonusScenarioTests.test_extra_scenarios_supplies_mission) ... ok
test_greedy_fails_on_store_surplus (test_bonus_scenarios.BonusScenarioTests.test_greedy_fails_on_store_surplus) ... ok
test_repair_mission_from_store (test_bonus_scenarios.BonusScenarioTests.test_repair_mission_from_store) ... ok
test_return_only_plan (test_bonus_scenarios.BonusScenarioTests.test_return_only_plan) ... ok
test_store_raft_roundtrip (test_bonus_scenarios.BonusScenarioTests.test_store_raft_roundtrip) ... ok
test_store_surplus_forces_backtracking_to_repair (test_bonus_scenarios.BonusScenarioTests.test_store_surplus_forces_backtracking_to_repair) ... ok
test_backtracking_trace (test_planner.PlannerTests.test_backtracking_trace) ... ok
test_greedy_comparison (test_planner.PlannerTests.test_greedy_comparison) ... ok
test_planner_contract (test_planner.PlannerTests.test_planner_contract) ... ok
test_public_scenarios (test_planner.PlannerTests.test_public_scenarios) ... ok
test_search_safeguards (test_planner.PlannerTests.test_search_safeguards) ... ok
test_second_mission (test_planner.PlannerTests.test_second_mission) ... ok
test_crossings_both_directions (test_simulator.SimulatorTests.test_crossings_both_directions) ... ok
test_every_precondition_and_failure_preserves_input (test_simulator.SimulatorTests.test_every_precondition_and_failure_preserves_input) ... ok
test_loader_rejects_bad_schema (test_simulator.SimulatorTests.test_loader_rejects_bad_schema) ... ok
test_mission_requires_both_conditions (test_simulator.SimulatorTests.test_mission_requires_both_conditions) ... ok
test_public_scenarios (test_simulator.SimulatorTests.test_public_scenarios) ... ok
test_rope_trap_is_a_simulation_failure (test_simulator.SimulatorTests.test_rope_trap_is_a_simulation_failure) ... ok
test_state_rejects_invalid_values (test_simulator.SimulatorTests.test_state_rejects_invalid_values) ... ok
test_store_one_material_and_empty_after_transfer (test_simulator.SimulatorTests.test_store_one_material_and_empty_after_transfer) ... ok
test_trace_events (test_simulator.SimulatorTests.test_trace_events) ... ok
test_valid_actions_and_unchanged_inputs (test_simulator.SimulatorTests.test_valid_actions_and_unchanged_inputs) ... ok
test_validator_replays_and_checks_goal (test_simulator.SimulatorTests.test_validator_replays_and_checks_goal) ... ok

----------------------------------------------------------------------
Ran 24 tests in 0.021s

OK
```

The 24 tests are 11 simulator/validation tests plus 13 planner and bonus-scenario tests. There are no skips.

### Public scenario runs

```text
$ python -m htn_starter.runner <scenario>
```

| Scenario | Exit | Result |
| --- | --- | --- |
| `01_working_bridge` | 0 | `move_to_riverbank, cross_bridge, collect_supplies, cross_bridge, move_to_camp` |
| `02_bridge_repair` | 0 | `move_to_riverbank, repair_bridge, cross_bridge, collect_supplies, cross_bridge, move_to_camp` |
| `03_new_raft` | 0 | `move_to_riverbank, build_raft, cross_raft, collect_supplies, cross_raft, move_to_camp` |
| `04_insufficient_rope` | 0 | `Planner reported failure (None).` (expected impossible) |
| `05_camp_store` | 0 | `gather_materials, move_to_riverbank, repair_bridge, cross_bridge, collect_supplies, cross_bridge, move_to_camp` |
| `06_no_rope` | 0 | `Planner reported failure (None).` (expected impossible) |
| `07_existing_raft` | 0 | `move_to_riverbank, cross_raft, collect_supplies, cross_raft, move_to_camp` |

### Bonus scenario runs

| Scenario | Expected | Exit | Result |
| --- | --- | --- | --- |
| `08_store_split_impossible` | Unsolvable | 0 | `Planner reported failure (None).` |
| `09_raft_stranded_on_island` | Unsolvable | 0 | `Planner reported failure (None).` |
| `10_store_surplus_repair` | Solvable | 0 | `gather_materials, move_to_riverbank, repair_bridge, cross_bridge, collect_supplies, cross_bridge, move_to_camp` |
| `11_return_from_island_collected` | Solvable | 0 | `cross_bridge, move_to_camp` |
| `12_store_raft_roundtrip` | Solvable | 0 | `gather_materials, move_to_riverbank, build_raft, cross_raft, collect_supplies, cross_raft, move_to_camp` |
| `13_bridge_preferred` | Solvable | 0 | `move_to_riverbank, cross_bridge, collect_supplies, cross_bridge, move_to_camp` |
| `14_repair_mission_store` | Unsolvable for supplies | 0 | `Planner reported failure (None).` |

### Second mission runs

```text
$ python -m htn_starter.runner <scenario> --mission repair_bridge_and_return
```

| Scenario | Exit | Result |
| --- | --- | --- |
| `02_bridge_repair` | 0 | `move_to_riverbank, repair_bridge, move_to_camp` |
| `05_camp_store` | 0 | `gather_materials, move_to_riverbank, repair_bridge, move_to_camp` |
| `14_repair_mission_store` | 0 | `gather_materials, move_to_riverbank, repair_bridge, move_to_camp` |

### Greedy comparison

```text
$ python -c "<greedy comparison script>"
scenarios/02_bridge_repair.json
  HTN   : ['move_to_riverbank', 'repair_bridge', 'cross_bridge', 'collect_supplies', 'cross_bridge', 'move_to_camp']
  GREEDY: None
  HTN backtracks: 2
  GREEDY backtracks: 3
scenarios_extra/10_store_surplus_repair.json
  HTN   : ['gather_materials', 'move_to_riverbank', 'repair_bridge', 'cross_bridge', 'collect_supplies', 'cross_bridge', 'move_to_camp']
  GREEDY: None
  HTN backtracks: 2
  GREEDY backtracks: 3
```

Both greedy runs commit to the raft method, consume the only rope, fail at `collect_supplies`, and stop. The HTN planner backtracks to bridge repair and succeeds. The greedy backtrack count records failure unwinding; it does not try the next method.

### Demonstration

```text
$ python -m htn_starter.demo
...
After gather_materials:
Location: camp | Inventory: 1 wood, 2 rope
...
After build_raft:
Location: riverbank | Inventory: 0 wood, 1 rope
Camp store: 0 wood, 0 rope | Bridge: broken
Raft: riverbank | Supplies: not collected

After cross_raft:
Location: island | Inventory: 0 wood, 1 rope
...
The raft moved with us. One rope remains; this demo stops before collection.
Each successful action returned a new state; earlier states are unchanged.
```

### Runner help

```text
$ python -m htn_starter.runner --help
usage: python.exe -m htn_starter.runner [-h]
                                        [--mission {retrieve_supplies,repair_bridge_and_return}]
                                        [scenario]
...
```

## Public scenarios

All begin at camp without collected supplies. The store is empty and no raft exists except where stated.

| File in `scenarios/` | Initial resources and infrastructure | Expected |
| --- | --- | --- |
| `01_working_bridge.json` | Usable bridge; 0 wood, 1 rope | Solvable |
| `02_bridge_repair.json` | Broken bridge; 2 wood, 1 rope | Solvable via repair |
| `03_new_raft.json` | Broken bridge; 1 wood, 2 rope | Solvable via raft |
| `04_insufficient_rope.json` | Broken bridge; 1 wood, 1 rope | Impossible |
| `05_camp_store.json` | Broken bridge; inventory 0 wood, 1 rope; store 2 wood | Solvable |
| `06_no_rope.json` | Usable bridge; no materials anywhere | Impossible |
| `07_existing_raft.json` | Broken bridge; raft at riverbank; 0 wood, 1 rope | Solvable |

## Bonus scenarios

These live in `scenarios_extra/` so the public seven-case inventory stays unchanged. `expected_solvable` describes the default `retrieve_supplies` mission.

| File in `scenarios_extra/` | Initial resources and infrastructure | Expected |
| --- | --- | --- |
| `08_store_split_impossible.json` | Broken bridge; store 1 wood, 1 rope | Impossible: raft consumes the only rope, and bridge repair needs 2 wood |
| `09_raft_stranded_on_island.json` | Broken bridge; raft on island; 0 wood, 1 rope | Impossible: the raft is on the wrong side and there is not enough wood to repair |
| `10_store_surplus_repair.json` | Broken bridge; inventory 0 wood, 1 rope; store 3 wood | Solvable via repair after backtracking out of the raft trap |
| `11_return_from_island_collected.json` | Island; usable bridge; supplies already collected | Solvable with `cross_bridge`, `move_to_camp` |
| `12_store_raft_roundtrip.json` | Broken bridge; store 1 wood, 2 rope | Solvable via a raft built from store materials and used both ways |
| `13_bridge_preferred.json` | Usable bridge; 1 wood, 1 rope | Solvable via the existing bridge; no raft is built and materials are preserved |
| `14_repair_mission_store.json` | Broken bridge; store 2 wood | Impossible for supplies (no rope), but solvable for `repair_bridge_and_return` |

To add a scenario, copy a JSON file, choose a descriptive filename and `name`, set `expected_solvable`, and edit all eight state fields. Keep exactly the three top-level keys shown in existing files. Run the runner with the new file path as its argument. The expected flag is evaluation metadata, never planner input.
