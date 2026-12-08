
"""Рендер секвенции (по умолчанию лужка; level= — любой уровень) через Movie Render Queue (PIE). render(seq, out_dir, w, h, start, end, temporal, warmup, mp4, png)."""
import unreal
LEVEL = '/Game/Polyana/Maps/L_Luzhok'
_state = {}
def render(seq='/Game/Polyana/Cinematics/LS_Luzhok_Standard', out_dir='C:/Polyana/Renders/Standard', w=1920, h=1080,
           start=None, end=None, temporal=8, warmup=90, mp4=True, png=True, name='{sequence_name}.{frame_number}', crf=16, spatial=1, level=None):
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    q = sub.get_queue(); q.delete_all_jobs()
    job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.sequence = unreal.SoftObjectPath(seq + '.' + seq.split('/')[-1])
    lv = level or LEVEL
    job.map = unreal.SoftObjectPath(lv + '.' + lv.split('/')[-1])
    job.job_name = seq.split('/')[-1]
    cfg = job.get_configuration()
    o = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    o.output_directory = unreal.DirectoryPath(out_dir)
    o.output_resolution = unreal.IntPoint(w, h)
    o.file_name_format = name
    o.override_existing_output = True
    if start is not None:
        o.use_custom_playback_range = True; o.custom_start_frame = start; o.custom_end_frame = end
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.spatial_sample_count = spatial; aa.temporal_sample_count = temporal
    aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_TSR
    aa.engine_warm_up_count = warmup; aa.render_warm_up_frames = True
    aa.use_camera_cut_for_warm_up = False
    if png: cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    if mp4:
        m4 = cfg.find_or_add_setting_by_class(unreal.MoviePipelineMP4EncoderOutput)
        m4.set_editor_property('constant_rate_factor', crf)
    ex = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    _state['ex'] = ex
    return str(ex)
def busy():
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    return sub.is_rendering()
