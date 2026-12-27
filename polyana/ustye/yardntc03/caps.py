"""Read the advertised Vulkan physical device features and cooperative-vector properties. Windows x64 only."""
from pathlib import Path
import ctypes as c,json,sys
U=c.c_uint32
P=c.c_void_p
S=c.Structure
class App(S):
    _fields_=[('sType',U),('next',P),('name',c.c_char_p),('version',U),('engine',c.c_char_p),('engine_version',U),('api',U)]
class Instance(S):
    _fields_=[('sType',U),('next',P),('flags',U),('app',c.POINTER(App)),('nl',U),('layers',P),('ne',U),('ext',P)]
class Base(S):
    _fields_=[('sType',U),('next',P),('data',U*1024)]
class Ext(S):
    _fields_=[('name',c.c_char*256),('rev',U)]
class Vector(S):
    _fields_=[('sType',U),('next',P),('stages',U),('f16',U),('f32',U),('maxcomp',U)]
class Combo(S):
    _fields_=[('sType',U),('next',P),('src',U),('input',U),('matrix',U),('bias',U),('result',U),('transpose',U)]
def addr(x):return c.cast(c.pointer(x),P)
def check(ret):
    if ret!=0:raise ValueError(ret)
vk=c.WinDLL('vulkan-1.dll')
vk.vkGetInstanceProcAddr.restype=P
vk.vkGetInstanceProcAddr.argtypes=[P,c.c_char_p]
app=App(0,None,b'YardNTC03',1,None,0,(1<<22)|(3<<12))
inst=P()
check(vk.vkCreateInstance(c.byref(Instance(1,None,0,c.pointer(app),0,None,0,None)),None,c.byref(inst)))
devices=[]
try:
    n=U(0)
    check(vk.vkEnumeratePhysicalDevices(inst,c.byref(n),None))
    gpus=(P*n.value)()
    check(vk.vkEnumeratePhysicalDevices(inst,c.byref(n),gpus))
    for handle in gpus:
        gpu=P(handle)
        props=Base(1000059001,None)
        vk.vkGetPhysicalDeviceProperties2(gpu,c.byref(props))
        name=c.string_at(c.addressof(props.data)+20,256).split(b'\0')[0].decode()
        cnt=U()
        check(vk.vkEnumerateDeviceExtensionProperties(gpu,None,c.byref(cnt),None))
        entries=(Ext*cnt.value)()
        check(vk.vkEnumerateDeviceExtensionProperties(gpu,None,c.byref(cnt),entries))
        rev=next((x.rev for x in entries if x.name==b'VK_NV_cooperative_vector'),None)
        row=dict(gpu=name,extension_revision=rev);devices.append(row)
        if rev:
            v=Vector(1000491001,None)
            props.next=addr(v);vk.vkGetPhysicalDeviceProperties2(gpu,c.byref(props))
            fc=Base(1000491000,None);features=Base(1000059000,addr(fc))
            vk.vkGetPhysicalDeviceFeatures2(gpu,c.byref(features))
            row.update(enabled_feature_available=bool(fc.data[0]),stages=hex(v.stages),fragment=bool(v.stages&16),compute=bool(v.stages&32),max_components=v.maxcomp)
            fn=vk.vkGetInstanceProcAddr(inst,b'vkGetPhysicalDeviceCooperativeVectorPropertiesNV')
            if fn:
                get=c.WINFUNCTYPE(c.c_int32,P,c.POINTER(U),c.POINTER(Combo))(fn)
                cnt=U()
                check(get(gpu,c.byref(cnt),None))
                combos=(Combo*cnt.value)()
                for x in combos:x.sType=1000491002
                check(get(gpu,c.byref(cnt),combos))
                row.update(configurations=cnt.value,fp8_e4m3=sum(x.matrix==1000491002 for x in combos))
finally:
    vk.vkDestroyInstance(inst,None)
if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(devices,indent=2),'utf8')
print(devices)
