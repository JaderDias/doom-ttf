"""Exercise both input paths in mobile Chrome while page scripts are disabled."""
from io import BytesIO
from pathlib import Path
from PIL import Image
import sys
from playwright.sync_api import sync_playwright

target = sys.argv[1]
if not target.startswith('https://'):
    target = (Path(target)/'Hangar.html').resolve().as_uri()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    page = browser.new_page(viewport={'width': 375, 'height': 667}, is_mobile=True,
                            has_touch=True, java_script_enabled=False)
    page.set_default_timeout(12000)
    def diagnostic(message):
        # Log sanitizer errors without logging the data URI.
        if 'OTS parsing error' in message.text:
            print(message.text.split('OTS parsing error')[-1].split('data:')[0][:200])
        if 'Content Security Policy' in message.text:
            print('Content Security Policy prevented a resource from loading.')
    page.on('console', diagnostic)
    page.goto(target, timeout=60000)
    assert page.title() == 'Doom in a Font'
    assert page.locator('h1').inner_text() == 'Doom in a Font'
    assert page.locator('script').count() == 0
    page.evaluate("document.fonts.load('200px Hangar', 'x').then(faces => faces.length)")
    page.evaluate('document.fonts.ready')
    assert page.evaluate("document.fonts.check('200px Hangar', 'x')")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    frame = page.locator('.frame:visible')
    assert frame.count() == 1
    first = frame.screenshot()
    # A missing initial section also leaves @font-face unused in touch mode.
    scene = Image.open(BytesIO(first)).convert('RGB')
    # Screenshots round fractional positions outwards on odd-width phones.
    box = frame.bounding_box()
    assert (box['width'], box['height']) == (320, 200), box
    assert len(set(scene.tobytes()[::3])) > 20, 'Expected a color scene'
    page.locator('label[for=map]').tap()
    assert frame.screenshot() != first
    page.locator('label[for=map]').tap()
    assert frame.screenshot() == first
    assert frame.get_attribute('href') == '#g1'
    frame.tap()
    page.wait_for_url('**#g1')
    forward = frame.screenshot()
    assert first != forward
    # Walk beyond the original four-step boundary, then back up across it.
    for distance in range(2, 8):
        frame.tap()
        route = 'x' + 'w' * distance
        page.locator(f'.frame[data-view="{route}"]:visible').wait_for()
    assert frame.get_attribute('href') is None
    assert page.locator('nav .w:visible').get_attribute('aria-disabled') == 'true'
    for distance in range(6, 0, -1):
        page.locator('nav a.s:visible').tap()
        route = 'x' + 'w' * distance
        page.locator(f'.frame[data-view="{route}"]:visible').wait_for()
    page.wait_for_url('**#g1')
    assert frame.screenshot() == forward
    page.locator('a.f:visible').tap()
    page.locator('a.f:visible', has_text='Lower').wait_for()
    assert frame.screenshot() != forward
    page.locator('a.f:visible').tap()
    page.wait_for_url('**#g1')
    assert frame.screenshot() == forward
    page.get_by_text('Reset', exact=True).tap()
    page.wait_for_url('**#g0')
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
    page.keyboard.type('m')
    assert entry.screenshot() != typed
    page.keyboard.type('m')
    assert entry.screenshot() == typed
    browser.close()
    print('Mobile Chrome passed with page scripts disabled.')
