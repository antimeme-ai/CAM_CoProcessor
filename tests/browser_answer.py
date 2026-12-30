"""Operate the shipped experiment, with the browser offline and no local server."""

import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.marks.forecast import comparison
from scripts.workbench.protocol import drawn, run

FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs/results/answer/lab.html")
WATCH = r"""
const RealWorker=Worker;
window.track=[];window.hold=[];window.delay=false;window.inject=0;
window.Worker=class {
  constructor(url) {
    this.w=new RealWorker(url);
    this.w.onmessage=(e)=>{
      if(this.fault===6) {this.onmessageerror?.(e);return;}
      if(this.fault===7) {this.onerror?.(new ErrorEvent("error"));return;}
      const x=e.data, result=x[2];
      if(this.fault===1)x[1]=1;
      if(this.fault===2)x[0]++;
      if(this.fault===3)result.fill(0,280,290);
      if(this.fault===4)result[0]^=1;
      if(this.fault===5)x[2]=result.slice(0,-1);
      const send=()=>this.onmessage?.({data:x});
      if(this.slow)hold.push(send);
      else send();
    };
    this.w.onerror=(e)=>this.onerror?.(e);
  }
  postMessage(args,transfer){
    this.slow=delay;
    this.fault=inject;
    inject=0;
    const record={n:args[1].length,ticket:args[0],input:args[1].slice()};
    track.push(record);
    this.w.addEventListener("message",ev=>{record.result=ev.data[2];});
    this.w.postMessage(args,transfer);
  }
  terminate(){if(!this.slow)this.w.terminate();}
};
"""


def ready(p):
    p.wait_for_selector("html[data-ready='yes']", timeout=40000)
    assert p.locator("#results").is_visible()
    assert not p.locator("#warning").is_visible()


def select(p, name, n):
    p.select_option("#" + name, str(n))
    ready(p)


def state(p):
    return p.locator("#results").evaluate(
        """e=>['issued','edited','piece','pair','population','survey'].map(i=>e.dataset[i])"""
    )


def value(p, name):
    return p.locator("#" + name).input_value()


def snapshot(p):
    return p.locator("#paid0").inner_html()


def lengths(p):
    return p.evaluate("track.map(t=>t.n)")


def setdepth(p, n, wait=True):
    p.locator("#depth").evaluate(
        """(e,n)=>{e.value=n;e.dispatchEvent(new Event('input',{bubbles:true}))}""", n
    )
    if wait:
        ready(p)


def span(p):
    outside = p.evaluate("""()=>[...document.querySelectorAll('body *')].filter(e=>{
       const a=e.getBoundingClientRect();return a.width>0 && a.right>innerWidth+2 && !e.closest('.scroll')
    }).map(e=>[e.id,e.tagName,e.className?.baseVal??e.className]).slice(0,8)""")
    assert not outside, outside
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth+1")


def launch(b, width=1440, touch=False):
    p = b.new_page(
        viewport={"width": width, "height": 1000},
        offline=True,
        is_mobile=touch,
        has_touch=touch,
    )
    logs = []
    p.on("pageerror", lambda e: logs.append(str(e)))
    p.on(
        "request",
        lambda r: (
            logs.append(r.url)
            if not r.url.startswith(("file:", "blob:", "data:"))
            else None
        ),
    )
    p.add_init_script(WATCH)
    p.goto(FILE.resolve().as_uri())
    ready(p)
    return p, logs


def native(p):
    batch = comparison()
    original = p.evaluate(
        """async()=>{const calc=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join(''); const s=track.find(t=>t.n===463);return [await calc(s.input),await calc(s.result)]}"""
    )
    q = drawn(3929, 12052, batch.grid[batch.ids == 12052].tobytes())
    assert original == [hashlib.sha256(a).hexdigest() for a in (q, run(q))]
    assert sorted(lengths(p)) == [463, 833332]


