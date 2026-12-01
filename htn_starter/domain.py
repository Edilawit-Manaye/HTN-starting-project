"""Task hierarchy and ordered alternative methods."""
from typing import Callable
from .world import State

Method = Callable[[State], list[str] | None]


def _gather_if_needed(state: State) -> list[str]:
    if state.location == "riverbank":
        return []
    if state.location == "camp":
        subtasks = []
        if state.store_wood + state.store_rope > 0:
            subtasks.append("gather_materials")
        subtasks.append("move_to_riverbank")
        return subtasks
    return None


# prepare_resources
def prepare_resources_gather_and_move(state: State) -> list[str] | None:
    return _gather_if_needed(state)


# reach_island
def reach_island_already_there(state: State) -> list[str] | None:
    if state.location == "island":
        return []
    return None


def reach_island_bridge_existing(state: State) -> list[str] | None:
    if state.location == "island":
        return None
    if not state.bridge_usable:
        return None
    if state.location not in ("camp", "riverbank"):
        return None
    return ["prepare_resources", "cross_bridge"]


def reach_island_raft_existing(state: State) -> list[str] | None:
    if state.location == "island":
        return None
    if state.raft_location is None or state.raft_location != "riverbank":
        return None
    if state.location not in ("camp", "riverbank"):
        return None
    return ["prepare_resources", "cross_raft"]


def reach_island_raft_new(state: State) -> list[str] | None:
    if state.location == "island":
        return None
    if state.raft_location is not None:
        return None
    if (state.wood + state.store_wood) < 1 or (state.rope + state.store_rope) < 1:
        return None
    return ["prepare_resources", "build_raft", "cross_raft"]


def reach_island_bridge_repair(state: State) -> list[str] | None:
    if state.location == "island":
        return None
    if state.bridge_usable:
        return None
    if (state.wood + state.store_wood) < 2:
        return None
    return ["prepare_resources", "repair_bridge", "cross_bridge"]


# return_to_camp
def return_to_camp_already_there(state: State) -> list[str] | None:
    if state.location == "camp":
        return []
    return None


def return_to_camp_bridge(state: State) -> list[str] | None:
    if state.location == "camp":
        return None
    if not state.bridge_usable:
        return None
    if state.location == "riverbank":
        return ["move_to_camp"]
    if state.location == "island":
        return ["cross_bridge", "move_to_camp"]
    return None


def return_to_camp_raft(state: State) -> list[str] | None:
    if state.location == "camp":
        return None
    if state.location == "riverbank":
        return ["move_to_camp"]
    if state.location == "island" and state.raft_location == "island":
        return ["cross_raft", "move_to_camp"]
    return None


# retrieve_supplies
def retrieve_supplies_already_done(state: State) -> list[str] | None:
    if state.supplies_collected and state.location == "camp":
        return []
    return None


def retrieve_supplies_return_only(state: State) -> list[str] | None:
    if state.supplies_collected and state.location != "camp":
        return ["return_to_camp"]
    return None


def retrieve_supplies_standard(state: State) -> list[str] | None:
    if state.supplies_collected and state.location == "camp":
        return None
    return ["reach_island", "collect_supplies", "return_to_camp"]


# repair_bridge_and_return
def repair_bridge_and_return_already_done(state: State) -> list[str] | None:
    if state.bridge_usable and state.location == "camp":
        return []
    return None


def repair_bridge_and_return_repair(state: State) -> list[str] | None:
    if state.bridge_usable:
        return None
    if (state.wood + state.store_wood) < 2:
        return None
    return ["prepare_resources", "repair_bridge", "move_to_camp"]


def repair_bridge_and_return_no_repair(state: State) -> list[str] | None:
    if not state.bridge_usable:
        return None
    if state.location == "camp":
        return None
    return ["return_to_camp"]


METHODS: dict[str, list[Method]] = {
    "prepare_resources": [prepare_resources_gather_and_move],
    "reach_island": [
        reach_island_already_there,
        reach_island_bridge_existing,
        reach_island_raft_existing,
        reach_island_raft_new,
        reach_island_bridge_repair,
    ],
    "return_to_camp": [
        return_to_camp_already_there,
        return_to_camp_bridge,
        return_to_camp_raft,
    ],
    "retrieve_supplies": [
        retrieve_supplies_already_done,
        retrieve_supplies_return_only,
        retrieve_supplies_standard,
    ],
    "repair_bridge_and_return": [
        repair_bridge_and_return_already_done,
        repair_bridge_and_return_repair,
        repair_bridge_and_return_no_repair,
    ],
}
