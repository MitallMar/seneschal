import unreal as ue,runpy,json,math,os
root="C:/Polyana/_work/Bucket59_1312/bake01/"
base='/Game/Polyana/Cinematics/Bucket01'
gc,mat,seqpath=[base+'/'+name for name in ('GC_BucketImpact','M_BucketImpact','LS_BucketImpact')]
guard=runpy.run_path('C:/Users/Admin/.codex/skills/unreal-editor-automation/scripts/guard.py')['require_copy']
guard('C:/Polyana/Unreal/Polyana/Polyana.uproject','C:/Polyana/Unreal/Forest59_1212/Polyana.uproject','5.9',base,[gc,mat,seqpath])
ed=ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
world=ed.get_editor_world()
assert world.get_path_name()=='/Game/Polyana/Maps/L_TerrainTest.L_TerrainTest' and ed.get_game_world() is None
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
bucket={a.get_actor_label():a for a in actors.get_all_level_actors() if 'Bucket' in a.get_actor_label()}
stone=bucket['Camp_BucketPebble']
disk=bucket['Camp_BucketWaterSurface']
lib=ue.EditorAssetLibrary
at=ue.AssetToolsHelpers.get_asset_tools()
cfg=json.load(open(root+'motion.json'))
def save(asset,path):
    assert asset.get_path_name()==path+'.'+path.split('/')[-1]
    assert lib.save_loaded_asset(asset,False)


def import_water():
    assert not lib.does_asset_exist(gc)
    task=ue.AssetImportTask()
    for k,v in dict(filename=root+'GC_BucketImpact.abc',destination_path=base,automated=True,save=False,replace_existing=False).items():
        task.set_editor_property(k,v)
    opts=ue.AbcImportSettings()
    opts.set_editor_property('import_type',ue.AlembicImportType.GEOMETRY_CACHE)
    samp=opts.get_editor_property('sampling_settings')
    samp.set_editor_property('frame_end',cfg['frames']-1)
    gs=opts.get_editor_property('geometry_cache_settings')
    gs.set_editor_property('compressed_position_precision',.002)
    gs.set_editor_property('apply_constant_topology_optimizations',True)
    gs.set_editor_property('motion_vectors',ue.AbcGeometryCacheMotionVectorsImport.CALCULATE_MOTION_VECTORS_DURING_IMPORT)
    task.set_editor_property('options',opts)
    at.import_asset_tasks([task])
    cache=ue.load_asset(gc)
    assert isinstance(cache,ue.GeometryCache),task.get_editor_property('imported_object_paths')
    save(cache,gc)
    return cache.start_frame,cache.end_frame


