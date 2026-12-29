"""Exercise the published decision file with a real, offline Chromium browser."""

from argparse import ArgumentParser
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright


def verify(page):
    pick = page.select_option
    click = page.click
    element = page.locator

    def goal(number):
        for i, label in enumerate(element("#goal option").all_text_contents()):
            if str(number) in label:
                pick("#goal", index=i)
                return
        raise AssertionError(f"Goal {number} is missing")

    def rank(code, cost):
        assert element("#chosen").get_attribute("data-code") == str(code)
        assert element("#bill").get_attribute("data-cost") == cost

    def history(first, second, mask):
        assert element("#branch").get_attribute("data-first") == str(first)
        assert element("#branch").get_attribute("data-last") == str(second)
        assert element("#mask").get_attribute("data-value") == str(mask)

    def survey(passed, declared):
        assert not element("#verdict").is_visible()
        click("#stage3")
        assert element("#verdict").is_visible()
        actual = element("#verdict").inner_text().lower()
        assert ("passes" if passed else "fails") in actual, actual
        assert ("declared" if declared else "unconfirmed") in actual, actual

    assert element("#goal option").count() == 8
    assert element("#model option").count() == 7
    assert element("#map [role=gridcell]").count() == 225
    rank(4744, "2 6 3860")
    history(4, -1, 204)
    order = element("#offers").inner_text()
    click("#stage2")
    history(4, 6, 136)
    survey(False, False)
    click("#k4")
    rank(4060, "4 13 9657")
    assert not element("#verdict").is_visible()
    assert "declar" in element("#gap").inner_text().lower()
    assert "728" in element("#compare").inner_text() and "440" in element("#compare").inner_text()
    pick("#alternative", "4743")
    pick("#body", "1")
    history(7, -1, 17)
    assert element("#stage2").is_disabled()
    rank(4060, "4 13 9657")
    survey(True, True)
    click("#k2")
    assert element("#offers").inner_text() == order
    assert element("#alternative").input_value() == "4744"
    rank(4744, "2 6 3860")
    pick("#model", "2")
    rank_code = element("#chosen").get_attribute("data-code")
    assert rank_code == "4058"
    pick("#model", "5")

    goal(1164)
    for body in ("1", "2"):
        pick("#body", body)
        click("#stage0")
        assert element("#stage2").is_disabled()
    pick("#model", "2")
    assert element("#chosen").get_attribute("data-code") == "3428"
    message = element("#explain").inner_text()
    assert "8 of 8" in message and "24 pairs" in message
    pick("#model", "5")

    goal(941)
    pick("#body", "1")
    rank(55, "2 3 844")
    history(0, -1, 1)
    assert "sweep" in element("#branch").inner_text().lower()
    click("#map")
    page.keyboard.press("Home")
    page.keyboard.press("ArrowRight")
    assert "(1," in element("#cell").inner_text()
    click("#real")
    click("#estimate")
    survey(True, True)
    assert "78" in element("#verdict").inner_text()
    pick("#body", "5")
    history(5, -1, 16)
    assert "dwell" in element("#branch").inner_text().lower()
    survey(True, True)
    assert "130" in element("#verdict").inner_text()
    pick("#alternative", "0")
    assert element("#stage1").is_disabled()
    assert "free stop" in element("#flag").inner_text().lower()
    history(-1, -1, 17)
    survey(False, False)
    rank(55, "2 3 844")

    goal(942)
    for body, passes, residual in (("5", True, 0), ("1", False, 12)):
        pick("#body", body)
        click("#stage2")
        history(6, 6, 17)
        survey(passes, False)
        assert f"{residual} left" in element("#verdict").inner_text()

    goal(1461)
    rank(3231, "2 2 714")
    assert "Full" in element("#subtitle").inner_text()
    survey(True, True)
    assert "70 optional" in element("#verdict").inner_text()
    pick("#model", "6")
    rank(3225, "107 107 38199")
    survey(True, True)
    assert "50 optional" in element("#verdict").inner_text()
    goal(901)
    for body, read, declared in (("5", 3, True), ("2", 2, False)):
        pick("#body", body)
        click("#stage2")
        assert element("#branch").get_attribute("data-first") == str(read)
        assert element("#branch").get_attribute("data-last") == "3"
        click("#stage3")
        assert ("declared" if declared else "unconfirmed") in element("#verdict").inner_text().lower()
    goal(916)
    pick("#body", "5")
    assert "width 2" in element("#why").inner_text() and "seed 11" in element("#why").inner_text()
    pick("#alternative", "2695")
    click("#stage2")
    history(4, 4, 17)
    survey(True, False)
    pick("#alternative", "2690")
    click("#stage2")
    history(4, 4, 16)
    survey(True, True)

    # Check every selector combination for stale selections, overflow, unnamed
    # controls and missed reset after inspecting a stop on the previous tree.
    page.set_viewport_size({"width": 320, "height": 900})
    click("#zoom")
    assert element("#map").bounding_box()["width"] >= 750
    page.focus("#map")
    page.keyboard.press("End")
    assert element(".mapframe").evaluate("e => e.scrollLeft > 0")
    click("#zoom")
    assert element("#map").bounding_box()["width"] <= 320
    checked = page.evaluate("""() => {
        let n=0;
        function select(id,i){
            const e=document.getElementById(id);
            e.selectedIndex=i;
            e.dispatchEvent(new Event('change'));
        }
        for(let g=0;g<8;g++){
            select("goal",g);
            for(let m=0;m<7;m++){
                select("model",m);
                for(const k of (m===6?[0]:[1,2,4])){
                    if(k)document.getElementById('k'+k).click();
                    const winner=document.getElementById("chosen").dataset.code;
                    const order=document.getElementById("offers").textContent;
                    if(document.getElementById("alternative").value!==winner)throw Error('wrong winner');
                    select("alternative",0);
                    select("body",document.getElementById("body").length-1);
                    document.getElementById("stage3").click();
                    if(document.getElementById("offers").textContent!==order)throw Error('leaked body or alternative');
                    if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow '+[g,m,k]);
                    n++;
                }
            }
        }
        for(const e of document.querySelectorAll('button,select,[role=gridcell]')){
            if(!e.textContent.trim() && !e.labels?.length && !e.getAttribute("aria-label"))throw Error('no label');
        }
        return n;
    }""")
    assert checked == 152
    page.reload()
    for width in (320, 360, 390, 600, 768, 900, 992, 1050, 1200, 1440):
        page.set_viewport_size({"width": width, "height": 980})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, nargs="?", default=Path("docs/results/interventions/decisions.html"))
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(offline=True, viewport={"width": 1344, "height": 976})
        errors = []
        path = args.html.resolve().as_uri()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: errors.append(r.url) if r.url != path else None)
        page.goto(path)
        verify(page)
        assert not errors, errors
        if args.capture:
            page.set_viewport_size({"width": 1344, "height": 976})
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=args.capture, full_page=True)
        browser.close()
        print("Checked 8 states, 152 rule and width combinations and 10 viewport sizes offline.")


if __name__ == "__main__":
    main()
