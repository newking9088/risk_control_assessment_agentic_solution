# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.61.0"]
# ///
"""Open every page of the running demo in Chrome, and fail if one does not work.

    uv run demo/pages.py                     check the pages
    uv run demo/pages.py --new               also make a new assessment, from step 1 to step 7
    uv run demo/pages.py --save docs/images  also save the screenshots and the sample report

Start the demo first, with `uv run demo.py`. It needs Google Chrome.
"""

import argparse
import os
import sys
from pathlib import Path

from playwright.sync_api import Page, TimeoutError, sync_playwright

URL = f"http://localhost:{os.environ.get('RCA_PORT', '3000')}"
TITLE = "Online Checkout and Refunds"
DOCUMENT = Path(__file__).parent.parent / "docs/samples/ecommerce/business_process.docx"
# A text that each step shows only when its data has loaded.
STEPS = {
    1: "business_process.docx",
    2: "Account registration and login",
    3: "10 of 10 risks decided",
    4: "AI reasoning",
    5: "Login rate limiting",
    6: "Residual Risk Summary",
    7: "Visual Analytics",
}
OTHERS = {
    "taxonomy": "Fraud Risks (10)",
    "controls": "Login rate limiting",
    "methodology": "Very High",
}


# A screenshot grows to show the whole page, up to this height.
TALLEST = 2600
WIDTH, HEIGHT = 1280, 800
HIDDEN_IN_SCREENSHOTS = '[aria-label$="AI Assistant"] { visibility: hidden !important; }'


def screenshot(page: Page, path: Path) -> None:
    """Save the page with everything that it would otherwise make you scroll to."""
    hidden = page.evaluate(
        """() => Math.max(0, ...[...document.querySelectorAll("main, main *")]
            .filter((e) => /auto|scroll/.test(getComputedStyle(e).overflowY))
            .map((e) => e.scrollHeight - e.clientHeight),
            document.documentElement.scrollHeight - window.innerHeight)"""
    )
    page.set_viewport_size({"width": WIDTH, "height": min(HEIGHT + hidden, TALLEST)})
    page.wait_for_timeout(500)
    page.screenshot(path=path, style=HIDDEN_IN_SCREENSHOTS)
    page.set_viewport_size({"width": WIDTH, "height": HEIGHT})


def save_report(page: Page, folder: Path | None) -> None:
    with page.expect_download() as download:
        page.get_by_role("link", name="Download PDF report").click()
    content = Path(download.value.path()).read_bytes()
    if not content.startswith(b"%PDF"):
        raise ValueError("the report is not a PDF")
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "online-checkout-and-refunds.pdf").write_bytes(content)
    print("  the PDF report")


def sign_in(page: Page) -> None:
    page.goto(f"{URL}/login")
    page.get_by_label("Email address").fill("analyst@example.com")
    page.get_by_label("Password").fill("Analyst1234!")
    page.get_by_role("button", name="Sign in").click()
    page.get_by_text(TITLE).first.wait_for()


def make_new(page: Page) -> None:
    """Do what a person does in a live demo: one new assessment, by clicking only."""

    def click(name: str) -> None:
        page.get_by_role("button", name=name).first.click()

    page.goto(f"{URL}/assessments")
    click("Create New Assessment")
    page.get_by_placeholder("e.g. Contact Center").fill("Page check")
    click("Create Assessment")
    page.get_by_placeholder("e.g. UNIT-001").fill("UNIT-900")
    page.get_by_placeholder("e.g. Commerce", exact=True).fill("Commerce")
    page.locator("input[type=file]").first.set_input_files(DOCUMENT)
    page.get_by_text("Document analysis complete").wait_for()
    click("Continue")
    page.get_by_text(STEPS[2]).first.wait_for()
    click("Continue")
    page.get_by_text("0 of 10 risks decided").wait_for()
    click("Suggest applicable risks")
    page.get_by_text("10 of 10 risks decided").wait_for()
    click("Continue")
    click("Suggest ratings")
    page.get_by_text("10 / 10 rated").wait_for()
    click("Continue")
    click("Expand All")
    for number in range(10):
        page.get_by_role("button", name="Import from Catalog").nth(number).click()
        control = page.get_by_role("button", name="Login rate limiting")
        control.click()
        control.wait_for(state="detached")
    page.get_by_text("10 / 10 risks have controls").wait_for()
    click("Suggest control ratings")
    page.get_by_role("button", name="Working").wait_for(state="detached")
    click("Continue")
    page.get_by_text("Residual Risk Summary").wait_for()
    click("Continue")
    page.get_by_text("Visual Analytics").wait_for()
    with page.expect_download():
        click("Export CSV")
    save_report(page, None)
    print("  a new assessment, step 1 to step 7")


def main() -> None:
    sys.stdout.reconfigure(errors="replace")  # page texts can hold arrows
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", type=Path)
    parser.add_argument("--new", action="store_true")
    options = parser.parse_args()
    folder = options.save
    problems: list[str] = []
    requests: list[str] = []

    def show(name: str, text: str) -> None:
        try:
            page.get_by_text(text).first.wait_for()
        except TimeoutError:
            problems.append(f"{name} does not show {text!r}")
        page.wait_for_timeout(1000)  # let charts finish drawing
        if folder:
            folder.mkdir(parents=True, exist_ok=True)
            screenshot(page, folder / f"{name}.png")
        print(f"  {name}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(
            viewport={"width": WIDTH, "height": HEIGHT},
            device_scale_factor=1.5 if folder else 1,
        )
        page.set_default_timeout(15_000)
        page.on("pageerror", lambda error: problems.append(f"script error: {error}"))
        page.on(
            "response",
            lambda r: problems.append(f"{r.status} from {r.url}") if r.status >= 400 else None,
        )
        page.on("request", lambda r: requests.append(r.url))

        sign_in(page)
        show("assessments", TITLE)
        page.get_by_text(TITLE).first.click()
        page.wait_for_url("**/wizard")
        for number, text in STEPS.items():
            page.locator("aside").get_by_text(f"Step {number}", exact=True).click()
            show(f"step-{number}", text)
        save_report(page, folder.parent / "reports" if folder else None)
        for path, text in OTHERS.items():
            page.goto(f"{URL}/{path}")
            show(path, text)
        if options.new:
            try:
                make_new(page)
            except TimeoutError as error:
                waiting = " ".join(line.strip() for line in error.message.splitlines()[2:4])
                problems.append(f"a new assessment stopped: {waiting}")
        browser.close()

    if len(requests) > 600:
        problems.append(f"{len(requests)} requests: a page is asking in a loop")
    for problem in problems:
        print(f"FAIL  {problem}")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
