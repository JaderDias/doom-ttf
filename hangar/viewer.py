"""Generate a standalone HTML viewer with native fragment links and text entry."""
from base64 import b64encode
from pathlib import Path
import sys
from poses import NAMES, PATHS, LOCATIONS, START, move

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
    return f'<section id="{NAMES[pose]}">{scene}<nav>{nav}</nav></section>'



def render(out):
    data = b64encode((out/'Hangar.woff2').read_bytes()).decode('ascii')
    template = Path(__file__).with_name('viewer.html').read_text()
    panels = ''.join(panel(pose) for pose in [*list(PATHS)[1:], START])
    page = template.replace('PANELS', panels).replace('FONTDATA', data)
    page = page.replace('POSITION_COUNT', str(len(LOCATIONS))).replace('VIEW_COUNT', str(len(PATHS)))
    (out/'Hangar.html').write_text(page)


if __name__ == '__main__':
    render(Path(sys.argv[1]))
