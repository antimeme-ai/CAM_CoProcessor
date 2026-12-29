"""Run directly with Playwright, Chromium and the generated offline file."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def inspect(page, url):
    def goto(a=901, b=912, body=2, policy=8, phase=6, actual=0):
        page.goto(url + f"#{a}.{b}.{body}.{policy}.{phase}.{actual}")
        page.wait_for_selector('html[data-ready="yes"]', timeout=5000)
        page.wait_for_function(
            "k => document.getElementById('A').dataset.goal == k[0] && document.getElementById('B').dataset.goal == k[1] && document.getElementById('body').value == k[2] && document.querySelector('#methods [aria-pressed=true]').dataset.policy == k[3] && document.querySelector('#stages [aria-pressed=true]').dataset.phase == k[4]",
            arg=[a, b, body, policy, phase],
            timeout=3000,
        )

    def value(selector, key):
        return page.locator(selector).get_attribute("data-" + key)

    def codes():
        return [value(s, "codes") for s in ["#A", "#B"]]

    def selected(policy):
        return f'#methods [data-policy="{policy}"]'

    def grid(which):
        return page.locator("#grid" + which + " [data-cell]").evaluate_all(
            "cells => cells.map(c=>c.getAttribute('aria-label'))"
        )

    goto()
    assert codes() == ["2003,63", "3288,2683"]
    assert value("#A", "mask") == "6" and value("#B", "prior") == "6"
    assert value(selected(8), "total") == "9"
    assert value("#trial", "total") == "1"
    assert "4" in page.locator("#split").inner_text()
    page.click("#tight")
    assert page.locator("#bNum").input_value() == "902"
    assert codes()[0] == "3317,55" and value(selected(8), "total") == "8"
    assert value("#trial", "total") == "1"
    page.click("#loose")
    assert codes()[0] == "2003,63"
    goto(901, 1102)
    assert value("#B", "prior") == "34"
    assert value("#A", "mask") == "34"
    assert "4" in page.locator("#split").inner_text()
    assert codes()[0] == "2003,2632"
    for b, p, totals in [
        (912, 1, [0, 0]),
        (912, 2, [2, 0]),
        (912, 8, [4, 0]),
        (1102, 1, [0, 0]),
        (1102, 2, [0, 0]),
        (1102, 8, [2, 4]),
    ]:
        goto(901, b, 2, p)
        counts = page.locator("#split p b").all_text_contents()
        assert [x for x in counts if x.endswith("of 4")] == [
            f"{n} of 4" for n in totals
        ], (b, p, counts)
    goto(901, 912, 1, 8)
    assert not page.locator("#split").is_visible()
    goto(phase=1)
    page.locator('#gridA [data-cell="62"]').click()
    label = page.locator("#siteA").inner_text()
    assert "0 or 2" in label, label
    page.click("#next")
    assert value("#A", "mask") == "6"
    page.click("#next")
    assert value("#B", "mask") == "6" and value("#B", "visible") == "0"
    page.click("#prev")
    assert value("#A", "visible") == "2"
    goto(1221, 901, 1, 8, 1)
    page.keyboard.press("ArrowRight")
    assert value("#B", "prior") == "17" and value("#B", "visible") == "0"
    assert (
        page.locator("#stages [aria-pressed=true]").get_attribute("data-phase") == "3"
    )
    goto(1221, 901, 3, 8, 2)
    assert value("#A", "mask") == "4"
    assert "0" in page.locator("#logA").inner_text()
    goto(905, 912, 1, 3)
    assert value("#A", "codes") == "2003" and value("#A", "work") == "15–21"
    assert value("#A", "optional") == "14–32"
    page.click("#actual")
    assert value("#A", "work") == "21" and value("#A", "optional") == "14"
    assert value("#A", "declared") == "0"
    for a, body, policy, cell, d in [
        (1086, 4, 8, 113, 3),
        (970, 1, 1, 112, 7),
        (1001, 2, 1, 112, 10),
    ]:
        goto(a, 912, body, policy, 6, 1)
        page.locator(f'#gridA [data-cell="{cell}"]').click()
        assert f"Actual {d}" in page.locator("#siteA").inner_text()
        assert page.locator(
            f"#gridA [data-depth-site='{cell}']"
        ).all_text_contents() == [str(d)]
    goto(917, 905, 5)
    assert value("#A", "readings") == "4,4" and value("#A", "work") == "3"
    goto(1077, 1465, 5)
    assert value("#A", "optional") == "235–517" and value("#A", "work") == "0–30"
    page.click("#actual")
    assert value("#A", "optional") == "517" and value("#A", "survey") == "1"
    assert value("#A", "declared") == "0"
    goto(901, 912, 1, 3)
    for k, m, code in [(3, 1, 1918), (2, 15, 2603), (1, 255, 2688)]:
        page.click(selected(k))
        assert value("#A", "mask") == "1"
        assert value("#B", "prior") == str(m)
        assert codes()[1].split(",")[0] == str(code)
    goto(901, 912, 2, 3)
    views = [grid("A"), grid("B")]
    assert len(views[0]) == 225 and len(views[1]) == 225
    assert value("#A", "survey") == "0" and value("#B", "survey") == "0"
    page.select_option("#body", "6")
    assert [grid("A"), grid("B")] == views
    assert value("#A", "survey") == "1" and value("#B", "survey") == "1"
    assert value("#trial", "total") == "0"
    page.click("#actual")
    assert [grid("A"), grid("B")] != views
    goto(901, 912, 5, 7)
    assert codes()[0] == "3317,55" and value("#trial", "total") == "1"
    assert "Witness" in page.locator("#reason").inner_text()
    page.click(selected(3))
    assert value("#trial", "total") == "2"
    goto(1221, 1130, 7, 7)
    assert "Witness" in page.locator("#reason").inner_text()
    goto(951, 1081, 2, 8, 0)
    effect = page.locator("#effect").inner_text()
    goto(951, 1081, 3, 8, 0)
    assert page.locator("#effect").inner_text() == effect
    assert value("#A", "survey") == "" and value("#B", "prior") == ""
    assert value("#A", "visible") == "0" and value("#B", "visible") == "0"
    assert not page.locator("#split").is_visible()
    goto(951, 1081)
    assert "other" in page.locator("#effect").inner_text().lower()
    goto(1007, 1465, 2)
    assert codes()[0] == "6800,63"
    page.click(selected(3))
    assert codes()[0] == "6800,7538"
    goto(1610, 1610, 8, 9)
    page.click("#loose")
    assert page.locator("#bNum").input_value() == "1620"
    page.click("#tight")
    assert page.locator("#bNum").input_value() == "1610"
    page.fill("#aNum", "0")
    page.locator("#aNum").press("Enter")
    assert 901 <= int(page.locator("#aNum").input_value()) <= 1620
    page.goto(url + "#-1.999999.1.1.1.1")
    page.wait_for_function("document.getElementById('aNum').value == '901'")
    assert value("#A", "goal") == "901"
    for width in [320, 375, 430, 700, 780, 930, 1024, 1280, 1540]:
        page.set_viewport_size({"width": width, "height": 920})
        for row in [(901, 912, 2, 8), (1077, 1465, 5, 8), (1610, 1620, 8, 9)]:
            goto(*row)
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), (width, row)
            assert (
                not page.evaluate("""() => [...document.querySelectorAll('button,.panel,.controls,.meter')]
                .some(c => c.scrollWidth > c.clientWidth + 2 && c.clientWidth > 0)""")
            ), (width, row)
    page.set_viewport_size({"width": 375, "height": 790})
    goto()
    assert page.locator('#examples option[value="-1"]').is_disabled()
    page.locator('#gridA [data-cell="62"]').click()
    before = page.locator("#siteA").inner_text()
    unhandled = page.locator("#gridA").evaluate(
        """g=>g.dispatchEvent(new KeyboardEvent('keydown', {key:"ArrowLeft", altKey:true,bubbles:true,cancelable:true}))"""
    )
    assert unhandled and page.locator("#siteA").inner_text() == before
    grid_width = page.locator("#gridA").bounding_box()["width"]
    page.click("#zoomA", timeout=1200)
    assert page.locator("#gridA").bounding_box()["width"] > 2 * grid_width
    page.focus("#gridA")
    page.keyboard.press("Home")
    assert "(0,2)" in page.locator("#siteA").inner_text()
    page.keyboard.press("End")
    assert "(24,2)" in page.locator("#siteA").inner_text()
    assert page.locator("#gridA").evaluate("g=>g.parentNode.scrollLeft>0")
    page.click("#zoomA")
    assert page.locator("#gridA").bounding_box()["width"] == grid_width
    page.click("#tight")
    assert value("#B", "goal") == "902"


def main(file):
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(
            executable_path="/usr/bin/chromium",
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(
            offline=True, viewport={"width": 1360, "height": 990}
        )
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request",
            lambda r: None if r.url.startswith("file:") else errors.append(r.url),
        )
        inspect(page, Path(file).resolve().as_uri())
        assert not errors, errors
        print(
            "Offline pair examples, controls, masks, surveys and nine viewport widths passed"
        )
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/results/experience/pairs.html")
