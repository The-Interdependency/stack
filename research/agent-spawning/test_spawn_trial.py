"""Behavioral controls for the local recursive dispatch trial."""

import unittest

from spawn_trial import Call, Denied, Spawn, Trial, example


class DispatchTrialTests(unittest.TestCase):
    def test_recursive_results_return_to_the_requesting_run(self):
        trial = example()
        requested = [e for e in trial.events if e["status"] == "requested"]
        replies = [e for e in trial.events if e["status"] == "replied"]
        self.assertEqual([e["call_id"] for e in requested], ["c1", "c2", "c3", "c4", "c5"])
        self.assertEqual([e["call_id"] for e in replies], ["c1", "c4", "c3", "c5", "c2"])
        by_call = {e["call_id"]: e for e in replies}
        for record in requested:
            reply = by_call[record["call_id"]]
            for field in ("actor", "run_id", "parent_run_id", "root_run_id", "depth", "source"):
                self.assertEqual(reply[field], record[field])
        self.assertEqual([(e["actor"], e["run_id"], e["source"]) for e in requested], [
            ("human", "r0", "catalog-api"), ("model", "r0", "spawn"),
            ("model", "r1", "spawn"), ("model", "r2", "catalog-api"),
            ("model", "r1", "model-api")])
        self.assertEqual([(r.id, r.parent, r.depth) for r in trial.runs],
                         [("r0", None, 0), ("r1", "r0", 1), ("r2", "r1", 2)])
        self.assertEqual(by_call["c2"]["child_run_id"], "r1")
        self.assertEqual(by_call["c3"]["child_run_id"], "r2")
        self.assertEqual(requested[-1]["request"]["query"], by_call["c4"]["result"])
        self.assertEqual(by_call["c2"]["result"], "Read back amber: 7")
        self.assertEqual(trial.remaining, 3)

    def test_limits_reject_nonintegers_and_accept_zero(self):
        for name, refusal in [("budget", "budget exhausted"), ("max_depth", "depth limit"),
                              ("max_fanout", "fanout limit")]:
            for invalid in (False, True, -1, 0.5, 1.0, float("nan"), float("inf"), "1", None):
                with self.subTest(name=name, invalid=invalid), self.assertRaisesRegex(ValueError, name):
                    Trial({}, lambda task, port: task, **{name: invalid})
            with self.subTest(name=name, limit=0):
                trial = Trial({}, lambda task, port: task, **{name: 0})
                with self.assertRaisesRegex(Denied, refusal):
                    trial.human(Spawn("one", frozenset()))
                self.assertEqual(len(trial.runs), 1)

    def test_child_cannot_request_a_broader_grant(self):
        def worker(task, port):
            return port(Spawn("look up", frozenset({"other"})))

        trial = Trial({"other": str}, worker)
        model = trial.grant(trial.available)
        with self.assertRaisesRegex(Denied, "child scope exceeds"):
            model(Spawn("try widening", frozenset({"spawn"})))
        self.assertEqual(len(trial.runs), 2)
        self.assertEqual(trial.remaining, 7)
        self.assertEqual([e["status"] for e in trial.events],
                         ["requested", "requested", "denied", "failed"])

    def test_model_cannot_call_ungranted_source(self):
        effects = []
        trial = Trial({"catalog": effects.append}, lambda task, port: task)
        model = trial.grant(frozenset())
        with self.assertRaisesRegex(Denied, "outside scope"):
            model(Call("catalog", "x"))
        self.assertEqual(effects, [])
        self.assertEqual(trial.remaining, 8)

    def test_human_spawns_independently_of_root_model_control(self):
        trial = Trial({"catalog": str}, lambda task, port: port(Call("catalog", task)))
        action = Spawn("x", frozenset({"catalog"}))
        self.assertEqual(trial.human(action), "x")
        root_model = trial.grant(frozenset())
        with self.assertRaisesRegex(Denied, "outside scope"):
            root_model(action)
        self.assertEqual(trial.human(action), "x")
        with self.assertRaisesRegex(Denied, "outside scope"):
            trial.human(Spawn("without catalog", frozenset()))
        with self.assertRaisesRegex(Denied, "child scope exceeds"):
            trial.human(Spawn("unknown capability", frozenset({"extra"})))
        self.assertEqual([e["actor"] for e in trial.events if e["status"] == "replied"],
                         ["model", "human", "model", "human"])

    def test_reclaim_interrupts_human_spawn_and_permits_a_new_human_spawn(self):
        effects = []
        scope = frozenset({"spawn", "read"})
        def worker(task, port):
            if task == "first":
                return port(Spawn("reclaim", frozenset({"read"})))
            if task == "reclaim":
                trial.revoke()
            return port(Call("read", task))

        trial = Trial({"read": effects.append}, worker)
        with self.assertRaisesRegex(Denied, "revoked"):
            trial.human(Spawn("first", scope))
        self.assertEqual(effects, [])
        self.assertEqual(trial.events[-3]["run_id"], "r2")
        self.assertEqual(trial.events[-3]["status"], "denied")
        trial.human(Spawn("fresh", frozenset({"read"})))
        self.assertEqual(effects, ["fresh"])

    def test_revoke_and_regrant_do_not_reactivate_existing_ports(self):
        child_ports = []
        def worker(task, port):
            child_ports.append(port)
            return task

        trial = Trial({"status": str}, worker)
        model = trial.grant(trial.available)
        model(Spawn("child", frozenset({"status"})))
        with self.assertRaisesRegex(Denied, "run finished"):
            child_ports[0](Call("status", "late"))
        trial.revoke()
        fresh_model = trial.grant(frozenset({"status"}))
        for old_port in [model, *child_ports]:
            with self.assertRaisesRegex(Denied, "revoked"):
                old_port(Call("status", "old"))
        self.assertEqual(fresh_model(Call("status", "fresh")), "fresh")
        trial.revoke()
        self.assertEqual(trial.human(Call("status", "human")), "human")

    def test_operator_can_reclaim_control_during_nested_work(self):
        effects = []
        scope = frozenset({"spawn", "read"})
        def worker(task, port):
            if task == "child":
                return port(Spawn("grandchild", scope))
            # An operator action between model steps in this synchronous trial.
            trial.revoke()
            return port(Call("read", "late"))

        trial = Trial({"read": effects.append}, worker)
        model = trial.grant(scope)
        with self.assertRaisesRegex(Denied, "revoked"):
            model(Spawn("child", scope))
        self.assertEqual(effects, [])
        self.assertEqual(trial.remaining, 6)
        self.assertEqual(trial.events[-3]["run_id"], "r2")
        self.assertEqual(trial.events[-3]["status"], "denied")
        trial.human(Call("read", "operator"))
        self.assertEqual(effects, ["operator"])

    def test_grandchild_and_parent_share_one_action_budget(self):
        effects = []
        scope = frozenset({"spawn", "api"})
        def worker(task, port):
            if task == "one":
                return port(Spawn("two", scope))
            return port(Call("api", task))

        trial = Trial({"api": effects.append}, worker, budget=2)
        model = trial.grant(scope)
        with self.assertRaisesRegex(Denied, "budget exhausted"):
            model(Spawn("one", scope))
        self.assertEqual(trial.remaining, 0)
        self.assertEqual(effects, [])
        self.assertEqual([(e["run_id"], e["status"]) for e in trial.events[-3:]],
                         [("r2", "denied"), ("r1", "failed"), ("r0", "failed")])
        with self.assertRaisesRegex(Denied, "budget exhausted"):
            trial.human(Call("api", "another"))

    def test_depth_and_fanout_caps_precede_child_creation(self):
        scope = frozenset({"spawn"})
        def worker(task, port):
            return port(Spawn("deeper", scope))

        trial = Trial({}, worker, max_depth=1, max_fanout=1)
        model = trial.grant(scope)
        with self.assertRaisesRegex(Denied, "depth limit"):
            model(Spawn("first", scope))
        with self.assertRaisesRegex(Denied, "fanout limit"):
            model(Spawn("sibling", scope))
        self.assertEqual(len(trial.runs), 2)
        self.assertEqual(trial.remaining, 7)

    def test_failed_adapter_has_one_terminal_error_and_consumes_one_unit(self):
        def offline(_query):
            raise ValueError("fixture offline")

        trial = Trial({"api": offline}, lambda task, port: task)
        with self.assertRaisesRegex(ValueError, "fixture offline"):
            trial.human(Call("api", "x"))
        self.assertEqual(trial.remaining, 7)
        self.assertEqual([(e["call_id"], e["status"]) for e in trial.events],
                         [("c1", "requested"), ("c1", "failed")])


if __name__ == "__main__":
    unittest.main()
