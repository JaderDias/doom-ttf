"""Generate a self-contained offline viewer from the game font."""
from pathlib import Path
import base64

def embed():
    template = Path('template.html').read_text().replace('font/ttf', 'font/woff2')
    data = base64.b64encode(Path('ForgeAtlas.woff2').read_bytes()).decode('ascii')
    Path('ForgeAtlas.html').write_text(template.replace('FONTDATA', data))

if __name__ == '__main__':
    from fontTools.ttLib import TTFont, woff2
    font = TTFont('ForgeAtlas.ttf', lazy=True, recalcTimestamp=False)
    font.flavor = 'woff2'
    font.flavorData = woff2.WOFF2FlavorData(transformedTables=set())
    font.save('ForgeAtlas.woff2')
    embed()
