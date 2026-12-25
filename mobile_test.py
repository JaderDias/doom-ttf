"""Use native links and a real editable text field, with scripting disabled."""
from pathlib import Path
from playwright.sync_api import sync_playwright

html = Path('ForgeAtlas.html')
assert '<script' not in html.read_text().lower()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    page = browser.new_page(viewport={'width': 375, 'height': 667},
                            is_mobile=True, has_touch=True, java_script_enabled=False)
    page.set_default_timeout(6000)
    page.goto(html.resolve().as_uri())
    page.evaluate('document.fonts.ready')
    assert page.evaluate("document.fonts.check('100px Vault', 'x')")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    frame = page.locator('.frame:visible')
    assert frame.count() == 1
    frame.tap(force=True)
    assert page.url.endswith('#g1'), page.url
    first = frame.screenshot()
    page.locator('a.w:visible').tap()
    assert page.url.endswith('#g4')
    assert first != frame.screenshot()
    second = frame.screenshot()
    page.locator('label[for=map]').tap()
    assert frame.screenshot() != second
    page.locator('label[for=map]').tap()
    page.get_by_text('First shot', exact=True).first.tap()
    page.locator('a.f:visible').tap()
    assert page.url.endswith('#g161')
    page.get_by_text('Reset', exact=True).tap()
    assert page.url.endswith('#g0')
    page.locator('label[for=type]').tap()
    entry = page.locator('#entry')
    page.locator('label[for=entry]').tap()
    page.keyboard.type('w')
    assert entry.input_value() == 'w'
    moved = entry.screenshot()
    page.keyboard.type('w')
    assert entry.screenshot() != moved
    page.keyboard.press('Backspace')
    assert entry.screenshot() == moved
    entry.fill('x' + 'ad' * 160 + 'w')
    assert entry.screenshot() == moved, '320 rotations must preserve the next step'
    page.keyboard.type('m')
    assert entry.screenshot() != moved
    page.get_by_text('Clear moves', exact=True).tap()
    assert entry.input_value() == ''
    browser.close()
