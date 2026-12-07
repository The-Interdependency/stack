"""Matched simulated clocks sharing the campaign's addressed decision policy."""
from ahbg.campaign.controllers import ORDERS, Scripted


def trial(paused, delivery_ms, decision_ms, changes_at=10):
    def view(t):
        return {"center": "occupied" if t < changes_at else "clear",
                "diary": [{"from": "commander", "text": ORDERS[0]}]}

    action_at = delivery_ms + decision_ms  # observation sampled at zero
    world_at = 0 if paused else action_at
    controller = Scripted()
    choice = controller.choose(view(0))
    fresh_choice = controller.choose(view(world_at))
    return action_at, choice, fresh_choice


def test_world_clock_crossing_with_matched_observation_and_decision():
    for delivery, decision in [(0, 10), (7, 3), (10, 0), (11, 4)]:
        assert trial(True, delivery, decision) == (delivery + decision, "A", "A")
        assert trial(False, delivery, decision) == (delivery + decision, "A", "B")
    for paused in (True, False):
        assert trial(paused, 7, 2) == (9, "A", "A")
