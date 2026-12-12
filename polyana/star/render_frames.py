import bpy
s = bpy.context.scene
s.render.image_settings.media_type = 'IMAGE'
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.cycles.samples = 24
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = 800, 600
s.render.resolution_percentage = 100
s.camera = bpy.data.objects['06  •  Ролик']
s.frame_start, s.frame_end = 1, 250
s.render.filepath = r'C:\Polyana\Blender\star\anim_frames\f'
bpy.ops.render.render(animation=True)
print('FRAMES DONE')
