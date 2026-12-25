"""Reachable states shared by the compiler, navigation and tests."""
from level import bots, goal, grid

dirs=[(0,-1),(1,0),(0,1),(-1,0)]
start=(7,15,0,0)
keys='wad sf'.replace(' ','')
def move(t,k):
 x,y,d,m=t
 if (x,y)==goal:return t
 dx,dy=dirs[d]
 if k in 'ad':d=(d+(1 if k=='d' else -1))%4
 elif k=='f':
  i,j=x+dx,y+dy
  while grid[j][i]!='#':
   if (i,j) in bots and not m>>bots.index((i,j))&1:
    m|=1<<bots.index((i,j));break
   i+=dx;j+=dy
 else:
  z=1 if k=='w' else -1
  p=(x+dx*z,y+dy*z)
  if grid[p[1]][p[0]]!='#' and (p not in bots or m>>bots.index(p)&1) and (p!=goal or m==3):x,y=p
 return x,y,d,m
paths={start:'x'}
states=[start]
for t in states:
 for k in keys:
  u=move(t,k)
  if u not in paths:states.append(u);paths[u]=paths[t]+k
names={t:'g'+str(i) for i,t in enumerate(states)}
