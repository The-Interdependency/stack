"""Measure attachment hop distance on a role graph extracted from parser events.

Predicate arguments attach directly. A vocative attaches to the speech act,
which also contains the predicate. One edge has unit cost in this probe.
"""
import re
from collections import deque


from english_gonol.punctuation import parse_punctuation


def attachment_distance(source):
    graph = {}
    def connect(left, right):
        graph.setdefault(left, []).append(right)
        graph.setdefault(right, []).append(left)

    event, = [e for e in parse_punctuation(source)["events"]
              if e["rule"] in {"argument.object", "argument.name", "comma.vocative"}]
    predicate, target = tuple(event["predicate"]), tuple(event["target"])
    connect(predicate, "speech act")
    connect("speech act" if event["role"] == "addressee" else predicate, target)
    queue = deque([(predicate, 0)])
    seen = set()
    while queue:
        node, distance = queue.popleft()
        if node == target:
            return distance
        if node not in seen:
            seen.add(node)
            queue.extend((other, distance + 1) for other in graph[node])
    raise ValueError("unreachable attachment")


def test_matched_punctuation_distance():
    for left, right in [
        ("Let's eat Grandma!", "Let's eat, Grandma!"),
        ("Call me Jo.", "Call me, Jo."),
    ]:
        assert re.findall(r"\w+", left) == re.findall(r"\w+", right)
        assert (attachment_distance(left), attachment_distance(right)) == (1, 2)
        assert attachment_distance(left[:-1] + ".") == 1
