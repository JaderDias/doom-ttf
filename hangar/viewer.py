"""Generate a regional site and standalone viewer with native fragment links and text entry."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import sys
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

    # Standalone downloads keep one font for both modes and work from file://.
    data = b64encode((out/'Hangar.woff2').read_bytes()).decode('ascii')
    offline = face('Hangar', 'data:font/woff2;base64,' + data)
    (out/'Hangar.html').write_text(page.replace('FONT_RULES', offline))

    # Only the visible section or text input can cause a font download.
    site = out/'site'
    site.mkdir(exist_ok=True)
    rules = []
    for family in FONTS:
        content = (out/(family+'.woff2')).read_bytes()
        filename = f'{family}-{sha256(content).hexdigest()[:16]}.woff2'
        (site/filename).write_bytes(content)
        rules.append(face(family, filename))
        if family != 'Hangar':
            rules.append(f'[data-region="{family}"]{{--scene-font:{family}}}')
    (site/'index.html').write_text(page.replace('FONT_RULES', '\n'.join(rules)))


if __name__ == '__main__':
    render(Path(sys.argv[1]))
