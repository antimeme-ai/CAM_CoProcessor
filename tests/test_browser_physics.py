"""Exercise the JavaScript reader against good and subtly wrong native replies."""

import functools
import shutil
import struct
import subprocess
import unittest
from pathlib import Path

from scripts.workbench import build
from scripts.workbench import protocol as lab

HERE = Path("scripts/workbench")


@functools.cache
def old(a, b):
    req = lab.pair(a, b)
    req = req[:4] + bytes([4]) + req[5:]
    return req, lab.run(req)


def browser(code, raw, extra=""):
    js = build.physical_source() + (HERE / "data.js").read_text()
    program = f"""{js}
{extra}
const fs=require('node:fs');const raw=new Uint8Array(fs.readFileSync(0));
{code}"""
    return subprocess.check_output(["node", "-e", program], input=raw)


def reply(request, raw):
    return browser(
        """const req=raw.subarray(0,raw[4]===4?15:463), rest=raw.subarray(req.length);
let result;
try {
  const view=new DataView(req.buffer);
  result=req[4]===4?decode([view.getUint16(7,true),view.getUint16(9,true),...req.subarray(11)],rest):decodePaired(req,rest);
} catch(error){
  if(!(error instanceof RangeError)&&!error.message.startsWith("Invalid experiment")) throw error;
  process.stdout.write("rejected");process.exit(0);
}
for (const t of [...result.before,...result.after].filter(Boolean)){
  for(const [h,row] of t.trials.entries()) if(row){
    const steps=row.steps.flatMap(s=>[s.code,s.reading,s.mask]);
    const line=[h,row.steps.length,...steps,...Array(6-steps.length).fill(0),row.mask,row.declared,Number(!row.left),row.left,0,row.optional,row.steps.filter(s=>s.depth===0).length];
    console.log(line.join(" "));
  }
}""",
        request + raw,
    )


def original(req, raw):
    x = lab.Experiment.read(req, raw)
    return "".join(
        " ".join(map(str, t.track(h))) + "\n"
        for m in (x.before, x.after)
        for tree in m.values()
        for h, t in tree.trials.items()
    ).encode()


@unittest.skipUnless(
    shutil.which("node") and shutil.which("cargo"), "needs Node and native searches"
)
class PhysicalReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lab.build()

    def malformed(self, request, raw):
        with self.assertRaises(ValueError):
            lab.Experiment.read(request, raw)
        self.assertEqual(reply(request, raw)[:8], b"rejected")

    def test_browser_corruptions(self):
        req, data = old(3929, 4517)
        self.assertEqual(reply(req, data), original(req, data))
        for name, edits in [
            ("impossible corner", [(1728, 0)]),
            ("shifted depth", [(1736 + 87, 0), (1736 + 104, 3)]),
            ("impossible first limit", [(570, 1)]),
        ]:
            with self.subTest(case=name):
                changed = bytearray(data)
                for k, v in edits:
                    changed[k] = v
                self.malformed(req, bytes(changed))
        with self.subTest(case="permuted branches"):
            self.malformed(
                req, data[:1698] + data[1702:1706] + data[1698:1702] + data[1706:]
            )

    def test_distorted_probe(self):
        req, data = old(3921, 4518)
        r = lab.Reader(req, data)
        r.i += 554 + 1125
        for k in lab.CODES:
            _, _, n = r.get("BHB")
            r.i += 4 * n
            for _ in range(8):
                size = r.get("4B3H")[1]
                for i in range(size):
                    offset = r.i
                    s = lab.Step.read(r)
                    if s.code <= 225:
                        changed = bytearray(data)
                        changed[offset + 2] += 1
                        self.malformed(req, bytes(changed))
                        return
        self.fail("no probe in the example")

    def test_unreachable_and_empty(self):
        for low, label in ((0, 1), (1, 65536), (1, 2**32 - 1)):
            req = lab.drawn(3929, label, bytes([low, 1]) + bytes(448))
            data = lab.run(req)
            self.assertEqual(reply(req, data), original(req, data))
            self.malformed(req, data + b"\0")
            self.malformed(req, data[:-1])
            self.malformed(req, data[:4] + b"\x04" + data[5:])

    def test_second_job_already_finished(self):
        req = lab.drawn(3929, 1, bytes(450))
        data = lab.run(req)
        self.assertEqual(reply(req, data), original(req, data))
        r = lab.Reader(req, data)
        r.i += 1125
        for k in lab.CODES:
            lab.Tree.read(r, k, 255, lab.standard(3929))
        # The first second-piece tree has a single member. A redundant
        # probe of untouched site 0 preserves all depths, counts and masks.
        pos = r.i
        self.assertEqual(r.get("BHB4B3H"), (1, 0, 0, 1, 0, 1, 1, 0, 0, 0))
        header = struct.pack("<BHBBBH4B3H", 1, 1, 1, 0, 1, 0, 1, 1, 1, 1, 0, 0, 0)
        step = struct.pack("<H6B", 1, 0, 0, 0, 0, 1, 0) + bytes(225)
        changed = data[:pos] + header + step + data[r.i :]
        self.malformed(req, changed)

    def test_switch_and_probe_on_saved_example(self):
        from scripts.marks.forecast import comparison

        b = comparison()
        req = lab.drawn(3929, 12052, b.grid[b.ids == 12052].tobytes())
        data = lab.run(req)
        self.assertEqual(reply(req, data), original(req, data))
        self.malformed(
            req,
            data[:5129]
            + data[9129:13132]
            + data[9128:9129]
            + data[5129:9128]
            + data[13132:],
        )
        for a, bnum in [(3921, 249795), (4880, 20428), (4496, 144057)]:
            req = lab.drawn(a, bnum, b.grid[b.ids == bnum].tobytes())
            good = lab.run(req)
            self.assertEqual(reply(req, good), original(req, good))

    def test_standard(self):
        ids = [*lab.GOALS, *range(7001, 7097)]
        raw = struct.pack("<1272H", *ids)
        answer = browser(
            """const view=new DataView(raw.buffer);
for(let i=0;i<raw.length;i+=2)process.stdout.write(standard(view.getUint16(i,true)));""",
            raw,
        )
        self.assertEqual(answer, b"".join(lab.standard(a) for a in ids))
