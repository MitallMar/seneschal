exec(open('scene.py',encoding='utf8').read())
assert Path(bpy.data.filepath)==base
assert hashlib.sha256(base.read_bytes()).hexdigest()=='22d7b40cd19cf644c30fe851bb41c7db84f578e2f9b1ea71226e9bbd3a91a9e2'
ref=np.load('check/ref.npz')
rng=np.random.default_rng(1226)
scales={'Chestnut':.67,'Pearl':.46,'Gold':.49,'Violet':.65,'Honey':.58}
def save(letter):
    if sys.argv[-1]!='all' and letter not in sys.argv[-1]:return
    file=wd/f'Anna_F6_12{letter}.blend'
    assert not file.exists()
    sc.render.filepath=f'//Anna_12{letter}_'
    sc['Hair study']='F6 | 12'+letter
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,copy=True)
    print('saved',file,flush=True)

for name,f in scales.items():
    o=sc.objects[name]
    a,r=read(o)
    assert np.array_equal(a,ref[name])
    o.data.attributes['radius'].data.foreach_set('value',(r*f).ravel())
    o.data.update_tag()
    o.update_tag()
save('A')
if sys.argv[-1]!='A':exec(open('locks.py',encoding='utf8').read())
