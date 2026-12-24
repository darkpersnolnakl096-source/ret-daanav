"""Builds the bigger sand worm (flat segment list, so the game can slide each one along a path)."""
import math, json, uuid, io, base64, os
import numpy as np
from PIL import Image
here=os.path.dirname(os.path.abspath(__file__))
rng=np.random.default_rng(4); TW=TH=512
tex=np.zeros((TH,TW,4),np.uint8); slots={}; cur=[0,0,0]
COL={'hide':(168,112,66),'plate':(128,80,46),'lip':(196,140,88),'gum':(105,34,28),'throat':(46,10,8),'tooth':(232,216,176),'spine':(92,58,36),'glow':(255,130,30)}
def slot(kind,w,h,d):
    k=(kind,w,h,d)
    if k in slots: return slots[k]
    W,H=2*(w+d),h+d
    if cur[0]+W>TW: cur[0]=0; cur[1]+=cur[2]; cur[2]=0
    u,v=cur[0],cur[1]; assert v+H<=TH,(k,v+H)
    cur[0]+=W; cur[2]=max(cur[2],H); slots[k]=(u,v)
    R=np.clip(np.array(COL[kind],float)+rng.integers(-14,15,(H,W,1)),0,255).astype(np.uint8)
    if kind in('hide','plate','lip'):
        for y in range(H):
            if y%8 in(0,1): R[y]=(R[y]*(.62 if y%8==0 else 1.18)).clip(0,255)
        for _ in range(W*H//40):
            y,x=rng.integers(H),rng.integers(W); R[y:y+2,x:x+3]=(R[y:y+2,x:x+3]*rng.choice([.75,1.2])).clip(0,255)
    tex[v:v+H,u:u+W,:3]=R; tex[v:v+H,u:u+W,3]=255
    return slots[k]
els=[]
class Bone:
    def __init__(s,name,origin,rot=(0,0,0),parent=None):
        s.name=name; s.origin=list(origin); s.rot=list(rot); s.kids=[]; s.cubes=[]
        if parent: parent.kids.append(s)
    def cube(s,kind,x,y,z,w,h,d): s.cubes.append((kind,x,y,z,w,h,d,slot(kind,w,h,d)))
def ring(parent,name,z,R,length,kind,thick,n=12,off=0):
    w=int(math.ceil(2*R*math.tan(math.pi/n)))
    for k in range(n):
        b=Bone(f'{name}_{k}',(0,0,z),(0,0,k*360/n+off),parent); b.cube(kind,-w//2,int(R)-thick,z,w,thick,length)
root=Bone('root',(0,0,0))
head=Bone('head',(0,0,0),parent=root)
ring(head,'lip',-10,54,10,'lip',10); ring(head,'neck',0,50,28,'hide',8); ring(head,'gum',-4,45,6,'gum',12,off=15)
ring(head,'gullet',8,36,6,'gum',15); ring(head,'deep',18,25,4,'throat',19,off=15)
b=Bone('glow',(0,0,24),parent=head)
for c in ((-5,-5,10,10),(-8,-3,3,6),(5,-3,3,6),(-3,5,6,3),(-3,-8,6,3)): b.cube('glow',c[0],c[1],24,c[2],c[3],1)
Bone('back_wall',(0,0,27),parent=head).cube('throat',-22,-22,27,44,44,1)
def teeth(name,z,R,ln,n,off,lean):
    for k in range(n):
        a=Bone(f'{name}_{k}',(0,0,z),(0,0,k*360/n+off),head)
        t=Bone(f'{name}_{k}_tip',(0,R,z),(-lean,0,0),a)
        t.cube('tooth',-2,int(R)-ln//2,z-2,4,ln//2,4); t.cube('tooth',-1,int(R)-ln,z-1,2,ln//2,2)
teeth('t1',-9,45,18,26,0,38); teeth('t2',0,37,15,20,9,30); teeth('t3',10,28,11,14,0,20)
for i,ang in enumerate((45,135,225,315)):
    a=Bone(f'jaw_{i}_root',(0,0,-8),(0,0,ang),head)
    j=Bone(f'jaw_{i}',(0,52,-8),(-18,0,0),a)
    j.cube('plate',-11,48,-23,22,8,17); j.cube('plate',-7,46,-36,14,7,13); j.cube('spine',-3,43,-45,6,6,10); j.cube('tooth',-2,36,-43,4,7,3)
# 16 segments: fat through the middle and the back half, tapering only at the very end
RADII=[50,53,57,61,64,66,66,65,63,61,58,54,49,43,36,28]
SL=30; START=28
for i,R in enumerate(RADII):
    z=START+i*SL
    s=Bone(f'segment_{i+1}',(0,0,z),parent=root)
    ring(s,f's{i}',z,R,SL-5,'hide',9); ring(s,f'j{i}',z+SL-11,int(R*.9),16,'plate',12,off=15)
    sp=Bone(f'spine_{i}',(0,R,z+11),(-35,0,0),s)
    sp.cube('spine',-4,R-2,z+6,8,11,9); sp.cube('spine',-2,R+9,z+9,4,9,4)
zt=START+len(RADII)*SL
tail=Bone('tail',(0,0,zt),parent=root)
for k,r in enumerate((21,14,8)): tail.cube('plate',-r,-r,zt+k*14,2*r,2*r,14)
def out(b):
    ch=[]
    for kind,x,y,z,w,h,d,uv in b.cubes:
        u=str(uuid.uuid4()); ch.append(u)
        els.append(dict(name=kind,type='cube',box_uv=True,uuid=u,uv_offset=list(uv),origin=b.origin,**{'from':[x,y,z],'to':[x+w,y+h,z+d]},faces={}))
    ch+=[out(k) for k in b.kids]
    return dict(name=b.name,uuid=str(uuid.uuid4()),origin=b.origin,rotation=b.rot,children=ch)
tree=[out(root)]
img=Image.fromarray(tex); img.save(os.path.join(here,'models','ret_daanav.png'))
json.dump(dict(meta=dict(format_version='4.10',model_format='modded_entity',box_uv=True),resolution=dict(width=TW,height=TH),elements=els,outliner=tree,animations=[],textures=[]),
          open(os.path.join(here,'models','ret_daanav.bbmodel'),'w'))
print('worm cubes',len(els),'atlas',cur[1]+cur[2],'length px',zt+42)
