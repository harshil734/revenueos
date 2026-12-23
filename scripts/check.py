"""Check browser interactions and cross-check the workbook against the site."""

import math
import os
from pathlib import Path

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

docs = Path("docs").resolve()
book = load_workbook(docs / "RevenueOS.xlsx", data_only=True)
planner = book["Planner"]
assert book["History"]["B25"].value == planner["B11"].value
assert load_workbook(docs / "RevenueOS.xlsx")["Planner"]["C25"].data_type == "f"
url = os.environ.get("SITE_URL", (docs / "index.html").as_uri())

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
    page = browser.new_page(viewport={"width": 1440, "height": 970})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    page.wait_for_selector(".plot svg")
    assert "$1,039,285" in page.locator("#app").inner_text()
    page.get_by_text("24M", exact=True).click()
    assert page.locator("circle").count() == 24
    page.get_by_text("6M", exact=True).click()
    assert page.locator("circle").count() == 6
    page.get_by_text("12M", exact=True).click()
    if os.getenv("SCREENSHOTS"):
        page.screenshot(path=docs / "overview.png", full_page=True)
    page.get_by_text("Model a change").click()
    page.wait_for_selector("#schedule")
    assert math.isclose(page.evaluate("schedule[11][2]"), planner["C25"].value)
    assert math.isclose(
        page.evaluate("schedule.reduce((s,r)=>s+r[4],0)"), planner["B27"].value
    )
    if os.getenv("SCREENSHOTS"):
        page.screenshot(path=docs / "planner.png", full_page=True)
    page.get_by_text("Reset", exact=True).click()
    assert abs(page.evaluate("schedule[11][1]-schedule[11][2]")) < 1e-6
    for button in ["Cut churn 1 pp", "Spend 20% more"]:
        page.get_by_text(button).click()
        print(button, page.locator("#results .value").all_inner_texts())
        assert page.evaluate("schedule[11][2]>schedule[11][1]")
    with page.expect_download() as export:
        page.get_by_text("Download CSV").click()
    assert len(export.value.path().read_text().splitlines()) == 13
    for width in (1440, 1024, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 900})
        for section in ["overview", "acquisition", "retention", "planner"]:
            page.locator(f'nav a[href="#{section}"]').click()
            page.wait_for_selector(f'nav a[aria-current][href="#{section}"]')
            for month in range(2, 24) if width == 1440 else (2, 23):
                page.select_option("#period", str(month))
                body = page.locator("#app").inner_text()
                assert not any(s in body for s in ("NaN", "undefined", "Infinity")), (
                    month,
                    section,
                )
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), (width, section)
            if os.getenv("SCREENSHOTS") and width == 390:
                page.screenshot(path=f"raw/{section}.png", full_page=True)
    assert not errors, errors
    browser.close()
    print("Workbook and dashboard checks passed")
