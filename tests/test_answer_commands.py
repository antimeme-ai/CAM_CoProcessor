"""A different tie at unchanged maxima can hide an undeclared pass."""

import os
import shutil
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import table
from scripts.marks.forecast import comparison
from scripts.workbench import protocol as lab
from tests.test_browser_physics import browser as run_js


def browser(code, raw):
    return run_js(code, raw, Path("scripts/answer/commands.js").read_text())


@unittest.skipUnless(
    shutil.which("node") and shutil.which("cargo"), "needs the physical solver"
)
class Tied(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lab.build()
        cls.bank = comparison()
        cls.support = table(Path("docs/results/marks/assessment/support.tsv"), 22)

    def issue(self, a=3921, b=249795):
        i = np.searchsorted(self.bank.ids, b)
        req = lab.drawn(a, b, self.bank.grid[i].tobytes())
        return req, lab.run(req), self.support[i, 1:].astype("u1").tobytes()

    def test_view_checks_commands(self):
        q, r, counts = self.issue()
        stop = bytes.fromhex("44000000030044000d0000000000070044000d0000000000")
        other = r[:40532] + stop + r[41544:]
        self.assertEqual(len(r), 57620)
        self.assertEqual(lab.Experiment.read(q, r).joined(4, 7)[1].remaining, 0)
        self.assertEqual(lab.Experiment.read(q, other).joined(4, 7)[1].remaining, 13)
        for data, expected in [(r, b"good"), (other, b"bad")]:
            result = browser(
                """
const req=raw.slice(0,463), full=raw.slice(463,484), response=raw.slice(484);
let result;
try {
  const x = decodePaired(req,response,full);
  const commands=fs.readFileSync("docs/results/answer/commands.bin");
  checkCommands(req,x,commands);
  result='good';
} catch(error) {
  if(!error.message.startsWith("Invalid experiment")) throw error;
  result='bad';
}
process.stdout.write(result);
""",
                q + counts + data,
            )
            self.assertEqual(result, expected)

    def test_genuine_comparator_ties(self):
        from scripts.answer import commands

        for a, b, start, end, stop in [
            (3921, 12052, 29133, 33060, 5488),
            (4880, 20428, 29233, 33224, 5520),
        ]:
            q, r, d = self.issue(a, b)
            changed = r[:start] + r[1589:stop] + r[end:]
            old = lab.Experiment.read(q, r)
            x = lab.Experiment.read(q, changed)
            self.assertEqual(old.total(8), x.total(8))
            self.assertNotEqual(old.before[8].commands(), x.before[8].commands())
            with self.assertRaisesRegex(ValueError, "comparator"):
                commands.check(q, x, commands.read())
            result = browser(
                """
const req=raw.slice(0,463);
const x=decodePaired(req,raw.slice(484),raw.slice(463,484));
try {
  checkCommands(req,x,fs.readFileSync("docs/results/answer/commands.bin"));
  process.stdout.write("missed");
} catch(e) {if(!e.message.startsWith("Invalid experiment")) throw e;process.stdout.write("caught");}
""",
                q + d + changed,
            )
            self.assertEqual(result, b"caught")

    def test_same_comparator_old_session(self):
        q, r, counts = self.issue(3921, 12052)
        self.assertEqual(
            browser(
                """
const req=raw.slice(0,463), d=raw.slice(463,484), x=decodePaired(req,raw.slice(484),d);
const cmd=fs.readFileSync("docs/results/answer/commands.bin");
checkCommands(req,x,cmd);
new DataView(req.buffer).setUint16(7,3926,true);
try {checkCommands(req,x,cmd);process.stdout.write("missed");}
catch(e) {if(!e.message.startsWith("Invalid experiment")) throw e;process.stdout.write("caught");}
""",
                q + counts + r,
            ),
            b"caught",
        )

    def test_preserve_underlying_buffer(self):
        q, r, d = self.issue(3929, 12052)
        self.assertEqual(
            browser(
                """
const bytes=Buffer.from(raw);
const x=decodePaired(bytes.subarray(0,463),bytes.subarray(484),bytes.subarray(463,484));
process.stdout.write(sameBytes(raw,bytes)&&x.scores[1].total===9 ? "yes":"no");
""",
                q + d + r,
            ),
            b"yes",
        )

    def test_binding_and_comparator(self):
        from scripts.answer import commands

        raw = commands.read()
        for a, b in [
            (3921, 249795),
            (3929, 12052),
            (4880, 20428),
            (4496, 144057),
            (4329, 10945),
        ]:
            q, r, d = self.issue(a, b)
            issued = lab.Experiment.read(q, r)
            commands.check(q, issued, raw)
            bad = bytearray(raw)
            i = np.searchsorted(self.bank.ids[self.bank.panel != 4], b)
            bad[16 + 215 * i + 5] ^= 1
            with self.assertRaises(ValueError):
                commands.check(q, issued, bad)
            with self.assertRaises(ValueError):
                commands.check(q, issued, raw[:-1])
            wrong = lab.Experiment.read(q, r)
            wrong.before[8] = next(
                t for t in wrong.before.values() if t != wrong.before[8]
            )
            with self.assertRaises(ValueError):
                commands.check(q, wrong, raw)
            result = browser(
                """
const commands=fs.readFileSync("docs/results/answer/commands.bin"), q=raw.slice(0,463);
const x=decodePaired(q,raw.slice(484),raw.slice(463,484));
checkCommands(q,x,commands);
const old=x.before[8];
x.before[8]=x.before.find(t=>t && (t.first!==old.first || !sameTree(t,old)));
try {checkCommands(q,x,commands);process.stdout.write("missed");}
catch(e) {if(!e.message.startsWith("Invalid experiment")) throw e;process.stdout.write("caught");}
""",
                q + d + r,
            )
            self.assertEqual(result, b"caught")

    @unittest.skipUnless(
        os.environ.get("CAM_ADVANCE") and os.environ.get("CAM_MARKS_RUN"),
        "needs complete physical histories",
    )
    def test_generated_choices(self):
        from scripts.answer import commands

        bank = Path(os.environ["CAM_ADVANCE"])
        marks = Path(os.environ["CAM_MARKS_RUN"]) / "physical"
        self.assertEqual(commands.compute(bank, marks), commands.OUT.read_bytes())