def water_material():
    assert not lib.does_asset_exist(mat)
    m=at.create_asset(mat.split('/')[-1],base,ue.Material,ue.MaterialFactoryNew())
    mel=ue.MaterialEditingLibrary
    m.set_editor_property('used_with_water',True)
    m.set_editor_property('two_sided',True)
    mel.set_material_usage(m,ue.MaterialUsage.MATUSAGE_GEOMETRY_CACHE)
    def node(name,x,y,**attrs):
        n=mel.create_material_expression(m,getattr(ue,'MaterialExpression'+name),x,y)
        for k,v in attrs.items():n.set_editor_property(k,v)
        return n
    def link(a,b,name,output=''):
        assert mel.connect_material_expressions(a,output,b,name),name
    def color(name,y,rgb):
        return node('VectorParameter',-950,y,parameter_name=name,default_value=ue.LinearColor(*rgb,1))
    top=node('SubstrateSingleLayerWaterBSDF',-300,0)
    assert mel.connect_material_property(top,'',ue.MaterialProperty.MP_FRONT_MATERIAL)
    ex=color('Extinction',300,(.20,.17,.15))
    alb=color('Albedo',480,(.013,.023,.027))
    # На гребне и каплях рассеяние выше из-за пузырьков воздуха.
    wp=node('WorldPosition',-1580,-450)
    z=node('ComponentMask',-1410,-450,r=False,g=False,b=True,a=False)
    assert [z.get_editor_property(k) for k in ('r','g','b','a')]==[False,False,True,False]
    link(wp,z,'')
    dz=node('Subtract',-1260,-450,const_b=float(cfg['center'][2]+.32))
    link(z,dz,'A')
    gain=node('Multiply',-1110,-450,const_b=.24)
    link(dz,gain,'A')
    clip=node('Saturate',-970,-450)
    link(gain,clip,'')
    mix=node('LinearInterpolate',-570,-280)
    link(color('Surface',-240,(.004,.008,.009)),mix,'A','RGB')
    link(color('Crest',-90,(.035,.05,.058)),mix,'B','RGB')
    link(clip,mix,'Alpha')
    link(mix,top,'BaseColor')
    # Светлое небо на изогнутой поверхности, с компенсацией экспозиции.
    reflection=node('ReflectionVectorWS',-1680,-950)
    custom=node('Custom',-1180,-950)
    pins=[]
    for name in ['V','Lift']:
        pin=ue.CustomInput()
        pin.set_editor_property('input_name',name)
        pins.append(pin)
    custom.set_editor_property('inputs',pins)
    custom.set_editor_property('output_type',ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property('code',"""
float3 r=normalize(V);
float a=saturate(dot(r,normalize(float3(0.65,-0.58,0.49))));
float b=saturate(dot(r,normalize(float3(-0.2,0.62,0.76))));
float sky=0.009+0.05*saturate(r.z*0.6+0.4)+0.52*pow(b,18);
float3 fill=sky*float3(0.72,0.91,1.0)*Lift;
float3 sun=float3(1.,.88,.64)*(0.14*pow(a,110)+0.5*pow(a,700));
return fill+sun*(0.5+0.65*Lift);
""")
    link(reflection,custom,'V')
    link(clip,custom,'Lift')
    inv=node('EyeAdaptationInverse',-750,-950)
    link(custom,inv,'LightValueInput')
    link(inv,top,'EmissiveColor')
    phase=node('Constant',-800,670,r=.1)
    link(ex,top,'WaterExtinction')
    link(alb,top,'WaterAlbedo')
    link(phase,top,'WaterPhaseG')
    link(node('Constant',-900,0,r=.41),top,'Specular')
    link(node('ScalarParameter',-900,100,parameter_name='Roughness',default_value=.13),top,'Roughness')
    opacity=node('Multiply',-750,-460,const_b=.075)
    link(clip,opacity,'A')
    link(opacity,top,'TopMaterialOpacity')
    aux=node('SingleLayerWaterMaterialOutput',-250,640)
    scatter=node('Multiply',-680,500)
    absorb=node('Subtract',-470,500)
    link(ex,scatter,'A','RGB')
    link(alb,scatter,'B','RGB')
    link(ex,absorb,'A','RGB')
    link(scatter,absorb,'B')
    link(scatter,aux,'ScatteringCoefficients')
    link(absorb,aux,'AbsorptionCoefficients')
    link(phase,aux,'PhaseG')
    mel.recompile_material(m)
    save(m,mat)
    return m.get_path_name()


def build():
    assert not lib.does_asset_exist(seqpath)
    seq=at.create_asset(seqpath.split('/')[-1],base,ue.LevelSequence,ue.LevelSequenceFactoryNew())
    assert ue.LevelSequenceEditorBlueprintLibrary.open_level_sequence(seq)
    seq.set_display_rate(ue.FrameRate(cfg['fps'],1))
    seq.set_playback_start(0)
    end=cfg['frames']-1
    seq.set_playback_end(end)
    editor=ue.get_editor_subsystem(ue.LevelSequenceEditorSubsystem)
    def section(binding,cls):
        sec=binding.add_track(cls).add_section()
        sec.set_range(0,end)
        return sec
    def transform(binding,keys):
        for old in binding.get_tracks():
            if isinstance(old,ue.MovieScene3DTransformTrack):binding.remove_track(old)
        ch=section(binding,ue.MovieScene3DTransformTrack).get_all_channels()
        for f,values in keys:
            for channel,value in zip(ch,values):
                channel.add_key(ue.FrameNumber(f),float(value),interpolation=ue.MovieSceneKeyInterpolation.LINEAR)
    # Исходные объекты карты остаются на своих местах после закрытия секвенции.
    vis=section(seq.add_possessable(disk),ue.MovieSceneVisibilityTrack)
    vis.get_all_channels()[0].add_key(ue.FrameNumber(0),False)
    x,y,z=cfg['center']
    dx,dy=cfg['offset']
    assert abs(stone.get_actor_location().x-x-dx)<.05
    transform(seq.add_possessable(stone),[(i,(x+dx,y+dy,v,-10,-30,0,.6,.6,.6)) for i,v in enumerate(cfg['z'])])
    water=actors.spawn_actor_from_class(ue.GeometryCacheActor,ue.Vector(x,y,z),transient=True)
    try:
        comp=water.root_component
        comp.set_geometry_cache(ue.load_asset(gc))
        comp.set_material(0,ue.load_asset(mat))
        comp.set_looping(False)
        comp.play()
        wb=editor.add_spawnable_from_instance(seq,water)
        transform(wb,[(0,(x,y,z,0,0,0,1,1,1))])
        sec=section(wb,ue.MovieSceneGeometryCacheTrack)
        params=sec.get_editor_property('params')
        params.set_editor_property('geometry_cache_asset',ue.load_asset(gc))
        sec.set_editor_property('params',params)
    finally:
        actors.destroy_actor(water)
    pos=ue.Vector(-195,582,95)
    target=ue.Vector(-120,544,17)
    look=ue.MathLibrary.find_look_at_rotation(pos,target)
    camera=actors.spawn_actor_from_class(ue.CineCameraActor,pos,look,transient=True)
    try:
        cc=camera.get_cine_camera_component()
        cc.set_editor_property('current_focal_length',51)
        cc.set_editor_property('current_aperture',11)
        settings=cc.get_editor_property('post_process_settings')
        settings.set_editor_property('override_motion_blur_amount',True)
        settings.set_editor_property('motion_blur_amount',.16)
        settings.set_editor_property('override_auto_exposure_bias',True)
        settings.set_editor_property('auto_exposure_bias',.75)
        cc.set_editor_property('post_process_settings',settings)
        focus=cc.get_editor_property('focus_settings')
        focus.set_editor_property('manual_focus_distance',113)
        cc.set_editor_property('focus_settings',focus)
        cb=editor.add_spawnable_from_instance(seq,camera)
        transform(cb,[(0,(pos.x,pos.y,pos.z,look.roll,look.pitch,look.yaw,1,1,1))])
        cut=section(seq,ue.MovieSceneCameraCutTrack)
        cut.set_camera_binding_id(seq.get_binding_id(cb))
    finally:
        actors.destroy_actor(camera)
    save(seq,seqpath)
    return [(b.get_name(),[t.get_class().get_name() for t in b.get_tracks()]) for b in seq.get_bindings()]


def make_trigger():
    path=base+'/LS_WaterOnly'
    guard('C:/Polyana/Unreal/Polyana/Polyana.uproject','C:/Polyana/Unreal/Forest59_1212/Polyana.uproject','5.9',base,[path])
    assert not lib.does_asset_exist(path)
    seq=lib.duplicate_asset(seqpath,path)
    for tr in seq.get_tracks():
        seq.remove_track(tr)
    for name in ['CameraComponent','CineCameraActor','Camp_BucketPebble','LightComponent','RectLight']:
        for b in seq.get_bindings():
            if b.get_name().startswith(name):
                b.remove()
    assert len(seq.get_bindings())==2
    save(seq,path)
    return [b.get_name() for b in seq.get_bindings()]


if __name__ == '__main__':
    import_water()
    water_material()
    build()
    ue.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    make_trigger()
