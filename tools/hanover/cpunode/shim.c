// Vulkan driver shim: passes everything on to lavapipe (/opt/lavapipe), but reports the vendor and device numbers of SwiftShader, the only software driver Chrome gives WebGPU to. For headless pictures on a computer without a graphics chip; setup.sh builds it.
#include <dlfcn.h>
#include <string.h>
#include <stdint.h>
typedef void (*F)(void); typedef F (*GIPA)(void*, const char*);
static void *h; static GIPA g; static void (*p1)(void*, void*), (*p2)(void*, void*);
static void init(void){ if(!h){ h=dlopen("/opt/lavapipe/libvulkan_lvp.so",RTLD_NOW|RTLD_LOCAL); g=(GIPA)dlsym(h,"vk_icdGetInstanceProcAddr"); } }
/* VkPhysicalDeviceProperties: apiVersion, driverVersion, vendorID, deviceID, deviceType */
static void a(void*d,void*o){ p1(d,o); ((uint32_t*)o)[2]=0x1AE0; ((uint32_t*)o)[3]=0xC0DE; ((uint32_t*)o)[4]=4; }
static void b(void*d,void*o){ p2(d,o); ((uint32_t*)((char*)o+16))[2]=0x1AE0; ((uint32_t*)((char*)o+16))[3]=0xC0DE; ((uint32_t*)((char*)o+16))[4]=4; }
F vk_icdGetInstanceProcAddr(void*i,const char*n){ init(); F f=g(i,n); if(!f) return f;
 if(!strcmp(n,"vkGetPhysicalDeviceProperties")){ p1=(void*)f; return (F)a; }
 if(!strcmp(n,"vkGetPhysicalDeviceProperties2")||!strcmp(n,"vkGetPhysicalDeviceProperties2KHR")){ p2=(void*)f; return (F)b; } return f; }
F vk_icdGetPhysicalDeviceProcAddr(void*i,const char*n){ init(); static GIPA q; if(!q) q=(GIPA)dlsym(h,"vk_icdGetPhysicalDeviceProcAddr"); F f=q?q(i,n):0; if(!f) return f;
 if(!strcmp(n,"vkGetPhysicalDeviceProperties")||!strcmp(n,"vkGetPhysicalDeviceProperties2")||!strcmp(n,"vkGetPhysicalDeviceProperties2KHR")) return vk_icdGetInstanceProcAddr(i,n); return f; }
int vk_icdNegotiateLoaderICDInterfaceVersion(uint32_t*v){ init(); int(*q)(uint32_t*)=dlsym(h,"vk_icdNegotiateLoaderICDInterfaceVersion"); return q(v); }
