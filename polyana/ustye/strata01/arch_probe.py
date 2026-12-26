"""Three concept sections for a single-level natural arch. No output files."""
import subprocess
def test(span,width,waist,curve):
    stations=[]
    for i in range(-8,9):
        t=i/8
        X=.5*t*span
        center=curve*(1-t*t)
        top=0.11*(1-t*t)
        thick=waist+(2.6-waist)*abs(t)**3
        w=0.5*width+1.15*(t*t)
        # Sculta loft axis is model Z. Rotate to real X, leaving the central deck flat across its width.
        points=[(-top,center-w),(-top+.10,center-w-.07),(.72*thick-top,center-.76*w),(thick-top,center-.15*w),(.77*thick-top,center+.74*w),(.15-top,center+w+.06),(-top,center+w)]
        stations.append('('+str(X)+',['+','.join('(%0.4f,%0.4f)'%(x,y) for x,y in points)+'])')
    src='ridge = loft(['+','.join(stations)+']) | rot(0,90,0) | flat()\n'
    cmd=['C:/Polyana/Tools/Sculta/0.5.1/sculta.exe','eval','--strict','--no-fs','-']
    got=subprocess.run(cmd,input=src, text=True,capture_output=True)
    got.check_returncode()
    assert 'WT=ok NM=0 B=0' in got.stdout, got.stdout
    print(span,width,waist,curve,got.stdout.splitlines()[1])
for args in [(6,1.8,.65,0),(10,1.4,.48,.8),(14,1.1,.38,-1.6)]:test(*args)
