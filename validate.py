from game import keys, states, names, paths, move
from pathlib import Path
import ctypes as C
from fontTools.ttLib import TTFont
from ctypes.util import find_library
hb=C.CDLL(find_library("harfbuzz"))
P=C.c_void_p
I=C.c_int
def fn(n,r,*args):
 f=getattr(hb,'hb_'+n);f.restype=r;f.argtypes=args;return f
blob=fn('blob_create_from_file',P,C.c_char_p)(b'ForgeAtlas.ttf')
face=fn('face_create',P,P,I)(blob,0)
font=fn('font_create',P,P)(face)
buf=fn('buffer_create',P)()
add=fn('buffer_add_utf8',None,P,C.c_char_p,I,I,I)
guess=fn('buffer_guess_segment_properties',None,P)
shape=fn('shape',None,P,P,P,I)
info=fn('buffer_get_glyph_infos',C.POINTER(C.c_uint),P,C.POINTER(I))
clear=fn('buffer_reset',None,P)
def glyph(s):
 clear(buf);add(buf,s.encode(),-1,0,-1);guess(buf);shape(font,buf,None,0)
 n=I();ptr=info(buf,C.byref(n))
 visible=[ptr[5*i] for i in range(n.value) if ptr[5*i]!=silent]
 return visible[0] if len(visible)==1 else tuple(visible)
f=TTFont('ForgeAtlas.ttf')
silent=f.getGlyphID('silent')
assert f['hmtx']['silent'][0]==0
for i,t in enumerate(states):
 s=paths[t]
 xx,yy,dd,mm=t
 assert glyph(s+'m')==(f.getGlyphID('base'+str(mm)),f.getGlyphID('ptr'+str((yy*19+xx)*4+dd))),s
 assert glyph(s+'mm')==f.getGlyphID(names[t])
 for k in keys:assert glyph(s+k)==f.getGlyphID(names[move(t,k)]),(s,k)
win=Path('route').read_text()
assert glyph('W')==glyph('xw')
assert glyph('xwmw')==glyph('xww')
assert glyph('xWWx')==glyph('x')
for length in (95,96,97,512,10000):
 # Rotate in pairs. A real route after the long prefix must still work.
 prefix='x'+'ad'*(length//2)+'s'*(length%2)
 assert glyph(prefix+win[1:])==glyph(win)
 assert glyph(prefix+win[1:]+'m')==glyph(win+'m')
assert glyph(win+'a'*10000)==glyph(win)
print('Verified',len(states),'states, map toggles, all moves and 10,000-command runs.')
