"""Generate a regional site and standalone viewer with native fragment links and text entry."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import sys
from colors import font_name
from poses import FONTS, NAMES, PATHS, LOCATIONS, START, move, region

BUTTONS = [('a', 'Left'), ('w', 'Forward'), ('d', 'Right'), ('s', 'Back'), ('f', 'Fire')]


def panel(pose):
    nav = ''
    for key, label in BUTTONS:
        dest = move(pose, key)
        if key == 'f' and pose[-1]:
            label = 'Lower'
        if key in 'ws' and dest[:2] == pose[:2]:
            nav += f'<span class="{key}" aria-disabled="true">{label}</span>'
        else:
            nav += f'<a class="{key}" href="#{NAMES[dest]}">{label}</a>'
    dest = move(pose, 'w')
    view = f'class="frame" data-view="{PATHS[pose]}" data-map="{PATHS[pose]}m"'
    if dest[:2] == pose[:2]:
        scene = f'<div {view} role="img" aria-label="Hangar view"></div>'
    else:
        scene = f'<a {view} href="#{NAMES[dest]}" aria-label="Move forward"></a>'
    return f'<section id="{NAMES[pose]}" data-region="{region(pose)}">{scene}<nav>{nav}</nav></section>'


def face(family, url):
    return (f"@font-face{{font-family:{family};src:url({url}) format('woff2');"
            "font-display:block}")


def render(out):
    template = Path(__file__).with_name('viewer.html').read_text()
    panels = ''.join(panel(pose) for pose in [*list(PATHS)[1:], START])
    page = template.replace('PANELS', panels)
    page = page.replace('POSITION_COUNT', str(len(LOCATIONS))).replace('VIEW_COUNT', str(len(PATHS)))

    def with_fonts(rules, reduced=False):
        html = page.replace('FULL_DEFAULT', '' if reduced else 'checked')
        html = html.replace('REDUCED_DEFAULT', 'checked' if reduced else '')
        return html.replace('FONT_RULES', '\n'.join(rules))

    # Each complete face supports both touch and typing without a network.
    offline = []
    for reduced in (False, True):
        name = font_name('Hangar', reduced)
        data = b64encode((out/(name+'.woff2')).read_bytes()).decode('ascii')
        offline.append(face(name, 'data:font/woff2;base64,' + data))
    (out/'Hangar.html').write_text(with_fonts(offline))

    # CSS requests only the active palette and the visible region or input.
    site = out/'site'
    site.mkdir(exist_ok=True)
    rules = []
    for family in FONTS:
        for reduced in (False, True):
            name = font_name(family, reduced)
            content = (out/(name+'.woff2')).read_bytes()
            filename = f'{name}-{sha256(content).hexdigest()[:16]}.woff2'
            (site/filename).write_bytes(content)
            rules.append(face(name, filename))
        if family != 'Hangar':
            rules.append(f'[data-region="{family}"]{{--scene-font:{family};'
                         f'--reduced-font:{font_name(family, True)}}}')
    (site/'index.html').write_text(with_fonts(rules))
    (site/'reduced.html').write_text(with_fonts(rules, reduced=True))


if __name__ == '__main__':
    render(Path(sys.argv[1]))
