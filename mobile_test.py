"""Check the offline game with touch input on a phone-sized Chrome viewport."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 375, "height": 667},
                            is_mobile=True, has_touch=True)
    page.goto(Path("ForgeAtlas.html").resolve().as_uri())
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.fonts.check('100px Vault', 'x')")
    screen = page.locator('#screen')
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for button in page.locator('nav button, #play').all():
        bounds = button.bounding_box()
        assert bounds['y'] + bounds['height'] <= 667
    before = screen.screenshot()
    page.locator('#play').tap()
    assert screen.inner_text() == 'xw'
    assert page.locator('#play').is_hidden()
    after = screen.screenshot()
    screen.tap()
    assert screen.inner_text() == 'xww'
    assert after != screen.screenshot()
    page.locator('#mode').tap()
    assert screen.inner_text() == 'xwwm'
    page.locator('[data-k=r]').tap()
    assert screen.inner_text() == 'x'
    assert before == screen.screenshot()
    browser.close()
