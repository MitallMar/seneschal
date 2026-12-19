"""Shared laboratory floor, fixed lights and identical idle controller for each of the ten distinct skeletons."""
import math
floor_path=base+'/Shared/M_Ground'
def ground_material():
    check_scope([floor_path])
    assert not u.EditorAssetLibrary.does_asset_exist(floor_path)
    mat=exact(u.AssetToolsHelpers.get_asset_tools().create_asset('M_Ground',base+'/Shared',u.Material,u.MaterialFactoryNew()),floor_path)
    lib=u.MaterialEditingLibrary
    expr=lib.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-360,-140)
    props(expr,constant=u.LinearColor(.32,.288,.225,1.))
    assert lib.connect_material_property(expr,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=lib.create_material_expression(mat,u.MaterialExpressionConstant,-320,80)
    props(rough,r=.95)
    assert lib.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    lib.recompile_material(mat)
    save(mat,floor_path)
    record(dict(path=floor_path))
def stage(tools):
    actor=tools.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,490),u.Rotator())
    floor=actor.static_mesh_component
    floor.set_mobility(u.ComponentMobility.MOVABLE)
    floor.set_static_mesh(load('/Engine/BasicShapes/Cube'))
    floor.set_material(0,load(floor_path))
    floor.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    actor.set_actor_scale3d(u.Vector(95.,95.,.2))
    actor.set_actor_label('Atelier floor')
    actor.tags=['HLFloor']
    for j,(angle,yaw,intensity) in enumerate([(-41,-63,3.32),(-22,-150,1.21),(-38,84,1.74),(11,-86,.77)]):
        light=tools.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,1200+j*90),u.Rotator(pitch=angle,yaw=yaw))
        light.tags=['HLKey']
        lc=light.get_component_by_class(u.DirectionalLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_intensity(intensity)
        lc.set_cast_shadows(j==0)
    return actor
def clip(case,sk,prefix='HL'):
    factory=props(u.AnimSequenceFactory(),target_skeleton=get(sk.get_skeletal_mesh_asset(),'skeleton'))
    name=prefix+case
    anim=exact(u.AssetToolsHelpers.get_asset_tools().create_asset(name,base,u.AnimSequence,factory),base+'/'+name)
    ctrl=anim.controller
    ctrl.open_bracket('Humanoit idle test',False)
    frames=90
    try:
        ctrl.set_frame_rate(u.FrameRate(30,1),False)
        ctrl.set_number_of_frames(u.FrameNumber(frames),False)
        for tag in ('Head','Spine1','LeftArm','RightArm','LeftForeArm','RightForeArm'):
            bone='mixamorig'+tag
            assert sk.get_bone_index(bone)>=0 and ctrl.add_bone_curve(bone,False)
            local=sk.get_socket_transform(bone,u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
            q=sk.get_socket_transform(bone,u.RelativeTransformSpace.RTS_WORLD).rotation
            side=1 if sk.get_socket_location(bone).x>0 else -1
            keys=[]
            for i in range(frames+1):
                t=i*math.tau/frames
                if tag=='Head': angles=dict(yaw=24*math.sin(t),roll=4*math.sin(2*t))
                elif tag=='Spine1': angles=dict(yaw=5*math.sin(t-.1),pitch=1.5*math.cos(t))
                elif 'Fore' in tag: angles=dict(roll=-9+3*math.sin(t*2))
                else: angles=dict(pitch=-side*(22+1.6*math.cos(t)),roll=side*4*math.sin(t))
                keys.append(local.rotation*q.inversed()*u.Rotator(**angles).quaternion()*q)
            assert ctrl.set_bone_track_keys(bone,[local.translation]*len(keys),keys,[local.scale3d]*len(keys),False)
    finally:ctrl.close_bracket(False)
    return anim

if job=='ground':ground_material()
