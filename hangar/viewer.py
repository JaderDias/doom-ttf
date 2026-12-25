"""Generate a standalone HTML viewer with native fragment links and text entry."""
from base64 import b64encode
from pathlib import Path
import sys
from poses import NAMES, PATHS, START, move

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
    return (f'<section id="{NAMES[pose]}"><div class="frame" '
            f'data-view="{PATHS[pose]}" data-map="{PATHS[pose]}m" role="img" aria-label="Hangar view"></div>'
            f'<nav>{nav}</nav></section>')


def render(out):
    data = b64encode((out/'Hangar.woff2').read_bytes()).decode('ascii')
    template = Path(__file__).with_name('viewer.html').read_text()
    panels = ''.join(panel(pose) for pose in [*list(PATHS)[1:], START])
    page = template.replace('PANELS', panels).replace('FONTDATA', data)
    (out/'Hangar.html').write_text(page)


if __name__ == '__main__':
    render(Path(sys.argv[1]))
