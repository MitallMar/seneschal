// Diagnostic for the author's Godot 4.8 Windows x64 build and the Vulkan driver.
// Queries dispatch availability only. Never calls any device extension command.
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include "gdextension_interface.h"
static GDExtensionInterfaceGetProcAddress api;
static void check(void*,GDExtensionInitializationLevel level) {
    if(level!=GDEXTENSION_INITIALIZATION_SCENE) return;
    auto str=reinterpret_cast<GDExtensionInterfaceStringNameNewWithLatin1Chars>(api("string_name_new_with_latin1_chars"));
    auto get=reinterpret_cast<GDExtensionInterfaceGlobalGetSingleton>(api("global_get_singleton"));
    auto bind=reinterpret_cast<GDExtensionInterfaceClassdbGetMethodBind>(api("classdb_get_method_bind"));
    auto call=reinterpret_cast<GDExtensionInterfaceObjectMethodBindPtrcall>(api("object_method_bind_ptrcall"));
    if(!str||!get||!bind||!call)return;
    void *rs=nullptr,*rd=nullptr,*name1=nullptr,*name2=nullptr;
    str(&rs,"RenderingServer",1);str(&rd,"RenderingDevice",1);
    str(&name1,"get_rendering_device",1);str(&name2,"get_driver_resource",1);
    auto server=get(&rs);
    auto getrd=bind(&rs,&name1,1405107940);
    auto getres=bind(&rd,&name2,501815484);
    if(!server||!getrd||!getres)return;
    GDExtensionObjectPtr device=nullptr;
    call(getrd,server,nullptr,&device);
    if(!device)return;
    uint64_t kind=0,rid=0,index=0,out=0;
    const void* values[]={&kind,&rid,&index};
    call(getres,device,values,&out);
    HMODULE loader=GetModuleHandleW(L"vulkan-1.dll");
    if(!loader||!out)return;
    using Query=FARPROC(WINAPI*)(void*,const char*);
    auto query=reinterpret_cast<Query>(GetProcAddress(loader,"vkGetDeviceProcAddr"));
    if(!query)return;
    auto has=[&](const char* n)->int {return query(reinterpret_cast<void*>(out),n)!=nullptr;};
    std::printf("YARD_GPU core=%d swapchain=%d convertNV=%d cmdNV=%d convertEXT=%d cmdEXT=%d\n",
        has("vkQueueSubmit"),has("vkQueuePresentKHR"),
        has("vkConvertCooperativeVectorMatrixNV"),has("vkCmdConvertCooperativeVectorMatrixNV"),
        has("vkConvertCooperativeVectorMatrixEXT"),has("vkCmdConvertCooperativeVectorMatrixEXT"));
    std::fflush(stdout);
}
static void finish(void*,GDExtensionInitializationLevel) {}
extern "C" __declspec(dllexport) GDExtensionBool yard_probe_init(GDExtensionInterfaceGetProcAddress get,GDExtensionClassLibraryPtr,GDExtensionInitialization* init){
    api=get;
    init->minimum_initialization_level=GDEXTENSION_INITIALIZATION_SCENE;
    init->userdata=nullptr;init->initialize=check;init->deinitialize=finish;
    return 1;
}