def experiments(p):
    assert state(p)[:5] == ["1", "2", "0 2", "9 12", "5276 5450"], state(p)
    assert value(p, "depth") == "3"
    assert p.locator("#support17").get_attribute("data-counts") == "0 1"
    assert p.locator("#support255").get_attribute("data-counts") == "0 1"
    assert p.locator("#price2").get_attribute("data-earned") == "5450"
    assert p.locator("#marker").get_attribute("data-site") == "111"
    assert "bodies 1 and 5" in p.inner_text("#summary").lower()
    assert "stop" in p.locator("#support17").text_content().lower()
    assert "Both cuts" in p.inner_text("#marker")
    assert "(11, 4)" in p.locator("#stock0a details").text_content()
    record = p.locator("#observer").inner_html()
    for depth in range(17):
        setdepth(p, depth)
        if depth == 2:
            assert state(p)[:3] == ["1", "1", "0 0"]
        else:
            assert state(p)[:3] == ["1", "2", "0 2"]
            assert p.locator("#observer").inner_html() == record
    assert lengths(p).count(463) == 1
    p.click("#restore")
    ready(p)
    assert value(p, "depth") == "2" and state(p)[1] == "1"
    p.click("#zero")
    ready(p)
    assert (
        value(p, "depth") == "0"
        and "inconsistent" in p.locator("#consistency").inner_text().lower()
    )
    p.click("#reference")
    ready(p)
    assert value(p, "depth") == "3"
    before = lengths(p)
    select(p, "body", 1)
    select(p, "prior", 6)
    assert (
        lengths(p) == before and p.locator("#path1").get_attribute("data-status") == "0"
    )
    select(p, "a", 3932)
    assert state(p)[2].split()[0] > state(p)[2].split()[1] and lengths(p) == before + [
        463
    ]
    assert value(p, "depth") == "3"
    for b, code in [(12051, 2), (12052, 1), (12053, 6), (12054, 2), (12052, 1)]:
        select(p, "b", b)
        assert state(p)[:2] == [str(code)] * 2
        assert p.locator("#change").get_attribute("data-edited") == "0"
    p.click("#field0")
    ready(p)
    assert value(p, "depth") == "3"
    setdepth(p, 13)
    for name, n in [("hypothesis", 6), ("first", 112), ("last", 112), ("model", 111)]:
        select(p, name, n)
        assert p.locator("#change").get_attribute("data-edited") == "0"
        setdepth(p, 14)
    select(p, "example", 1)
    assert state(p)[:2] == ["1", "2"]
    assert state(p)[2].split()[0] > state(p)[2].split()[1]
    select(p, "example", 2)
    assert state(p)[:3] == ["4", "2", "0 1"]
    assert state(p)[4] == "3864 4631"
    old, new = map(int, state(p)[5].split())
    assert new - old == -760
    same = snapshot(p)
    assert p.locator("#stock0b").get_attribute("data-left") == "0"
    p.click("[data-member='3']")
    ready(p)
    assert value(p, "body") == "3"
    assert p.evaluate("document.activeElement.dataset.member") == "3"
    assert same == snapshot(p)
    assert p.locator("#stock0b").get_attribute("data-left") == "13"
    select(p, "example", 3)
    assert state(p)[:3] == ["0", "2", "0 1"] and state(p)[4] == "1227 1560"
    assert p.locator("#category").get_attribute("data-stratum") == "2"
    select(p, "example", 4)
    assert p.locator("#path0").get_attribute("data-status") == "4"
    assert p.locator("#path2").get_attribute("data-status") == "1"
    assert "refused" in p.inner_text("#permission").lower()
    assert "inconsistent" in p.inner_text("#consistency").lower()
    assert "37" in p.locator("#support68").text_content()
    select(p, "example", 0)
    select(p, "b", 10480)
    assert "Probe 113" in p.locator("#support17").text_content()
    winner = p.locator("#winners table").first
    rows = winner.locator("tbody tr").evaluate_all(
        "rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent))"
    )
    assert [r[4:] for r in rows] == [["0", "1", "No"], ["3", "5", "Yes"]], rows
    select(p, "example", 0)
    assert state(p)[:3] == ["1", "2", "0 2"]
    select(p, "model", 11)
    select(p, "last", 83)
    assert p.locator("#path0").get_attribute("data-status") == "3"
    p.click("#field2")
    ready(p)
    setdepth(p, 2)
    assert p.locator("#path1").get_attribute("data-status") == "4"
    assert p.locator("#path2").get_attribute("data-status") == "3"
    select(p, "b", 10064)
    select(p, "prior", 16)
    assert p.locator("#path1").get_attribute("data-status") == "2"
    select(p, "example", 0)
    select(p, "a", 4880)
    select(p, "b", 20428)
    print(
        "All 17 replies, physical history, member isolation, ties and control changes passed.",
        flush=True,
    )


def wait_hold(p):
    for _ in range(300):
        if p.evaluate("hold.length>0"):
            return
        p.wait_for_timeout(40)
    raise AssertionError("no held reply")


