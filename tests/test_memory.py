"""Check live worker protocol, heap observations and UI navigation."""

import gc
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

from lab.heaptrace import DEMO, LIMIT_FIELDS, LIMIT_OBJECTS, LIMIT_FRAMES, line_stops
from lab.microscope import inspect_code
from lab.window import Lab, create_app


class Heap(unittest.TestCase):
    def capture(self, code):
        callbacks = gc.callbacks.copy()
        r = inspect_code(code, True)
        self.assertEqual(gc.callbacks, callbacks)
        self.assertFalse(r["error"], r["error"])
        self.assertEqual(len(r["states"]), len(r["events"]))
        for state in r["states"]:
            self.assertNotIn("error", state)
            tokens = {o["id"] for o in state["objects"]}
            for node in state["frames"] + state["objects"]:
                for k, v, target, weak in node["rows"]:
                    self.assertTrue(not target or target in tokens)
        return r

    def test_duplicate_reference_mutation_and_return(self):
        r = self.capture("def change(x):\n    x.append(3)\n    return x\na=[1]\nb=change(a)\nprint(a is b)")
        self.assertEqual(r["output"], "True\n")
        pair = next(s for s in r["states"] if len(s["frames"]) == 2)
        self.assertEqual(len(pair["objects"]), 1)
        self.assertEqual([f["rows"][0][2] for f in pair["frames"]], [1, 1])
        self.assertEqual(len(pair["objects"][0]["rows"]), 1)
        tail = r["states"][-1]
        self.assertEqual(len(tail["objects"]), 1)
        self.assertEqual([x[2] for x in tail["frames"][0]["rows"]], [1, 1])
        self.assertEqual(len(tail["objects"][0]["rows"]), 2)
        self.assertGreater(tail["objects"][0]["size"], 0)

    def test_weak_edges_and_collection(self):
        r = self.capture(
            DEMO.replace("import gc", "import gc,weakref").replace(
                "del root", "w=weakref.ref(root)\ndel root"
            )
        )
        unrooted = next(s for s in r["states"] if len([o for o in s["objects"] if o.get("unrooted")]) == 2)
        self.assertTrue(unrooted["objects"][2]["rows"][0][-1])
        self.assertEqual(unrooted["objects"][0]["rows"][1][2], 2)
        self.assertEqual(unrooted["objects"][1]["rows"][1][2], 1)
        idx = next(i for i, s in enumerate(r["states"]) if s["cleared"] == [1, 2])
        self.assertIn(idx, line_stops(r["states"]))
        self.assertGreaterEqual(r["states"][idx]["gc"][-1][1], 2)
        self.assertEqual(r["states"][idx]["objects"][0]["rows"][0][1], "None")

    def test_address_reuse_and_list_cycle(self):
        r = self.capture("a = []\nx = a\ndel a\ndel x\nprint(1)")
        self.assertEqual(r["states"][-1]["objects"], [])
        r = self.capture("import gc\ngc.disable()\na=[]\na.append(a)\ndel a\ngc.collect()\ngc.enable()")
        old = next(s for s in r["states"] if any(o.get("unrooted") for o in s["objects"]))
        self.assertEqual(old["objects"][0]["rows"][0][2], old["objects"][0]["id"])
        self.assertEqual(r["states"][-1]["objects"], [])

    def test_release_before_gc(self):
        r = self.capture("import gc\ngc.disable()\nclass X: pass\nx=X()\ndel x\nprint('ok')\ngc.enable()")
        self.assertTrue(any(s["cleared"] and not s["gc"] for s in r["states"]))

    def test_slots_dict_and_no_user_hooks(self):
        r = self.capture("""class Slot:
    __slots__ = ('ref',)
    def __repr__(self):
        print('repr called')
    def __sizeof__(self):
        print('size called')
    @property
    def visible(self):
        print('property called')

s = Slot()
s.ref = [1]
data = {'a': s, 'b': s}
print('ok')""")
        self.assertEqual(r["output"], "ok\n")
        state = r["states"][-1]
        mapping = next(n for n in state["objects"] if n["title"] == "dict [2]")
        self.assertEqual(mapping["rows"][0][2], mapping["rows"][1][2])
        instance = next(n for n in state["objects"] if n["title"] == "Slot")
        self.assertEqual(instance["rows"][0][0], ".ref")
        self.assertIsNone(instance["size"])

    def test_limits(self):
        r = self.capture("def f(n):\n    x=[[k] for k in range(5)]\n    if n: f(n-1)\nf(12)")
        self.assertTrue(any(s["limited"] for s in r["states"]))
        for s in r["states"]:
            self.assertLessEqual(len(s["frames"]), LIMIT_FRAMES)
            self.assertLessEqual(len(s["objects"]), LIMIT_OBJECTS)
            self.assertTrue(all(len(o["rows"]) <= LIMIT_FIELDS for o in s["objects"]))


class MemoryUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or create_app()
        if os.getenv("LAB_BINARY"):
            for name, value in (
                ("executable", str(Path(os.environ["LAB_BINARY"]).resolve())),
                ("frozen", True),
            ):
                p = patch.object(sys, name, value, create=True)
                p.start()
                cls.addClassCleanup(p.stop)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w = Lab(tmp.name)
        self.addCleanup(self.w.close)
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.open_internals()
        self.w.show()
        self.b = self.w.inside
        self.b.lab_btn.click()
        self.app.processEvents()

    def wait(self, done=False):
        start = time.monotonic()
        while self.b.job and (done or not self.b.waiting):
            self.assertLess(time.monotonic() - start, 9)
            QTest.qWait(15)
        self.app.processEvents()

    def test_demo_and_navigation(self):
        b = self.b
        self.assertTrue(b.memory and b.custom)
        self.assertEqual(len(b.board.canvas.nodes), 2)
        self.assertEqual(b.edit.marker, 11)
        b.board.gc_btn.click()
        self.assertEqual(b.board.states[b.board.idx]["cleared"], [1, 2])
        self.w.step(-1)
        self.assertTrue(all(n.get("unrooted") for n in b.board.canvas.nodes.values()))
        self.w.resize(1090, 690)
        self.app.processEvents()
        self.assertFalse(b.board.grab().isNull())
        index = b.board.idx
        self.w.translate()
        self.assertEqual(self.w.inside.board.idx, index)
        self.assertTrue(self.w.inside.custom)
        self.w.inside.leave_memory()
        self.assertFalse(self.w.inside.memory)

    def test_genuine_pause_history_and_resume(self):
        b = self.b
        file = self.w.profile / "effect.txt"
        b.edit.setPlainText(
            f"from pathlib import Path\nx=[]\nPath({str(file)!r}).write_text('once')\nx.append(9)\nprint(x)"
        )
        b.live_btn.click()
        self.wait()
        self.assertTrue(b.waiting and b.live)
        self.assertFalse(file.exists())
        self.assertTrue(b.edit.isReadOnly())
        self.assertFalse(b.job[2].isActive())
        while b.edit.marker != 3:
            self.w.step(1)
            self.wait()
            self.assertTrue(b.waiting)
        self.assertFalse(file.exists())
        self.w.step(1)
        self.wait()
        self.assertTrue(file.exists())
        file.write_text("keep")
        count = len(b.board.states)
        self.w.step(-1)
        self.w.step(1)
        self.assertEqual(len(b.board.states), count)
        self.assertEqual(file.read_text(), "keep")
        b.board.grain.setCurrentIndex(1)
        self.w.step(1)
        self.wait()
        self.assertEqual(len(b.board.states), count + 1)
        b.live_btn.click()
        self.wait(done=True)
        self.assertEqual(b.result["output"], "[9]\n")
        self.assertFalse(b.live or b.edit.isReadOnly())
        self.assertEqual(b.board.idx, len(b.board.states) - 1)
        self.assertEqual(file.read_text(), "keep")

    def test_cancel_auto_and_compile(self):
        b = self.b
        b.edit.setPlainText("a=[2]\nb=a\nprint(len(b))")
        b.start_live()
        self.wait()
        folder = Path(b.job[1].name)
        self.w.cancel()
        self.assertFalse(folder.exists())
        self.assertFalse(b.poll.isActive())
        b.compile.click()
        self.wait(done=True)
        self.assertFalse(b.board.states)
        b.live_btn.click()
        self.wait()
        b.board.speed.setCurrentIndex(3)
        self.w.play()
        self.wait(done=True)
        self.assertEqual(b.result["output"], "1\n")
        self.assertEqual(len(b.board.canvas.nodes), 1)
        b.edit.setPlainText("# unfinished")
        self.assertFalse(b.board.states)
        b.leave_memory()
        self.assertNotEqual(b.edit.toPlainText(), "# unfinished")
        b.open_memory()
        self.assertEqual(b.edit.toPlainText(), "# unfinished")
        self.assertFalse(b.result)
