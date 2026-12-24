"""bbmodel files in tools/models -> compact geometry + animation JSON that the mod loads at runtime."""
import json, math, os, shutil, glob
import numpy as np
here=os.path.dirname(os.path.abspath(__file__)); res=os.path.join(here,'..','src/main/resources/assets/retdaanav')
os.makedirs(res+'/rd_models',exist_ok=True)
RENAME={'ret_ajgar_dragon_v2':'ajgar_dragon','ret_giddh':'giddh','gehrai_leviathan':'leviathan','khooni_shark':'shark','neel_whale':'whale','laal_octopus':'octopus'}
def rad(r): return [round(math.radians(-r[0]),5), round(math.radians(-r[1]),5), round(math.radians(r[2]),5)]
for path in sorted(glob.glob(here+'/models/*.bbmodel')):
    stem=os.path.basename(path)[:-8]; name=RENAME.get(stem,stem)
    bb=json.load(open(path)); els={e['uuid']:e for e in bb['elements']}
    parts=[]; by_uuid={}; lo=np.full(3,1e9); hi=-lo
    def walk(node,parent,po):
        global lo,hi
        if node['name'].startswith('player'): return
        o=node['origin']; used={p['name'] for p in parts if p['parent']==parent}; nm=node['name']; k=2
        while nm in used: nm=f"{node['name']}_{k}"; k+=1
        pivot=[-o[0],24-o[1],o[2]] if po is None else [-(o[0]-po[0]),-(o[1]-po[1]),o[2]-po[2]]
        idx=len(parts); boxes=[]; kids=[]
        parts.append(dict(name=nm,parent=parent,pivot=pivot,rot=rad(node.get('rotation',[0,0,0])),boxes=boxes)); by_uuid[node['uuid']]=idx
        for c in node['children']:
            if isinstance(c,str):
                e=els[c]; fr,to=e['from'],e['to']; u,v=e['uv_offset']; lo=np.minimum(lo,fr); hi=np.maximum(hi,to)
                boxes.append([u,v,o[0]-to[0],o[1]-to[1],fr[2]-o[2],to[0]-fr[0],to[1]-fr[1],to[2]-fr[2]])
            else: kids.append(c)
        for c in kids: walk(c,idx,o)
    for top in bb['outliner']: walk(top,-1,None)
    anims=[]
    for a in bb.get('animations',[]):
        tracks=[]
        for uid,an in a['animators'].items():
            if uid not in by_uuid: continue
            keys=sorted(an['keyframes'],key=lambda k:k['time'])
            tracks.append(dict(part=by_uuid[uid],keys=[rad([float(k['data_points'][0][c]) for c in 'xyz']) for k in keys]))
        anims.append(dict(name=a['name'],length=a['length'],tracks=tracks))
    json.dump(dict(tw=bb['resolution']['width'],th=bb['resolution']['height'],parts=parts,anims=anims),open(f'{res}/rd_models/{name}.json','w'),separators=(',',':'))
    shutil.copy(path[:-8]+'.png',f'{res}/textures/entity/{name}.png')
    print(f'{name:18s} parts {len(parts):4d} size px {(hi-lo).astype(int)} anims {[a["name"] for a in anims]}')
