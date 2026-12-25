"""Generate one self-contained, script-free page with keyboard and touch play."""
import base64
from pathlib import Path
from game import keys, states, names, move, paths, start


def touch_panel(state):
    # The canonical input for each destination is the shortest path to it.
    # A phone can navigate using just the fragment history of this document.
    steps = paths[state]
    labels = [('a', '↶ Left'), ('w', '↑ Forward'), ('d', '↷ Right'),
              ('s', '↓ Back'), ('f', 'Fire')]
    controls = ''.join(
        f'<a class="{k}" href="#{names[move(state, k)]}">{label}</a>'
        for k, label in labels
    )
    return (f'<section id="{names[state]}"><div class="frame" data-view="{steps}" '
            f'data-map="{steps}m"></div><nav>{controls}</nav></section>')


def embed():
    template = Path('template.html').read_text()
    data = base64.b64encode(Path('ForgeAtlas.woff2').read_bytes()).decode('ascii')
    # The start screen doubles as the fallback for an absent fragment.
    panels = ''.join(touch_panel(t) for t in [*states[1:], start])
    shot = start
    for cmd in 'wwawwwwwdww':
        shot = move(shot, cmd)
    assert move(shot, 'f')[-1] == 1
    page = template.replace('FONTDATA', data).replace('PANELS', panels)
    Path('ForgeAtlas.html').write_text(page.replace('FIRSTSHOT', names[shot]))


if __name__ == '__main__':
    from fontTools.ttLib import TTFont, woff2
    font = TTFont('ForgeAtlas.ttf', lazy=True, recalcTimestamp=False)
    font.flavor = 'woff2'
    font.flavorData = woff2.WOFF2FlavorData(transformedTables=set())
    font.save('ForgeAtlas.woff2')
    embed()
