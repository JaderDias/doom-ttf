from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.colorLib.builder import buildCOLR,buildCPAL
from PIL import Image,ImageDraw,ImageFont
import numpy as np, copy,itertools
from pathlib import Path
palette='0d0909 201919 38302b 554b40 786c58 ab9c7d ffeec5 506337 b5ff51 7b110b ff3920 ff8d1b ffda67 432019 783721 ac5c32 231f20 39383a 575657 83817a c3bdb0 40100a b52310 f36b30'.split()
from level import *
from chart import *
palette+=extra
from game import dirs, keys, states, names, move, paths
W,H=192,120
from functools import lru_cache
@lru_cache(None)
def corridor(x,y,d):
 dx,dy=dirs[d]
 a=np.zeros((H,W),dtype='uint8')
 depth=[]
 for i in range(W):
  b=(i-95.5)/100
  vx,vy=dx-b*dy,dy+b*dx
  hits=[]
  for j,v in enumerate((vx,vy)):
   if v:
    for r in range(1,21):
     z=(r-.5)/abs(v)
     X,Y=x+.5+vx*(z+.00001),y+.5+vy*(z+.00001)
     if not(0<=X<19 and 0<=Y<17):break
     if grid[int(Y)][int(X)]=='#':
      hits.append((z,j,int(((X if j else Y)%1)*32)));break
  z,j,u=min(hits);depth.append(z)
  for h in range(106):
   q=h-52.5
   l=46/abs(q)
   if l<z:
    U,V=(int((.5+v*l)*64)%64 for v in (b,1))
    tile=min(U,63-U)
    noise=(U*31+V*53+U*V*19)%47
    if h<53:
     c=1 if V%16<3 or tile%9<2 else 2
     if 20<tile<29 and 9<V<54:c=0 if V%8==0 else (11 if tile in (21,28) else 12)
     if tile<6:c=[0,13,14,15,13,0][tile]
    else:
     c=max(1,4-int(l)-int(tile<9)+(noise<4)-(noise>42))
     if V%16==0 or U%16==0:c=1
     if tile<6:c=[9,10,11,9,0,1][tile] if V%16>2 else 0
     if 7<tile<12:c=0 if V%4<2 else 3
    a[h,i]=c
   else:
    v=int(16+q*z*32/92)
    c=max(1,4-int(z*.8)-j)
    edge=min(u,31-u)
    noise=(u*19+v*13+u*v*23)%37
    if edge<5:
     c=[0,1,4,3,1][edge]
     if v%8<2:c=[1,3,5,4,2][edge] if v%8 else 0
    elif v<6 or v>25:
     c=[0,3,2,1,0,4][min(v,31-v)]
     if v==28:c=11 if (u+v)%6<3 else 0
    elif v in (6,7,8):
     c=0 if u%8==0 else [9,11,9][v-6]
    elif edge<9:
     c=[0,14,15,13][edge-5]
     if v in (10,23):c=5 if edge==7 else 1
    elif v==9 or v==24 or edge==9:c=0
    elif v==10 or edge==10:c=4
    elif 12<=v<=20 and edge>=12:
     c=[0,1,4][v%3]
     if edge==15:c=2
    elif v==22 and 12<=u<=14:c=10 if u==12 else 7
    else:c=max(1,c+(noise<6)-(noise>30))
    if z>2 and 1<c<6:c=max(1,c-int(z/2))
    a[h,i]=c
 return Image.fromarray(a),depth