def faults(b):
    p, events = launch(b)
    for fault in [1, 2, 3, 4, 5, 6, 7]:
        p.evaluate("n=>window.inject=n", fault)
        if fault in (4, 5):
            p.select_option("#a", "3932" if fault == 4 else "3929")
        else:
            setdepth(p, 4 + fault, False)
        p.wait_for_selector("html[data-ready='error']")
        assert not p.locator("#results").is_visible()
        assert p.locator("#warning").is_visible()
        p.click("#retry")
        ready(p)
    for error in (0, 1):
        p.evaluate("k=>{delay=true;inject=k}", error)
        setdepth(p, error, False)
        wait_hold(p)
        assert (
            not p.locator("#results").is_visible()
            and p.locator("#pending").is_visible()
        )
        p.evaluate("delay=false")
        setdepth(p, 3)
        setdepth(p, error)
        before = p.locator("#results").inner_html()
        p.evaluate("hold.shift()()")
        p.wait_for_timeout(60)
        ready(p)
        assert p.locator("#results").inner_html() == before
    p.evaluate("delay=true")
    p.select_option("#a", "3932")
    wait_hold(p)
    p.evaluate("delay=false")
    select(p, "a", 3929)
    p.evaluate("hold.shift()()")
    ready(p)
    assert state(p)[2] == "0 2"
    p.evaluate("delay=true")
    setdepth(p, 11, False)
    wait_hold(p)
    p.evaluate("delay=false")
    assert p.locator("#restart").is_visible()
    p.click("#restart")
    ready(p)
    assert value(p, "depth") == "11"
    p.evaluate("hold.shift()()")
    ready(p)
    assert value(p, "depth") == "11"
    assert not events, events
    p.close()
    print(
        "Bad replies, corrupt plans, late results, stale errors and retry passed.",
        flush=True,
    )


def broken_file(b):
    with tempfile.TemporaryDirectory() as folder:
        destination = Path(folder) / "incomplete.html"
        one = FILE.read_bytes().replace(
            b'id="forecastData" data-sha="', b'id="forecastData" data-sha="0', 1
        )
        assert one != FILE.read_bytes()
        destination.write_bytes(one)
        p = b.new_page(offline=True)
        p.goto(destination.as_uri())
        p.wait_for_selector("html[data-ready='error']")
        assert p.locator("#warning").is_visible()
        assert p.locator("#example").is_disabled()
        assert not p.locator("#editor").is_visible()
        p.evaluate(
            "()=>{const el=document.querySelector('#forecastData');el.dataset.sha=el.dataset.sha.slice(1)}"
        )
        p.click("#retry")
        ready(p)
        assert state(p)[:3] == ["1", "2", "0 2"]
        p.evaluate(
            "()=>{const el=document.querySelector('#body');el.selectedIndex=-1;el.dispatchEvent(new Event('change'))}"
        )
        p.wait_for_selector("html[data-ready='error']")
        assert not p.locator("#results").is_visible()
        p.click("#retry")
        ready(p)
        assert value(p, "body") == "7"
        p.evaluate(
            "()=>{const el=document.querySelector('#b');el.selectedIndex=-1;el.dispatchEvent(new Event('change'))}"
        )
        p.wait_for_selector("html[data-ready='error']")
        assert not p.inner_text("#category") and not p.inner_text("#change")
        p.click("#retry")
        ready(p)
        assert value(p, "b") == "12052"
        p.close()
    print("Damaged input file and invalid selection recovery passed.", flush=True)


def layouts(b):
    p, events = launch(b, 375, True)
    p.locator("#zero").tap()
    ready(p)
    p.locator("#reference").tap()
    ready(p)
    assert state(p)[2] == "0 2"
    p.locator("#depth").press("ArrowLeft")
    ready(p)
    assert state(p)[2] == "0 0"
    p.locator("#drawing").focus()
    p.keyboard.press("ArrowRight")
    assert p.locator("#marker").get_attribute("data-site") == "112"
    p.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
    for width in [320, 375, 410, 660, 760, 960, 1024, 1366]:
        p.set_viewport_size({"width": width, "height": 955})
        span(p)
    assert not events, events
    p.close()
    print("Narrow views, touch controls and keyboard inspection passed.", flush=True)


def main():
    if not FILE.is_file():
        raise FileNotFoundError(FILE)
    with sync_playwright() as driver:
        executable = os.environ.get("CHROMIUM") or shutil.which("chromium")
        b = driver.chromium.launch(
            executable_path=executable,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        p, events = launch(b)
        native(p)
        span(p)
        experiments(p)
        assert not events, events
        p.close()
        faults(b)
        broken_file(b)
        layouts(b)
        b.close()


if __name__ == "__main__":
    main()
