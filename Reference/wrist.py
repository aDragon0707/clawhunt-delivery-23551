import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
assert not bpy.data.libraries
assert not [a.name for a in bpy.data.images if a.source=='FILE' and not a.packed_file]
if 'Athlete_Rig' in bpy.data.objects:
 rig=bpy.data.objects['Athlete_Rig']
 def sample(f):
  s.frame_set(f);bpy.context.view_layer.update()
  return {side:dict(wrist=list(rig.matrix_world@rig.pose.bones['Forearm.'+side].tail),upper=list(rig.pose.bones['UpperArm.'+side].matrix.to_quaternion()),flexion=math.degrees(rig.pose.bones['UpperArm.'+side].vector.angle(rig.pose.bones['Forearm.'+side].vector))) for side in ('L','R')}
 rows=[sample(f) for f in [1,16,31,43,61,1]]
 for side in ['L','R']:
  assert (Vector(rows[0][side]['wrist'])-Vector(rows[2][side]['wrist'])).length>.05
  assert (Vector(rows[0][side]['wrist'])-Vector(rows[-1][side]['wrist'])).length<.0001
  assert abs(rows[2][side]['flexion']-rows[3][side]['flexion'])<1
 s.frame_set(31);head=bpy.data.objects['Head']
 old=[head[k] for k in ['smile','blink']]
 head['smile']=.65;head['blink']=.75;head.update_tag();bpy.context.view_layer.update()
 extra={k.name:k.value for k in head.data.shape_keys.key_blocks if k.name in ['Blink_L','Blink_R','Smile']}
 assert min(extra.values())>.4
 same=(rig.matrix_world@rig.pose.bones['Forearm.L'].tail-Vector(rows[2]['L']['wrist'])).length
 assert same<.0001
 for k,v in zip(('smile','blink'),old):head[k]=v
 head.update_tag();bpy.context.view_layer.update()
 json.dump(dict(frames=[1,16,31,43,61,1],samples=rows,combo=extra,wrist_drift=same),open('wrist.json','w'),indent=2)
if 'Envelope' in bpy.data.objects:s.frame_set(1)
if sys.argv[-1]=='save':
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(Path(bpy.data.filepath).name if False else Path.cwd()/Path(bpy.data.filepath).name),compress=True)
