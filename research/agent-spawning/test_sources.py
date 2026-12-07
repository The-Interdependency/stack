"""Replay the pinned A0 archive described in SOURCE_RECEIPT.json (Erin Spencer)."""

import asyncio
import hashlib
import importlib.util
import json
import sys
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import ModuleType
from unittest.mock import AsyncMock, Mock, patch


HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "upstream" / "a0" / "archive"
SERVICES = ARCHIVE / "python" / "services"
A0_COMMIT = "39ca3daef999129668bbb1918eda0280e8a6a557"
ARCHIVE_TREE = "573843696f7090e5164488f782e38eaccc5b64bd"


def load_source(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # Read the pinned bytes directly so replay leaves the source snapshot clean.
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


class SourceReceiptTests(unittest.TestCase):
    def test_import_inventory_and_content(self):
        receipt = json.loads((HERE / "SOURCE_RECEIPT.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["repository"], "The-Interdependency/a0")
        self.assertEqual(receipt["commit"], A0_COMMIT)
        self.assertEqual(receipt["archive_tree"], ARCHIVE_TREE)
        self.assertEqual(receipt["local_root"], "upstream/a0")
        root = HERE / receipt["local_root"]
        paths = [record["path"] for record in receipt["files"]]
        self.assertCountEqual(paths, [
            path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
        ])
        self.assertTrue({
            "archive/LICENSE",
            "archive/python/services/run_context.py",
            "archive/python/services/tools/sub_agent_spawn.py",
        }.issubset(paths))
        for record in receipt["files"]:
            with self.subTest(source=record["path"]):
                contents = (root / record["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(contents).hexdigest(), record["sha256"])
                blob = f"blob {len(contents)}\0".encode("ascii") + contents
                self.assertEqual(hashlib.sha1(blob).hexdigest(), record["git_blob"])


class ArchivedBehaviorTests(unittest.IsolatedAsyncioTestCase):
    async def test_nested_lineage_and_concurrent_sibling_restore(self):
        ctx = load_source("archived_run_context", SERVICES / "run_context.py")
        observations = {}

        async def visit(name, parent, depth, children=()):
            self.assertEqual(ctx.get_current_run_id(), parent)
            token = ctx.bind_run(name, depth, "root", parent)
            try:
                await asyncio.sleep(0)  # Let the sibling bind its own context.
                observations[name] = (ctx.get_current_parent_run_id(),
                                      ctx.get_current_root_run_id(), ctx.get_current_depth())
                await asyncio.gather(*(visit(child, name, depth + 1, descendants)
                                       for child, descendants in children))
                self.assertEqual(ctx.get_current_run_id(), name)
            finally:
                ctx.reset_run(token)
            self.assertEqual(ctx.get_current_run_id(), parent)

        await visit("root", None, 0, (("left", (("leaf", ()),)), ("right", ())))
        self.assertEqual(observations, {
            "root": (None, "root", 0), "left": ("root", "root", 1),
            "right": ("root", "root", 1), "leaf": ("left", "root", 2),
        })
        self.assertIsNone(ctx.get_current_run_id())

    async def test_archived_spawn_acknowledges_a_failed_insert(self):
        ctx = load_source("archived_run_context", SERVICES / "run_context.py")
        session = Mock()
        session.execute = AsyncMock(side_effect=RuntimeError("fixture insert failed"))
        logger = Mock()

        @asynccontextmanager
        async def get_session():
            yield session

        # Only dependency boundaries are synthetic. The queue handler and run
        # context are the original functions from the checked A0 source files.
        packages = {name: ModuleType(name) for name in (
            "a0fixture", "a0fixture.services", "a0fixture.services.tools",
            "a0fixture.database", "a0fixture.services.run_logger",
            "a0fixture.services.spawn_caps", "sqlalchemy",
        )}
        packages["sqlalchemy"].text = str
        packages["a0fixture.database"].get_session = get_session
        packages["a0fixture.services.run_context"] = ctx
        packages["a0fixture.services.run_logger"].get_run_logger = lambda: logger
        caps = packages["a0fixture.services.spawn_caps"]
        caps.caps_description_tail = lambda: ""
        caps.check_can_spawn = AsyncMock(return_value={})
        caps.SpawnCapExceeded = RuntimeError

        with patch.dict(sys.modules, packages):
            spawn = load_source("a0fixture.services.tools.sub_agent_spawn",
                                SERVICES / "tools" / "sub_agent_spawn.py")
            token = ctx.bind_run("parent", 1, "root", "root")
            try:
                reply = json.loads(await spawn.handle(task="fixture"))
            finally:
                ctx.reset_run(token)

        session.execute.assert_awaited_once()
        statement, params = session.execute.await_args.args
        self.assertIn("INSERT INTO agent_runs", statement)
        logger.emit.assert_any_call("error", {"stage": "insert_run", "error": "fixture insert failed"},
                                    level="ERROR")
        self.assertEqual(params["id"], reply["run_id"])
        self.assertEqual((reply["status"], reply["parent_run_id"], reply["depth"]),
                         ("spawned", "parent", 2))


if __name__ == "__main__":
    unittest.main()
