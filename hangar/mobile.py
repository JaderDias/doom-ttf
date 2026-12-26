"""Exercise both input paths in mobile Chrome while page scripts are disabled."""
import atexit
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from threading import Thread
from urllib.parse import urljoin, urlparse
from pathlib import Path
from PIL import Image
import sys
from playwright.sync_api import sync_playwright

target = sys.argv[1]
if not target.startswith('https://'):
    root = Path(target)/'site'
    httpd = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=root))
    Thread(target=httpd.serve_forever, daemon=True).start()
    atexit.register(httpd.server_close)
    atexit.register(httpd.shutdown)
    target = f'http://127.0.0.1:{httpd.server_port}/'
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    phone = dict(viewport={'width': 375, 'height': 667}, is_mobile=True,
                 has_touch=True, java_script_enabled=False)
    page = browser.new_page(**phone)
    page.set_default_timeout(30000)
    requests = []

    def track(request):
        if request.resource_type == 'font':
            requests.append(Path(urlparse(request.url).path).name.split('-')[0])

    def ready(name):
        # Wait for the CSS-selected face without requesting an unused font.
        page.evaluate("document.body.offsetWidth")
        page.evaluate("document.fonts.ready")
        assert page.evaluate("(name) => [...document.fonts].some("
                             "f => f.family === name && f.status === 'loaded')", name), (name, requests)

    def select_palette(option, face):
        page.locator(f'label[for={option}]').tap()
        assert page.locator('#'+option).is_checked()
        ready(face)

    def check_explainer(face):
        article = page.locator('#how-it-works')
        assert article.is_visible()
        before = page.url, requests.copy()
        summary = article.locator('summary')
        summary.tap()
        ready(face)
        samples = article.locator('samp')
        commands = samples.all_text_contents()
        assert commands == article.locator('figcaption kbd').all_text_contents()
        assert commands == ['w', 'ww', 'wwa', 'wwaf', 'wwafm', 'wwafmm']
        assert samples.evaluate_all('(els, face) => els.every(el => el.clientWidth > 0 && '
                                    'getComputedStyle(el).fontFamily === face)', face)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        summary.tap()
        assert (page.url, requests) == before

    page.on('request', track)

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
    assert page.locator('#full').is_checked()
    ready('Entrance')
    assert requests == ['Entrance'], requests
    check_explainer('Entrance')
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
    full_map = frame.screenshot()
    assert full_map != first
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
    ready('Hall')
    assert requests[:2] == ['Entrance', 'Hall'], requests
    assert set(requests) == {'Entrance', 'Hall'}
    hall = Image.open(BytesIO(frame.screenshot())).convert('RGB')
    assert len(set(hall.tobytes()[::3])) > 20, 'Expected a second color scene'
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
    ready('Hangar')
    assert set(requests) == {'Entrance', 'Hall', 'Hangar'}, requests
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
    entry.fill('x'+'w'*7)
    assert entry.screenshot() != typed
    # Changing the palette must keep both the text and the touch history.
    commands = entry.input_value()

    def typed_view(family):
        # Tapping a palette label moves focus. Compare the same input state
        # on both sides of the switch, including the browser's scroll offset.
        entry.focus()
        page.keyboard.press('End')
        assert entry.input_value() == commands
        assert entry.evaluate('el => getComputedStyle(el).fontFamily') == family
        return entry.screenshot()

    full_text = typed_view('Hangar')
    select_palette('reduced', 'HangarReduced')
    assert typed_view('HangarReduced') != full_text
    select_palette('full', 'Hangar')
    assert typed_view('Hangar') == full_text
    check_explainer('Hangar')
    assert entry.input_value() == commands
    print('Full-color start and typing requests', requests)

    # A cold start through the reduced URL should skip the full-color files.
    page.close()
    requests.clear()
    page = browser.new_page(**phone)
    page.set_default_timeout(30000)
    page.on('request', track)
    page.on('console', diagnostic)
    page.goto(urljoin(target, 'reduced.html'), timeout=60000)
    assert page.locator('#reduced').is_checked()
    ready('HangarReduced')
    assert requests == ['HangarReduced'], requests
    frame = page.locator('.frame:visible')
    reduced_start = frame.screenshot()
    assert reduced_start != first
    page.locator('label[for=map]').tap()
    assert frame.screenshot() == full_map
    page.locator('label[for=map]').tap()
    for distance in range(1, 8):
        frame.tap()
        route = 'x' + 'w' * distance
        page.locator(f'.frame[data-view="{route}"]:visible').wait_for()
    ready('HangarReduced')
    reduced_hall = frame.screenshot()
    assert reduced_hall != reduced_start
    # Crossing the boundary, typing and returning to touch share one file.
    page.locator('label[for=type]').tap()
    entry = page.locator('#entry')
    entry.fill(route)
    ready('HangarReduced')
    assert entry.evaluate('el => getComputedStyle(el).fontFamily') == 'HangarReduced'
    page.locator('label[for=touch]').tap()
    assert frame.screenshot() == reduced_hall
    assert requests == ['HangarReduced'], requests
    page.locator('a.f:visible').tap()
    page.locator('a.f:visible', has_text='Lower').wait_for()
    shot = frame.screenshot()
    position = page.url
    select_palette('full', 'Hall')
    assert page.url == position and frame.screenshot() != shot
    select_palette('reduced', 'HangarReduced')
    assert page.url == position and frame.screenshot() == shot
    page.get_by_text('Reset', exact=True).tap()
    page.wait_for_url('**#g0')
    assert frame.screenshot() == reduced_start
    assert requests == ['HangarReduced', 'Hall'], requests
    check_explainer('HangarReduced')
    select_palette('full', 'Entrance')
    assert frame.screenshot() == first
    print('Reduced-color start and switching requests', requests)
    browser.close()
    print('Mobile Chrome passed with page scripts disabled.')
