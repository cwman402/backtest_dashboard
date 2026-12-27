#!/usr/bin/env python3
"""Capture README screenshots of the Backtest Dashboard with Playwright.

Usage: python scripts/capture_screenshots.py
Requires: pip install playwright && playwright install chromium
"""
from glob import glob
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots"
INDEX = (ROOT / "index.html").as_uri()
VIEWPORT = {"width": 1440, "height": 1000}


def find_chromium():
    """Use Playwright's bundled browser, falling back to any cached build."""
    hits = sorted(glob(str(Path.home() / ".cache/ms-playwright/chromium_headless_shell-*"
                              "/chrome-headless-shell-linux64/chrome-headless-shell")))
    return hits[-1] if hits else None


def main():
    OUT.mkdir(exist_ok=True)
    exe = find_chromium()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page(viewport=VIEWPORT, device_scale_factor=1)
        page.goto(INDEX)
        page.wait_for_timeout(300)

        # 1. Empty state
        page.screenshot(path=str(OUT / "01-empty-state.png"))

        # 2. Demo loaded — controls, metrics and equity curve
        page.click("#demoBtn")
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "02-dashboard-overview.png"))

        # 3. Analysis panels — drawdown, monthly heatmap, distributions, rolling Sharpe
        box = page.evaluate("""() => {
            const r = el => el.getBoundingClientRect();
            const top = r(document.querySelector('#ddChart').closest('.card')).top + window.scrollY;
            const bottom = r(document.querySelector('#rollChart').closest('.card')).bottom + window.scrollY;
            return { top, bottom };
        }""")
        pad = 20
        page.screenshot(path=str(OUT / "03-analysis-panels.png"),
                        clip={"x": 0, "y": box["top"] - pad, "width": 1440,
                              "height": box["bottom"] - box["top"] + 2 * pad},
                        full_page=True)

        # 4. Blend on with risk-parity weighting, driven from the blended dataset
        page.click("#blendSeg button[data-on='1']")
        page.select_option("#weightModeSel", "riskparity")
        page.select_option("#dsSelect", "blend")
        page.wait_for_timeout(300)
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=str(OUT / "04-blend-weighting.png"),
                        clip={"x": 0, "y": 0, "width": 1440, "height": 1000},
                        full_page=True)

        browser.close()
    for f in sorted(OUT.glob("*.png")):
        print(f"{f.relative_to(ROOT)}  {f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
