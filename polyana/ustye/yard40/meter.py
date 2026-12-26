"""Launch a release Godot quarter once per configuration. Read local Windows PDH and NVML via documented counters."""
import ctypes as c,json,subprocess,sys,time,itertools,statistics,struct
from pathlib import Path
from ctypes import wintypes as W
H=c.c_void_p
I=c.c_uint32
class Value(c.Structure):
    _fields_=[('status',I),('value',c.c_double)]
class Item(c.Structure):
    _fields_=[('name',c.c_wchar_p),('v',Value)]
class Mem(c.Structure):
    _fields_=[('total',c.c_uint64),('free',c.c_uint64),('used',c.c_uint64)]
PD=c.WinDLL('pdh.dll')
NV=c.WinDLL('nvml.dll')
def init():
    assert NV.nvmlInit_v2()==0
    device=H()
    assert NV.nvmlDeviceGetHandleByIndex_v2(0,c.byref(device))==0
    return device
def readnv(device):
    util=(I*2)();t=I();freq=I();mem=Mem();power=I()
    assert NV.nvmlDeviceGetUtilizationRates(device,c.byref(util))==0
    NV.nvmlDeviceGetTemperature(device,0,c.byref(t))
    NV.nvmlDeviceGetClockInfo(device,0,c.byref(freq))
    NV.nvmlDeviceGetPowerUsage(device,c.byref(power))
    assert NV.nvmlDeviceGetMemoryInfo(device,c.byref(mem))==0
    return [mem.used,util[0],t.value,freq.value,power.value*.001]
def pdh():
    q=H();counter=H()
    assert PD.PdhOpenQueryW(None,0,c.byref(q))==0
    assert PD.PdhAddEnglishCounterW(q,'\\GPU Process Memory(*)\\Dedicated Usage',0,c.byref(counter))==0
    return q,counter
def dedicated(q,counter,pid):
    if PD.PdhCollectQueryData(q)!=0:return {}
    size=I();n=I()
    PD.PdhGetFormattedCounterArrayW(counter,0x8200,c.byref(size),c.byref(n),None)
    if not size.value:return {}
    data=c.create_string_buffer(size.value)
    if PD.PdhGetFormattedCounterArrayW(counter,0x8200,c.byref(size),c.byref(n),data)!=0:return {}
    arr=c.cast(data,c.POINTER(Item))
    return {arr[j].name:int(arr[j].v.value) for j in range(n.value) if arr[j].name.startswith('pid_'+str(pid)+'_') and arr[j].v.status in (0,1)}
def execute(root,label,profile,frames):
    out=root/'runs'/label
    out.mkdir(parents=False,exist_ok=False)
    initial=readnv(device)
    logfile=out/'godot.log'
    cmd=[str(root/'Quarter.exe'),'--audio-driver','Dummy','--log-file',str(logfile),'--resolution','1920x1080','--position','296,168','--rendering-method','forward_plus','--rendering-driver','vulkan','--disable-vsync','--max-fps','0','--','bench',profile,str(out),str(frames)]
    startup=subprocess.STARTUPINFO()
    startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=0
    proc=subprocess.Popen(cmd,cwd=root,startupinfo=startup)
    q,counter=pdh()
    readings=[]
    try:
        until=time.monotonic()+120
        while proc.poll() is None:
            now=time.time()
            data=dedicated(q,counter,proc.pid)
            readings.append([now,max(data.values(),default=0),*readnv(device),data])
            if time.monotonic()>until:
                raise TimeoutError('Process still open '+str(proc.pid))
            time.sleep(.28)
    finally:
        PD.PdhCloseQuery(q)
        (out/'os.json').write_text(json.dumps({'pid':proc.pid,'start':initial,'data':readings},indent=1))
    log=logfile.read_text('utf8')
    assert proc.returncode==0 and 'YARD40_OK' in log and 'ERROR:' not in log and 'WARNING:' not in log, log[-750:]
    a=json.loads((out/'info.json').read_text('utf8'))
    assert a['pid']==proc.pid and a['profile']==profile and a['resolution']==[1920,1080] and a['vsync']==0 and a['centers']==40 and a['size_3d']==1 and a['fps_cap']==0
    samples=[r for r in readings if any(x<r[0]<y for x,y in a['ranges'])]
    z=[r[1] for r in samples if r[1]]
    vals=list(struct.iter_unpack('<10d',(out/'frames.bin').read_bytes()))
    assert len(vals)==3*frames and all(v[2]>0 and v[3]>0 for v in vals)
    fps=[round(1e6/statistics.mean(v[2] for v in vals if v[0]==k),1) for k in range(3)]
    print(label,'fps',fps,'Godot MiB',round(statistics.median(r[0] for r in a['memory'])/1048576,1),'Windows',round(statistics.median(z)/1048576,1) if z else None,'samples',len(z),'MHz',statistics.median(r[5] for r in samples),'GPU %',statistics.median(r[3] for r in samples),flush=True)
    time.sleep(.32)
if __name__=='__main__':
    root=Path(sys.argv[1]);batch=sys.argv[2];frames=int(sys.argv[3])
    device=init()
    orders=[('raw','bc','hq'),('hq','bc','raw'),('bc','hq','raw'),('raw','hq','bc'),('hq','raw','bc'),('bc','raw','hq')]
    try:
        for i,order in enumerate(orders if batch=='final' else [tuple(sys.argv[4:])],1):
            for j,profile in enumerate(order,1):
                execute(root,f'{batch}_{i}_{j}_{profile}',profile,frames)
    finally:NV.nvmlShutdown()
