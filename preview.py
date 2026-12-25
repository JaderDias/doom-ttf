from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
font=ImageFont.truetype('ForgeAtlas.ttf',600)
for key,s in [('Atlas','xm'),('Start','x'),('Clear',Path('route').read_text()+'m'),('Win',Path('route').read_text()),('Aim','xwwawwwwwd')]:
 im=Image.new('RGB',(960,600))
 ImageDraw.Draw(im).text((0,0),s,font=font,embedded_color=True)
 im.save(key+'.png')
