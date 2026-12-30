"""Run with Playwright, Chromium and the page saved on disk."""

import base64
import os
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.workbench.protocol import BASE, GOALS, batch, edit, pair, run

FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "lab.html"


def ready(page):
    page.wait_for_selector("html[data-ready='yes']", timeout=25000)


def wait(p, expr, arg=None):
    # Playwright's wait_for_function uses eval inside the page. Keep the
    # offline policy intact and poll observable fields through the driver.
    for _ in range(500):
        if p.evaluate(expr, arg):
            return
        p.wait_for_timeout(40)
    raise AssertionError((expr, arg, p.url, p.locator("#warning").text_content()))


def start(page):
    page.goto(FILE.resolve().as_uri())
    ready(page)


def value(p, selector, field):
    return p.locator(selector).get_attribute("data-" + field)


def view(
    p,
    scene=0,
    mode=0,
    pin=0,
    body=3,
    phase=0,
    left=(3921, 4517),
    right=(3921, 4518),
    side=0,
):
    def pack(job):
        return list(job) + [255, 0] * ((6 - len(job)) // 2)

    raw = [
        1,
        scene,
        side,
        mode,
        pin,
        body,
        phase,
        0,
        104,
        120,
        *pack(left),
        *pack(right),
    ]
    p.evaluate("args=>location.hash=args.join('.')", raw)
    wait(
        p,
        """args=>document.documentElement.dataset.ready==='yes'
        && Number(document.querySelector("#A").dataset.goal)===args[0]
        && Number(document.querySelector("#B").dataset.goal)===args[1]
        && Number(document.querySelector("#body").value)===args[2]
        && Number(document.querySelector("#step").dataset.step)===args[3]""",
        arg=[*(right if side else left)[:2], body, phase],
    )
    p.wait_for_timeout(30)


def binary(p):
    requests = [
        batch(*map(edit, GOALS)),
        pair(3921, 4517),
        pair(3921, 4517, (9, 12), (85, 5)),
        pair(3921, 4113, (137, 0), (138, 0)),
        pair(4753, 4518),
        pair(4699, 6002),
        pair(7096, 6024),
        pair(3921, 4517, (0, 4), (200, 1)),
        pair(3921, 4517, (116, 1)),
        pair(3929, 4113),
        pair(3929, 4886, (88, 16)),
        pair(3921, 4517, (120, 0)),
    ]
    for raw in requests + [x[:4] + bytes([x[4] + 2]) + x[5:] for x in requests]:
        result = p.evaluate(
            """async raw=>{
          const src=document.getElementById("runtime").textContent;
          const asset=URL.createObjectURL(new Blob([src],{type:"text/javascript"}));
          const worker=new Worker(asset);
          const data=await new Promise((resolve,reject)=>{
              worker.onerror=event=>reject(Error(event.message));
              worker.onmessage=({data})=>resolve(data);
              worker.postMessage([73,Uint8Array.from(raw),document.getElementById("binary").textContent.trim()]);
          });
          worker.terminate(); URL.revokeObjectURL(asset);
          if(data[0]!==73 || data[1]!==0) throw Error(data[2]);
          let s=''; for(const b of data[2]) s+=String.fromCharCode(b);
          return btoa(s)
        }""",
            list(raw),
        )
        assert base64.b64decode(result) == run(raw), raw[:15]


def fingerprint(p):
    # Every observer label, title, SVG shape, disabled control and text.
    return p.locator("#observer").inner_html()


def numerical(p):
    start(p)
    assert value(p, "#A", "request") == "3317" and value(p, "#A", "paid") == "0"
    assert value(p, "#A", "mask") == "255" and value(p, "#B", "mask") == ""
    assert [value(p, s, "total") for s in ("#left", "#right")] == ["8", "9"]
    assert [value(p, s, "code") for s in ("#left", "#right")] == ["0", "1"]
    for k, row in ((0, [8, 8]), (1, [7, 9])):
        assert (
            p.locator(f'#matrix tr[data-code="{k}"] [data-total]').evaluate_all(
                "cells=>cells.map(c=>Number(c.dataset.total))"
            )
            == row
        )
    p.click("#right")
    assert value(p, "#A", "request") == "1860"
    p.click("#next")
    assert value(p, "#A", "reply") == "2" and value(p, "#A", "mask") == "102"
    p.click("#next")
    assert value(p, "#A", "request") == "38" and value(p, "#A", "reply") == ""
    p.click("#next")
    assert value(p, "#A", "reply") == "0" and value(p, "#A", "mask") == "6"
    p.click("#jumpB")
    assert value(p, "#B", "request") == "2607" and value(p, "#B", "mask") == "6"
    p.click("#next")
    assert value(p, "#B", "reply") == "2" and value(p, "#B", "mask") == "4"
    p.select_option("#pin", "1")
    p.click("#left")
    assert value(p, "#B", "reply") == "2" and value(p, "#B", "mask") == "6"
    assert value(p, "#left", "total") == "7"
    p.click("#next")
    assert value(p, "#B", "request") == "2689"
    p.click("#end")
    assert value(p, "#current", "total") == "0"
    p.click("#right")
    assert value(p, "#current", "total") == "1"
    assert value(p, "#B", "request") == "3374"
    p.select_option("#scene", "1")
    ready(p)
    assert value(p, "#right", "total") == "8"
    p.click('[data-mode="1"]')
    assert value(p, "#right", "total") == "9"
    for s, values in [(3, [8, 6]), (4, [9, 7]), (5, [8, 7]), (6, [8, 7])]:
        p.select_option("#scene", str(s))
        ready(p)
        assert [int(value(p, b, "total")) for b in ("#left", "#right")] == values
    assert "exact" in p.locator("#geometry").inner_text().lower()
    p.click("#right")
    assert "9" in p.locator("#geometry").inner_text()


def observer(p):
    # An uncommitted reply cannot silently disclose whether we will stop.
    view(p, mode=2, body=1, left=(3929, 4113))
    assert value(p, "#A", "request") == "2004"
    a = fingerprint(p)
    p.select_option("#body", "2")
    assert fingerprint(p) == a
    p.click("#next")
    p.click("#next")
    assert value(p, "#A", "request") == "2689"
    p.select_option("#body", "1")
    assert value(p, "#step", "step") == "4" and value(p, "#A", "paid") == "1"
    assert value(p, "#A", "request") == "2004" and value(p, "#A", "reply") == "3"
    view(p, mode=3, pin=0, body=2, phase=1, left=(4753, 4517))
    assert value(p, '#gridA [data-cell="85"]', "possible") == "0,6"
    for phase in (7, 9, 10, 11):
        view(p, mode=3, pin=0, body=2, phase=phase, left=(4753, 4517))
        assert value(p, '#gridB [data-cell="170"]', "possible") == "0,2"
        before = fingerprint(p)
        p.select_option("#body", "6")
        assert fingerprint(p) == before
    p.click("#actual")
    actual = fingerprint(p)
    p.select_option("#body", "2")
    assert fingerprint(p) != actual
    p.click("#actual")
    assert fingerprint(p) == before
    view(p, mode=0, body=3, phase=9, left=(3921, 3921))
    assert value(p, "#B", "paid") == "2"
    p.select_option("#body", "1")
    assert value(p, "#B", "paid") == "1" and value(p, "#step", "step") == "10"
    assert value(p, "#B", "request") == "1861"
    view(p, mode=3, pin=0, body=4, phase=3, left=(4699, 6002))
    assert value(p, "#A", "request") == "1311" and value(p, "#A", "reply") == "0"
    assert value(p, "#A", "mask") == "8"
    view(p, mode=3, pin=0, body=2, phase=9, left=(4753, 3921))
    p.click("#back")
    assert value(p, "#B", "mask") == "34" and value(p, "#B", "reply") == ""
    assert value(p, "#B", "possible") == "0,3"
    view(p, mode=3, pin=1, body=3, phase=3)
    current = [value(p, "#A", k) for k in ("request", "reply", "mask")]
    assert "3230" not in p.locator("#tree").inner_text()
    p.select_option("#pin", "5")
    assert [value(p, "#A", k) for k in ("request", "reply", "mask")] == current
    assert "3230" in p.locator("#tree").inner_text()


def edits(p, touch=False):
    start(p)

    def cell(i):
        target = p.locator(f'#gridB [data-cell="{i}"]')
        if touch:
            target.tap()
        else:
            target.click()

    def change(n):
        p.fill("#limit", str(n))
        p.click("#set")
        ready(p)

    if not touch:
        cell(119)
        p.keyboard.press("ArrowRight")
        assert p.locator("#limit").input_value() == "2"
        assert p.evaluate("document.activeElement.closest('#gridB')!==null")
        change(3)
        cell(123)
        change(2)
        assert [value(p, b, "total") for b in ("#left", "#right")] == ["9", "9"]
        assert [value(p, b, "code") for b in ("#left", "#right")] == ["1", "1"]
        cell(70)
        assert p.is_disabled("#set")
        p.click("#clear")
        ready(p)
        cell(70)
        assert p.locator("#limit").get_attribute("min") == "2"
        p.fill("#limit", "1")
        p.click("#set")
        assert value(p, "#left", "total") == "8"
    cell(0)
    change(4)
    cell(200)
    change(1)
    assert value(p, "#left", "total") == "7"
    p.click("#right")
    cell(0)
    change(1)
    p.select_option("#pin", "0")
    p.select_option("#body", "7")
    p.click("#actual")
    p.click("#jumpB")
    old = p.url
    p.reload()
    ready(p)
    assert p.url == old and p.locator("#body").input_value() == "7"
    assert (
        p.locator("#pin").input_value() == "0"
        and p.locator("#actual").get_attribute("aria-pressed") == "true"
    )
    assert value(p, "#step", "step") == "6" and p.locator("#limit").input_value() == "1"
    p.click("#left")
    cell(200)
    assert p.locator("#limit").input_value() == "1"
    p.click("#undo")
    ready(p)
    assert p.locator("#limit").input_value() == "0"
    cell(0)
    change(0)
    p.click("#right")
    cell(0)
    assert p.locator("#limit").input_value() == "1"
    p.click("#clear")
    ready(p)
    p.click("#left")
    p.click('[data-mode="0"]')
    p.select_option("#pin", "0")
    p.go_back()
    ready(p)
    assert p.locator('[data-mode="0"]').get_attribute("aria-pressed") == "true"
    p.click("#right")
    assert value(p, "#right", "code") == "1"
    p.select_option("#pin", "0")
    assert value(p, "#right", "code") == "0"


def live_edits(p, check):
    start(p)
    if check == 0:
        p.select_option("#scene", "5")
        ready(p)
        assert p.locator('#gridB [aria-label*="Witness"]').count() == 13
        for site in [0, 200]:
            label = p.locator(f'#gridB [data-cell="{site}"]').get_attribute(
                "aria-label"
            )
            assert "Optional" in label, label
    if check == 1:
        p.select_option("#scene", "2")
        ready(p)
        p.click('[data-mode="2"]')
        assert value(p, "#left", "opening") != value(p, "#right", "opening")
        assert "message changes" not in p.locator("#prompt").inner_text().lower()
    if check == 2:
        p.click("#custom")
        p.select_option("#scene", "2")
        ready(p)
        assert p.locator("#aNum").input_value() == "4753"
        p.fill("#bNum", "4518")
        p.click("#load")
        ready(p)
        assert value(p, "#A", "goal") == "4753"
    if check == 3:
        p.fill("#limit", "7")
        p.select_option("#body", "6")
        assert p.locator("#limit").input_value() == "7"
        p.click('[data-mode="1"]')
        assert p.locator("#limit").input_value() == "7"
        p.click("#right")
        assert p.locator("#limit").input_value() == "3"
    if check == 4:
        p.select_option("#pin", "1")
        p.click("#jumpB")
        p.click("#next")
        assert "2 → 2" in p.locator("#explain").inner_text()
        assert "1860" in p.locator("#traceA").inner_text()
        p.click("#right")
        assert "2 → 1" in p.locator("#explain").inner_text()
        p.click("#rewind")
        assert "1860" not in p.locator("#traceA").inner_text()
        assert "2607" not in p.locator("#traceB").inner_text()

    if check == 5:
        p.locator("#gridB").focus()
        for key in ["ArrowRight", "Enter", "Control+a", "4", "Enter"]:
            p.keyboard.press(key)
        ready(p)
        assert p.evaluate("document.activeElement.id") in ("gridB", "limit")
    if check == 6:
        p.fill("#limit", "1e-500")
        p.click("#set")
        ready(p)
        assert p.locator("#editError").text_content()
        p.click("#custom")
        p.fill("#aNum", "3921.00000000000000000001")
        p.click("#load")
        assert p.locator("#jobError").text_content()

    if check == 7:
        view(p, left=(3921, 4517, 120, 3, 123, 2), right=(7001, 4518))
        assert "Only the current job" in p.locator("#prompt").inner_text()
        p.select_option("#scene", "4")
        ready(p)
        p.click('[data-mode="1"]')
        assert "fitted message" in p.locator("#geometry").inner_text()


def pieces(p):
    start(p)
    p.select_option("#scene", "7")
    ready(p)

    def rows():
        return p.locator("#pieces button").evaluate_all(
            "bs=>bs.map(b=>[Number(b.dataset.left),Number(b.dataset.right)])"
        )

    assert rows() == [[3, x] for x in [2, 2, 2, 3, 3, 2, 2, 3]]
    assert "1, 2, 3, 6, 7" in p.locator("#pieceDelta").inner_text()
    p.click("#right")
    p.click("#next")
    p.focus("#pieces [data-body='7']")
    p.keyboard.press("Enter")
    assert p.locator("#body").input_value() == "7"
    assert p.locator("#pieces [data-body='7']").get_attribute("aria-pressed") == "true"
    assert p.evaluate("document.activeElement.dataset.body") == "7"
    assert value(p, "#step", "step") == "1"
    p.click("#effective")
    assert rows() == [[3, 3]] * 8
    assert "same" in p.locator("#pieceDelta").inner_text().lower()
    view(p, left=(3929, 4517), right=(3929, 4517, 88, 6, 95, 5))
    assert rows() == [[1, x] for x in [2, 2, 0, 1, 3, 2, 0, 1]]
    assert "A lost" in p.locator("#pieceDelta").inner_text()
    assert "B gained" in p.locator("#pieceDelta").inner_text()
    assert not p.locator("#observer #pieces").count()
    p.select_option("#scene", "10")
    ready(p)
    assert rows() == [[2, x] for x in [2, 2, 0, 2, 3, 2, 0, 2]]
    delta = p.locator("#pieceDelta").inner_text()
    assert "A gained on 5" in delta and "B lost on 3, 7" in delta
    assert "on A?" not in p.locator("#prompt").inner_text()


def effective(p, touch=False):
    """The selector changes only what both forecasters see on B."""
    start(p)
    assert p.locator("#effective").count() == 1
    assert p.locator("#raw").get_attribute("aria-pressed") == "true"

    def scene(i):
        p.select_option("#scene", str(i))
        ready(p)
        assert p.locator("#raw").get_attribute("aria-pressed") == "true"

    def totals():
        return [int(value(p, s, "total")) for s in ("#left", "#right")]

    def messages():
        return [int(value(p, s, "code")) for s in ("#left", "#right")]

    def toggle():
        if touch:
            p.tap("#effective")
        else:
            p.focus("#effective")
            p.keyboard.press("Space")
        assert p.locator("#effective").get_attribute("aria-pressed") == "true"

    scene(7)
    assert totals() == [16, 11] and messages() == [0, 1]
    p.click("#right")
    assert value(p, "#A", "request") == "2010"
    assert value(p, "#relationship", "same") == "1"
    assert value(p, "#limitMap", "same") == "1"
    assert [
        value(p, "#cellLimits", k) for k in ("lower", "raw", "limit", "effective")
    ] == ["0", "16", "4", "4"]
    assert value(p, "#cB88", "reduced") == "1"
    assert p.locator("#limit").input_value() == "16"
    rows = p.locator("#matrix [data-total]").evaluate_all(
        "cells=>cells.map(c=>c.dataset.total)"
    )
    toggle()
    assert totals() == [16, 16] and messages() == [0, 0]
    assert (
        p.locator("#matrix [data-total]").evaluate_all(
            "cells=>cells.map(c=>c.dataset.total)"
        )
        == rows
    )
    assert value(p, "#A", "request") == "2004"
    assert p.locator("#limit").input_value() == "16" and not p.is_disabled("#undo")
    address = p.url
    assert address.split("#")[-1].startswith("2.7.") and address.endswith(".1")
    p.reload()
    ready(p)
    assert p.url == address and totals() == [16, 16]
    p.click("#raw")
    assert totals() == [16, 11]
    p.go_back()
    wait(p, "document.getElementById('right').dataset.total==='16'")
    assert p.url == address
    if touch:
        p.tap("#undo")
        ready(p)
        assert p.locator("#limit").input_value() == "4"
        return
    p.select_option("#pin", "1")
    p.click("#next")
    record = fingerprint(p)
    p.click("#raw")
    assert totals() == [11, 11] and fingerprint(p) == record
    assert "001" in p.locator("#joint").inner_text()
    toggle()
    assert "000" in p.locator("#joint").inner_text()
    assert totals() == [11, 11] and fingerprint(p) == record
    p.click('[data-mode="2"]')
    record = fingerprint(p)
    p.click("#raw")
    assert messages() == [8, 8] and fingerprint(p) == record
    p.click("#reset")
    ready(p)
    assert totals() == [16, 11]
    for i, initial, changed, same in [
        (5, [8, 7], [8, 8], 1),
        (6, [8, 7], [8, 8], 1),
        (8, [8, 7], [8, 8], 1),
        (9, [7, 9], [7, 9], 0),
        (10, [8, 7], [8, 7], 0),
    ]:
        scene(i)
        assert totals() == initial
        p.click("#right")
        toggle()
        assert totals() == changed
        assert value(p, "#relationship", "same") == str(same)
        assert value(p, "#limitMap", "same") == str(same)
        if i == 6:
            assert (
                messages() == [6, 6] and "exact" in p.locator("#geometry").inner_text()
            )
        if i == 9:
            p.click('[data-mode="1"]')
            assert totals() == [8, 9] and messages() == [6, 1]
    # The narrower center makes the tip demand impossible. Preserve both E and C.
    scene(0)
    p.fill("#limit", "0")
    p.click("#set")
    ready(p)
    assert value(p, "#limitMap", "impossible") == "1"
    assert value(p, "#cB170", "impossible") == "1"
    p.click("#cB170")
    assert [
        value(p, "#cellLimits", k) for k in ("lower", "raw", "limit", "effective")
    ] == ["2", "3", "0", "2"]
    assert "unreachable" in p.locator("#cellLimits").inner_text().lower()
    p.fill("#limit", "4")
    toggle()
    assert p.locator("#limit").input_value() == "4"
    assert value(p, "#cellLimits", "raw") == "3"
    p.click("#clear")
    ready(p)
    assert value(p, "#limitMap", "impossible") == "0"
    # Two harmless edits taken together release a bottleneck.
    for j in (116, 140):
        p.click(f"#cB{j}")
        p.fill("#limit", "1")
        p.click("#set")
        ready(p)
        assert value(p, "#limitMap", "same") == str(int(j == 116))
    assert value(p, "#cellLimits", "limit") == "1"
    p.click("#undo")
    ready(p)
    assert value(p, "#limitMap", "same") == "1"
    # Same contact limits on the two edited jobs. Both differ from the original.
    view(p, left=(3921, 4457, 110, 12, 111, 8), right=(3921, 4457, 111, 8))
    assert value(p, "#relationship", "same") == "1"
    assert value(p, "#limitMap", "same") == "0"
    assert "from original" in p.locator("#limitMap").inner_text()
    assert "future drawing" in p.locator("#prompt").inner_text()
    for side, flag in [("#left", "0"), ("#right", "1")]:
        p.click(side)
        p.click("#cB110")
        assert value(p, "#cB110", "reduced") == flag
        assert value(p, "#cB110", "impossible") == "1"
        assert value(p, "#cellLimits", "limit") == "8"
        assert value(p, "#cellLimits", "effective") == "12"
    # Same E but different lower requirements. V1 restores raw.
    view(p, left=(3921, 4113), right=(3921, 4137))
    assert value(p, "#relationship", "same") == "0"
    assert value(p, "#limitMap", "same") == "1"
    assert p.locator("#raw").get_attribute("aria-pressed") == "true"
    for h in (1, 5):
        view(p, mode=3, pin=0, body=h, phase=0, left=(3921, 4517, 116, 1))
        toggle()
        if h == 1:
            hidden = fingerprint(p)
        else:
            assert fingerprint(p) == hidden
    scene(10)
    toggle()
    widths(p)


def invalid_views(p):
    settings = "0.0.0.0.3.0.0.104.120.3921.4517.255.0.255.0.3921.4518.255.0.255.0"
    for suffix in (
        "1." + settings + ".0",
        "2." + settings,
        "2." + settings + ".2",
        "3." + settings + ".1",
        "2." + settings + ".-1",
        "1.7" + settings[1:],
        "2.11" + settings[1:] + ".0",
    ):
        p.goto(FILE.resolve().as_uri() + "#" + suffix)
        p.wait_for_selector("#warning", state="visible")
        assert not value(p, "#right", "total")
        p.click("#reset")
        ready(p)


def errors(p):
    for n, change in (
        (4, "3"),
        (11, "70053"),
        (12, "256"),
        (13, "257"),
        (11, "4517.5"),
        (10, "4517"),
    ):
        fields = [
            "1",
            "0",
            "0",
            "3",
            "0",
            "3",
            "0",
            "0",
            "104",
            "120",
            "3921",
            "4517",
            "0",
            "1",
            "255",
            "0",
            "3921",
            "4518",
            "255",
            "0",
            "255",
            "0",
        ]
        fields[n] = change
        p.goto(FILE.resolve().as_uri() + "#" + ".".join(fields))
        p.wait_for_selector("#warning", state="visible")
        assert value(p, "#left", "total") != "7"
        p.click("#reset")
        ready(p)
    for partial in ("0.1.0.2", "70.1.255.0", "0.1.255.1"):
        p.goto(
            FILE.resolve().as_uri()
            + "#1.0.0.0.0.3.0.0.104.120.3921.4517."
            + partial
            + ".3921.4518.255.0.255.0"
        )
        p.wait_for_selector("#warning", state="visible")
        p.click("#reset")
        ready(p)


def race(browser):
    context = browser.new_context(offline=True)
    p = context.new_page()
    # Ignore termination and deliver stale success and failure after the new solve.
    p.add_init_script("""{
      const Real=Worker; window.pending=[];window.solves=0;
      window.Worker=class {
        constructor(url){this.w=new Real(url)}
        postMessage(input){
          const n=++window.solves;
          const cb=this.onmessage;
          this.w.onmessage=e=>{
            this.w.terminate();
            if(n<=4)window.pending.push(()=>cb(n<=2?e:{data:[input[0],1,'stale error']}));
            else cb(e);
          };
          this.w.postMessage(input)
        }
        terminate(){}
      }
    }""")
    p.goto(FILE.resolve().as_uri())
    wait(p, "window.solves===2")
    p.select_option("#scene", "1")
    wait(p, "window.solves===4")
    p.select_option("#scene", "0")
    p.select_option("#pin", "1")
    p.select_option("#body", "6")
    ready(p)
    wait(p, "window.pending.length===4")
    p.click("#effective")
    p.click("#raw")
    assert p.evaluate("solves") == 6
    p.evaluate("pending.splice(0).reverse().forEach(fn=>fn())")
    assert value(p, "#left", "total") == "7" and not p.is_visible("#warning")
    assert p.locator("#body").input_value() == "6"
    assert p.locator("html").get_attribute("data-ready") == "yes"
    context.close()

    for change in (
        """window.Worker=undefined""",
        """window.Worker=class { postMessage([id]){ queueMicrotask(()=>this.onmessage({data:[id,0,new Uint8Array(9)]})) } terminate(){} }""",
        """window.Worker=class { postMessage([id]){ queueMicrotask(()=>this.onerror({message:'unexpected failure',preventDefault(){}})) } terminate(){} }""",
    ):
        p = browser.new_page(offline=True)
        p.add_init_script(change)
        p.goto(FILE.resolve().as_uri())
        p.wait_for_selector("#warning")
        assert p.locator("html").get_attribute("data-ready") == "error"
        assert not value(p, "#left", "total")
        p.close()


def contradictory(browser, fault):
    # Both replies are valid when parsed separately. Their numerical forecasts
    # cannot both come from the stated drawing, even when A is different.
    p = browser.new_page(offline=True)
    p.add_init_script(
        """{
      const Real=Worker;
      window.solves=0;
      window.Worker=class{
        constructor(url){this.w=new Real(url)}
        postMessage(input){
          const n=++window.solves, cb=this.onmessage;
          this.w.onmessage=e=>{
            const reply=e.data[2];
            if(n===2){
              if(DAMAGE===1)reply[67]=1;
              if(DAMAGE===2)reply[15]=1;
              if(DAMAGE===3)reply[74]=reply[74]?0:1;
            }
            cb(e);
          };
          this.w.postMessage(input)
        }
        terminate(){this.w.terminate()}
      }
    }""".replace("DAMAGE", str(fault))
    )
    if fault == 2:
        # B4517 has two tightened ceilings. Neither raw row matches its reduced input.
        fragment = (
            "#2.3.0.2.0.4.0.0.104.120.3921.4517.255.0.255.0.7001.4517.255.0.255.0.0"
        )
    else:
        fragment = (
            "#2.7.1.0.0.3.0.0.111.88.3929.4886.255.0.255.0.3929.4886.88.16.255.0.1"
        )
    p.goto(FILE.resolve().as_uri() + fragment)
    wait(p, "document.documentElement.dataset.ready!=='no'")
    assert p.locator("html").get_attribute("data-ready") == "error"
    assert not value(p, "#left", "total") and not value(p, "#right", "total")
    p.click("#reset")
    ready(p)
    assert p.evaluate("window.solves") == 4
    if fault != 2:
        p.click("#effective")
        assert value(p, "#right", "total") == value(p, "#left", "total") == "16"
    p.close()


def background(browser, corrupt):
    p = browser.new_page(offline=True)
    # Hold the second side while editing the first, or simulate a malformed
    # reply with a depth outside the permitted 0..16 range.
    p.add_init_script(
        """{
      const Real=Worker;
      let number=0;
      window.Worker=class {
        constructor(url){this.w=new Real(url)}
        postMessage(input){
          const n=++number, cb=this.onmessage;
          this.w.onmessage=e=>{
            this.w.terminate();
            if(CORRUPT){
              if(n===1){
                const reply=e.data[2];
                // Entry one of A3921's first tree. Invalid stock, inconsistent
                // support after the ring probe, or a false acceptance.
                const limits=15+2*52;
                const start=limits+450+1125;
                const trial=start+4+4*reply[start+3];
                const action=trial+10;
                const stock=action+8+reply[action+7];
                if(CORRUPT===1) reply[stock]=255;
                if(CORRUPT===2) reply[trial+2]=reply[stock+225+6]=17;
                if(CORRUPT===3){reply[trial+3]=1;reply[trial+4]=0}
                if(CORRUPT===4) reply[limits]=1;
                if(CORRUPT===5) reply[limits+225]=1;
                if(CORRUPT===6) reply[limits]=reply[limits+225]=1;
                if(CORRUPT===7) reply[15+52]=3;
                if(CORRUPT===8) reply[15+31]=0;
                if(CORRUPT===9) reply[15+52+31]=0;
              }
              cb(e);
            }else if(n===2) window.releaseRight=()=>cb(e);
            else cb(e);
          };
          this.w.postMessage(input)
        }
        terminate(){this.w.terminate()}
      }
    }""".replace("CORRUPT", str(int(corrupt)))
    )
    fragment = (
        "#1.0.0.0.0.3.0.0.104.116.3921.4517.116.1.255.0.3921.4518.255.0.255.0"
        if corrupt == 9
        else ""
    )
    p.goto(FILE.resolve().as_uri() + fragment)
    if corrupt:
        wait(p, "document.documentElement.dataset.ready!=='no'")
        assert p.locator("html").get_attribute("data-ready") == "error"
        assert not value(p, "#left", "total")
    else:
        wait(p, "!!window.releaseRight && !document.getElementById('live').hidden")
        p.fill("#limit", "3")
        p.evaluate("releaseRight()")
        ready(p)
        assert p.locator("#limit").input_value() == "3"
    p.close()


def widths(p):
    for width in [320, 360, 390, 540, 720, 768, 920, 1024, 1280, 1440, 1920]:
        p.set_viewport_size({"width": width, "height": 920})
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        for selector in (
            "#A",
            "#B",
            "#left",
            "#right",
            "#next",
            "#body",
            "#pin",
            "#set",
            "#effective",
            "#cellLimits",
            "#pieces [data-body='8']",
        ):
            box = p.locator(selector).bounding_box()
            assert box and box["x"] >= 0 and box["x"] + box["width"] <= width + 0.5, (
                width,
                selector,
                box,
            )


def main():
    if not FILE.is_file():
        raise FileNotFoundError(FILE)
    with sync_playwright() as driver:
        executable = os.environ.get("CHROMIUM") or shutil.which("chromium")
        browser = driver.chromium.launch(
            executable_path=executable,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        p = browser.new_page(viewport={"width": 1400, "height": 960}, offline=True)
        errors_seen = []
        urls = []
        p.on("pageerror", lambda e: errors_seen.append(str(e)))
        p.on("request", lambda r: urls.append(r.url))
        numerical(p)
        effective(p)
        invalid_views(p)
        pieces(p)
        observer(p)
        edits(p)
        widths(p)
        binary(p)
        errors(p)
        for check in range(8):
            live_edits(p, check)
        assert not errors_seen, errors_seen
        assert all(u.startswith(("file:", "blob:", "data:")) for u in urls), urls
        print(
            "Offline forecasts, trials, timing of disclosure, edits, widths and validation passed.",
            flush=True,
        )
        race(browser)
        for fault in range(1, 4):
            contradictory(browser, fault)
        for fault in range(10):
            background(browser, fault)
        q = browser.new_page(
            viewport={"width": 375, "height": 815},
            has_touch=True,
            is_mobile=True,
            offline=True,
        )
        edits(q, True)
        effective(q, True)
        browser.close()
        print(
            "Stale successes and failures, worker errors, branch changes and touch controls passed."
        )


if __name__ == "__main__":
    main()
