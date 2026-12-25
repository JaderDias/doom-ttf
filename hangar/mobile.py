"""Exercise both input paths in mobile Chrome while page scripts are disabled."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

html = Path(sys.argv[1])/'Hangar.html'
assert '<script' not in html.read_text().lower()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    page = browser.new_page(viewport={'width': 375, 'height': 667}, is_mobile=True,
                            has_touch=True, java_script_enabled=False)
    page.set_default_timeout(12000)
    page.goto(html.resolve().as_uri())
    page.evaluate('document.fonts.ready')
    assert page.evaluate("document.fonts.check('200px Hangar', 'x')")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    frame = page.locator('.frame:visible')
    assert frame.count() == 1
    first = frame.screenshot()
    frame.tap(force=True)
    assert page.url.endswith('#g1')
    forward = frame.screenshot()
    assert first != forward
    page.locator('a.f:visible').tap()
    assert frame.screenshot() != forward
    page.locator('a.f:visible').tap()
    assert frame.screenshot() == forward
    page.get_by_text('Reset', exact=True).tap()
    assert frame.screenshot() == first
    page.locator('label[for=type]').tap()
    entry = page.locator('#entry')
    entry.tap()
    page.keyboard.type('w')
    typed = entry.screenshot()
    page.keyboard.type('w')
    assert typed != entry.screenshot()
    page.keyboard.press('Backspace')
    assert typed == entry.screenshot()
    entry.fill('x'+'ad'*160+'w')
    assert typed == entry.screenshot()
    browser.close()
    print('Mobile Chrome passed with page scripts disabled.')
