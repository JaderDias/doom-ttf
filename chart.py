from level import *
from PIL import Image,ImageDraw,ImageFont
import numpy as np
extra='27272a 44444a 383333 554e49 48311e 725032 411418 75252a 62180a 9a3811 111634 26316b 14321a 285426 f0f4eb 56cafa 10dfcf 060708 698efc ff6238'.split()
def xy(i,j):return 24+i*24,8+j*24
def chart(m):
 im=Image.new('L',(640,400),41);p=ImageDraw.Draw(im);p.fontmode='1'
 def txt(x,y,s,c=38,size=12):
  p.text((x,y),s,fill=c,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',size))
 def ring(x,y,r,c):p.ellipse((x-r,y-r,x+r,y+r),fill=41,outline=c,width=2)
 for (i,j),z in zones.items():
  x,y=xy(i,j)
  c=24+z*2
  p.rectangle((x-12,y-12,x+11,y+11),c)
  for a in range(-12,12,6):
   for b in range(-12,12,6):
    if (a//6+b//6)%2==0:p.rectangle((x+a,y+b,x+a+4,y+b+4),c+1)
  if z==4:
   for a in range(13):p.point((x-11+(a*7+j)%22,y-11+(a*5+i)%22),14)
 for (i,j),z in zones.items():
  x,y=xy(i,j)
  for a,b in [(1,0),(-1,0),(0,1),(0,-1)]:
   if (i+a,j+b) in zones:
    if zones[i+a,j+b]!=z and (a+b)>0:
     for e in range(8,17,4):p.line((x+a*e-b*10,y+b*e-a*10,x+a*e+b*10,y+b*e+a*10),19)
    continue
   h,k=x+a*12,y+b*12
   l=12-6*((i-b,j-a) not in zones);r=12-6*((i+b,j+a) not in zones)
   p.line((h-b*l,k-a*l,h+b*r,k+a*r),38)
   p.point((h,k),39)
   for sign in (-1,1):
    if (i+sign*b,j+sign*a) not in zones:
     p.polygon([(h+sign*b*6,k+sign*a*6),(h+sign*b*12,k+sign*a*12),(h-a*6+sign*b*12,k-b*6+sign*a*12)],41)
     p.line((h+sign*b*6,k+sign*a*6,h-a*6+sign*b*12,k-b*6+sign*a*12),38)
     p.rectangle((h+sign*b*6-1,k+sign*a*6-1,h+sign*b*6+1,k+sign*a*6+1),39)
   if (i+j)%3==0:p.line((h,k,h-a*3,k-b*3),38)
 for (i,j) in rooms:
  x,y=xy(i,j)
  for a,b in [(-7,-7),(7,7)]:ring(x+a,y+b,3,42)
 for i,j in [(7,14),(12,4),(8,5),(13,10),(5,9),(3,13),(10,15),(14,3)]:
  x,y=xy(i,j)
  for h in range(-9,10,5):
   if (i-1,j) in zones and (i+1,j) in zones:p.line((x+h,y-11,x+h,y+11),20)
   else:p.line((x-11,y+h,x+11,y+h),20)
 for n,(i,j) in enumerate(bots):
  x,y=xy(i,j)
  if m>>n&1:p.line((x-4,y-4,x+4,y+4),19,2);p.line((x-4,y+4,x+4,y-4),19,2)
  else:
   ring(x,y,8,43);p.polygon([(x-4,y-4),(x+5,y),(x-4,y+4),(x-2,y)],43)
 x,y=xy(*goal);ring(x,y,8,12);ring(x,y,4,12)
 p.line((471,18,471,382),18)
 txt(490,19,'02 / AUTOMAP',39,13);txt(489,39,'FOUNDRY',38,25)
 txt(490,78,'NORTH  ^',20)
 for n,(word,c) in enumerate([('YOU',8),('DRONE',43),('EXIT',12),('PILLARS',42)]):
  y=119+n*26;ring(497,y,5,c);txt(513,y-8,word)
 p.line((490,221,617,221),18)
 txt(490,237,'DRONES LEFT',20);txt(490,251,str(2-m.bit_count())+' / 2',43,22)
 txt(490,295,'EXIT STATUS',20);txt(490,310,'OPEN' if m==3 else 'LOCKED',8 if m==3 else 12,20)
 txt(490,362,'M  /  VIEW',39)
 return im
def pointer(i,j,d):
 im=Image.new('L',(640,400));p=ImageDraw.Draw(im)
 x,y=xy(i,j);a,b=[(0,-1),(1,0),(0,1),(-1,0)][d]
 p.ellipse((x-10,y-10,x+10,y+10),41,8)
 p.polygon([(x+a*u-b*v,y+b*u+a*v) for u,v in [(8,0),(-6,6),(-3,0),(-6,-6)]],8)
 return im
