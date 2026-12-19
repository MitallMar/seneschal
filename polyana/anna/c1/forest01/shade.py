"""Temporary light and identification passes on the component in Play only."""
source=(work.parent/"pearl.py").read_text(encoding="utf-8-sig").replace('path=work/"pearl"','path=work/"shade"')
source=source[:source.index('        for tag,flag')]+"""
        def snap(tag):
            yield from wait(35)
            cmd('shot -nosuffix filename='+(path/(tag+'.png')).as_posix())
            yield from wait(3)
        yield from snap("lit")
        for tag,name,value in [
            ('skyOff','r.HairStrands.SkyLighting',0),
            ('giOff','r.Lumen.DiffuseIndirect.Allow',0),
            ('integrate','r.HairStrands.SkyLighting.IntegrationType',1),
            ('scatter','r.HairStrands.SkyLighting.TransmissionDensityScale',1),
            ('envOff','r.HairStrands.SkyLighting.IntegrationType',0)]:
            old=u.SystemLibrary.get_console_variable_float_value(name)
            print('PEARL PASS',tag,name,old)
            cmd(name+' '+str(value))
            try:yield from snap(tag)
            finally:cmd(name+' '+str(old))
        pearl=hair.get_material(1)
        assert pearl.get_name()=='MI_Pearl'
        try:
            hair.set_material(1,hair.get_material(4))
            yield from snap('identify')
        finally:hair.set_material(1,pearl)
        yield from snap("again")
        print('SHADE DONE')
"""+source[source.index('    finally:\n        pc.set_view_target'):]
exec(source)