def view(t):
 x,y,d,m=t
 dx,dy=dirs[d]
 bg,depth=corridor(x,y,d)
 im=bg.copy();p=ImageDraw.Draw(im);p.fontmode='1'
 def box(*args):p.rectangle(args[:4],fill=args[4])
 def label(x,y,s,c=6,size=10):p.text((x,y),s,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',size),fill=c,anchor='mm')
 for n,(i,j) in enumerate(bots+[goal]):
  if n<2 and m>>n&1:continue
  z=(i-x)*dx+(j-y)*dy
  if z<=0:continue
  cx=int(96+100*((j-y)*dx-(i-x)*dy)/z)
  if not 0<=cx<W or depth[cx]<z:continue
  def rect(l,b,r,e,c):box(round(cx+l/z),round(53+b/z),round(cx+r/z),round(53+e/z),c)
  if n==2:
   c=8 if m==3 else 10
   rect(-32,-37,32,46,c);rect(-29,-34,29,46,0);rect(-25,-30,25,44,2)
   label(cx,53,'EXIT' if m==3 else 'LOCK',c,max(7,int(16/z)))
  else:
   half=['..6..........','..56.......00','..456....00fe','...456..0fa99','...04450fa99e','..00004999eea','.0fe9900eaaab','0fa99ee009999','0ae90fffd0000','0e9044560bc66','0900344500bcb','00.0022399000','...0e0023ee90','..0ae90000999','..0e900560606','..090.0430606','..00..0030000','..0....09ee99','.......00b0b0','........0c0c0','.........0.0.']
   for row,line in enumerate(half):
    for col,c in enumerate(line+line[-2::-1]):
     if c!='.':rect(col*3-37,row*3-32,col*3-35,row*3-30,int(c,16))
 # twin barrels, foregrip and gauntlet
 def poly(c,*coords):p.polygon(coords,fill=c)
 for i in range(2):
  center=89+14*i
  for k,c in enumerate([0,16,17,18,19,20,19,18,18,17,17,16,0]):
   x0=center+k-6
   x1=96+(x0-96)*2
   poly(c,x0,72+abs(k-6)//3,x0+1,72+abs(k-6)//3,x1+2,102,x1,102)
 for h,w in [(76,15),(88,20)]:
  for j,c in enumerate([0,19,17,16,0]):
   box(96-w,h+j,96+w,h+j,c)
   box(97-w,h+j,100-w,h+j,16)
   box(92+w,h+j,95+w,h+j,16)
 box(95,69,97,75,0);box(96,70,96,72,10)
 for i,c in enumerate([0,14,15,13,1,14,15,13,1,14,15,13]):
  box(73-i//2,93+i,119+i//2,93+i,c)
 poly(0,40,103,63,90,74,89,85,99,86,105)
 poly(17,44,103,62,93,72,90,82,100,81,104)
 for i in range(4):
  x0=57+i*5
  poly(4,x0,98-i,x0+4,95-i,x0+9,101-i,x0+4,103-i)
  p.line((x0,98-i,x0+4,95-i),5)
 for side in (-1,1):
  p.line((96+side*5,53,96+side*7,53),6)
 # local radar
 box(2,2,30,30,18);box(3,3,29,29,0)
 for j in range(y-4,y+5):
  for i in range(x-4,x+5):
   X,Y=16+(i-x)*3,16+(j-y)*3
   if (i,j) in zones:box(X-1,Y-1,X+1,Y+1,25+zones[i,j]*2)
   if (i,j)==goal:box(X-1,Y-1,X+1,Y+1,12)
   if (i,j) in bots and not m>>bots.index((i,j))&1:box(X-1,Y-1,X+1,Y+1,10)
 box(15,15,17,17,8);p.line((16,16,16+3*dx,16+3*dy),6)
 box(0,101,191,119,0)
 for l,r,txt,col in [(0,67,'DRONES '+str(2-m.bit_count()),10),(68,101,'NESW'[d],12),(102,191,'EXIT OPEN' if m==3 else 'LOCKED',8 if m==3 else 10)]:
  box(l,102,r-1,119,18);box(l,102,r-1,102,20);box(l,103,l,118,19);box(l+1,118,r-1,119,16)
  box(l+5,104,r-6,116,0);box(l+6,105,r-7,116,1)
  for b in (l+2,r-4):
   for j in (105,114):box(b,j,b+1,j+1,16);box(b,j,b,j,20)
  label((l+r)//2,110,txt,col,11 if l==0 else 12)
 if (x,y)==goal:
  box(12,30,179,76,0);label(96,47,'SIGNAL CLEAR',8,19);label(96,65,'EXTRACTION COMPLETE',6)
 return im
glyphs={n:TTGlyphPen(None).glyph() for n in ['.notdef','m','silent','resume',*keys,*names.values(),*['v'+str(i) for i in range(len(states))]]}
layers={};cache={}
def encode(im,scale=10,base=True):
 rows={}
 for y,row in enumerate(np.array(im).tolist()):
  x=0
  for c,g in itertools.groupby(row):
   w=len(list(g))
   if c:rows.setdefault((c,x,x+w),[]).append(y)
   x+=w
 parts={0:[(0,0,im.width,im.height)]} if base else {}
 for (c,x,r),ys in rows.items():
  for _,group in itertools.groupby(enumerate(ys),lambda pair:pair[1]-pair[0]):
   Y=[v for _,v in group];parts.setdefault(c,[]).append((x,Y[0],r,Y[-1]+1))
 result=[]
 for c,rects in sorted(parts.items()):
  key=(scale,tuple(rects))
  if key not in cache:
   pen=TTGlyphPen(None)
   for x,y,r,b in rects:
    pen.moveTo((x*scale,1200-b*scale));pen.lineTo((x*scale,1200-y*scale));pen.lineTo((r*scale,1200-y*scale));pen.lineTo((r*scale,1200-b*scale));pen.closePath()
   gname='p'+str(len(cache));cache[key]=gname;glyphs[gname]=pen.glyph()
  result.append((cache[key],c))
 return result
maps={m:encode(chart(m),3) for m in range(4)}
@lru_cache(None)
def arrow(x,y,d):return encode(pointer(x,y,d),3,False)

seen={}
for m in maps:layers['base'+str(m)]=maps[m]
for i,t in enumerate(states):
 x,y,d,m=t
 layers['ptr'+str((y*19+x)*4+d)]=arrow(x,y,d)
 im=view(t)
 data=im.tobytes()
 if data not in seen:seen[data]=encode(im)
 layers[names[t]]=seen[data]
 if i%400==0:print(i,flush=True)

for n in layers:glyphs.setdefault(n,TTGlyphPen(None).glyph())
print('layers',sum(map(len,layers.values())),flush=True)

fb=FontBuilder(1200,isTTF=True);fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap({ord(ch): ('g0' if k=='x' else k) for k in keys+'mx' for ch in (k,k.upper())})
fb.setupGlyf(glyphs);fb.setupHorizontalMetrics({n:(1920 if n not in (*keys,"m","silent","resume") and not n.startswith("base") else 0,getattr(g,'xMin',0)) for n,g in glyphs.items()})
fb.setupHorizontalHeader(ascent=1200,descent=0);fb.setupNameTable(dict(familyName='Forge Atlas',styleName='Regular',psName='ForgeAtlas-Regular',fullName='Forge Atlas Regular'))
fb.setupOS2(sTypoAscender=1200,sTypoDescender=0,usWinAscent=1200,usWinDescent=0);fb.setupPost()
font=fb.font
font['COLR']=buildCOLR(layers,version=0,glyphMap=font.getReverseGlyphMap());font['CPAL']=buildCPAL([[tuple(v/255 for v in bytes.fromhex(h))+(1.,) for h in palette]])
from shaping import compile_game
compile_game(font, states, names, move, keys)
for n,parts in layers.items():glyphs[n]=copy.deepcopy(glyphs[maps[0][0][0]])
font.save('ForgeAtlas.ttf')
win=next(paths[t] for t in states if t[:2]==goal)
print(len(states),win)
Path('route').write_text(win)
