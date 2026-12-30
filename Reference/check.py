"""Headless read-only inspection of the shipped athlete and the active action."""
import bpy, json, math, hashlib, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
src=Path('main.blend').resolve()
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
s=bpy.context.scene; O=bpy.data.objects; rig=O['Athlete_Rig'];head=O['Head']
obs=[o for o in rig.children if o.type=='MESH']
clothes=['ArmSleeve_L','ArmSleeve_R','Jersey_Number27','Shorts','WristSweatband_L','SportsWatch_R']
checkpoints=(1,16,31,43,61)
R=dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),blender=bpy.app.version_string,bones=len(rig.data.bones),bone_names=[b.name for b in rig.data.bones],actions={a.name:[round(v,2) for v in a.frame_range] for a in bpy.data.actions},assigned=rig.animation_data.action.name,images={i.name:bool(i.packed_file) for i in bpy.data.images if i.name in ['JerseyTexture_Packed','TrackTexture_Packed']},libraries=[i.filepath for i in bpy.data.libraries],weights={},modifiers={},keys_mm={},cameras=[o.name for o in s.objects if o.type=='CAMERA'],drivers={},inspection='Active action only. Final evaluated meshes versus Body, 61 viewport frames and five render-subdivision samples. Self intersections, hair and fingers excluded. Signed distances use nearest face normals.',frames={},detail={})
for o in obs:
    w=[sum(g.weight for g in v.groups if o.vertex_groups[g.group].name in rig.data.bones and rig.data.bones[o.vertex_groups[g.group].name].use_deform) for v in o.data.vertices]
    R['weights'][o.name]=dict(vertices=len(w),minimum=min(w),maximum=max(w),bad=sum(abs(x-1)>.001 for x in w))
    R['modifiers'][o.name]=[m.type for m in o.modifiers]
    if o.data.shape_keys:
        keys=o.data.shape_keys.key_blocks
        for k in list(keys)[1:]:R['keys_mm'][k.name]=round(1000*max((v.co-k.data[i].co).length for i,v in enumerate(keys[0].data)),4)
R['modifiers']['Podium']=[m.type for m in O['Podium'].modifiers]
def mesh(o,tri=True):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    xyz=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',xyz)
    A=np.asarray(ev.matrix_world,dtype=np.float32)
    p=xyz.reshape(-1,3)@A[:3,:3].T+A[:3,3]
    t=None
    if tri:
        m.calc_loop_triangles();t=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3)
    ev.to_mesh_clear();return p,t
def tree(p,t):return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def framefit(cam,p):
    M=cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=s.render.resolution_x,y=s.render.resolution_y)@cam.matrix_world.inverted()
    v=np.c_[p,np.ones(len(p))]@np.array(M).T;uv=v[:,:2]/v[:,3,None]*.5+.5
    return [round(float(x),4) for x in [*uv.min(axis=0),*uv.max(axis=0)]]
s.frame_set(1)
for prop in ('smile','blink'):
    out=[]
    for val in (0.,1.):
        head[prop]=val;head.update_tag();bpy.context.view_layer.update();out.append(mesh(head,False)[0])
    R['drivers'][prop]=round(float(np.linalg.norm(out[1]-out[0],axis=1).max()*1000),4)
    head[prop]=0.;head.update_tag();bpy.context.view_layer.update()
def stats(sample,body):
    distances=[]
    for x in sample:
        v=Vector(x);q,n,_,d=body.find_nearest(v)
        if q is not None: distances.append(d if (v-q).dot(n)>=0 else -d)
    return dict(samples=len(distances),negative=sum(x<0 for x in distances),below_minus_0_5mm=sum(x<-.0005 for x in distances),minimum_mm=round(1000*min(distances),4) if distances else None)
def run(f):
    s.frame_set(f);bpy.context.view_layer.update();P,T=mesh(O['Body']);body=tree(P,T)
    row={'flexion_deg':{},'vs_body':{},'accessory_vs_sleeve':{}}
    sleeves={}
    for side in ('L','R'):
        u=rig.pose.bones['UpperArm.'+side];v=rig.pose.bones['Forearm.'+side]
        row['flexion_deg'][side]=round(math.degrees((u.tail-u.head).angle(v.tail-v.head)),3)
    for name in clothes:
        p,t=mesh(O[name]);cloth=tree(p,t)
        entry={'overlap_pairs':len(cloth.overlap(body))}
        side=name[-1]
        if name.startswith('ArmSleeve'):
            sleeves[side]=cloth
            center=np.array(rig.matrix_world@rig.pose.bones['Forearm.'+side].head)
            e=p[np.linalg.norm(p-center,axis=1)<.128]
            entry['elbow']=stats(e,body)
            if f in checkpoints:entry['whole_sleeve']=stats(p,body)
        if name in clothes[4:]:
            row['accessory_vs_sleeve'][name]=len(cloth.overlap(sleeves[side]))
            if f in checkpoints:entry['accessory']=stats(p,body)
        row['vs_body'][name]=entry
    if f in checkpoints:
        vs=np.vstack([mesh(o,False)[0] for o in obs])
        row['camera_bounds']={n:framefit(O[n],vs) for n in R['cameras'] if n.startswith(('CAM_01','CAM_02','CAM_03'))}
    return row
for group,frames in [('frames',range(1,62)),('detail',checkpoints)]:
    if group=='detail':
        for ob in obs:
            for m in ob.modifiers:
                if m.type=='SUBSURF':m.levels=m.render_levels
    for f in frames:
        R[group][f]=run(f)
        if f%10==0 or f in checkpoints:print('AUDIT',group,f,R[group][f]['flexion_deg'],flush=True)
    rows=list(R[group].values())
    R[group+'_summary']={'body_pairs':{k:sum(row['vs_body'][k]['overlap_pairs'] for row in rows) for k in clothes},'minimum_elbow_mm':{k:min((row['vs_body'][k]['elbow']['minimum_mm'] for row in rows if row['vs_body'][k]['elbow']['minimum_mm'] is not None),default=None) for k in clothes[:2]},'accessory_vs_sleeve':{k:sum(row['accessory_vs_sleeve'][k] for row in rows) for k in clothes[4:]},'peak_flexion_deg':{side:max(row['flexion_deg'][side] for row in rows) for side in ('L','R')}}
    print('SUMMARY',group,R[group+'_summary'],flush=True)
    src.with_name('check.json').write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf8')
print('KEYS',R['keys_mm'],'DRIVER MOVEMENT MM',R['drivers'],'PACKED',R['images'],'ACTIVE',R['assigned'],flush=True)
assert R['bones']==43 and len(R['keys_mm'])>=10 and min(R['keys_mm'].values())>0 and len(R['images'])==2 and all(R['images'].values()) and not R['libraries']
assert not [i for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
assert len(obs)>=10 and min(R['drivers'].values())>0 and 'NODES' in R['modifiers']['Podium']
assert R['sha256']==hashlib.sha256(src.read_bytes()).hexdigest()
