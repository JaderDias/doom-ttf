exec(open('build.py').read().split('glyphs={n:')[0])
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
 if n.value==2:return (ptr[0],ptr[5])
 assert n.value==1,(s,n.value)
 return ptr[0]
f=TTFont('ForgeAtlas.ttf')
for i,t in enumerate(states):
 s=paths[t]
 xx,yy,dd,mm=t
 assert glyph(s+'m')==(f.getGlyphID('base'+str(mm)),f.getGlyphID('ptr'+str((yy*19+xx)*4+dd))),s
 for k in keys:assert glyph(s+k)==f.getGlyphID(names[move(t,k)]),(s,k)
win=Path('route').read_text()
assert glyph('x'+'s'*(97-len(win))+win[1:]+'m')==glyph(win+'m')
print('passed',len(states)*6,len(win)-1)
