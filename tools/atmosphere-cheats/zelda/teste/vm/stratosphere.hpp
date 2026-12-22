#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <cstdio>
#include <cstdarg>
#include <memory>
#include <type_traits>
#include <algorithm>
typedef uint8_t u8;typedef uint16_t u16;typedef uint32_t u32;typedef uint64_t u64;typedef int8_t s8;typedef int16_t s16;typedef int32_t s32;typedef int64_t s64;
typedef u32 Result;
#define R_DISCARD(x) ((void)(x))
#define R_FAILED(x) ((x)!=0)
#define R_ABORT_UNLESS(x) do{if(x)__builtin_trap();}while(0)
inline unsigned ResultVirtualMachineInvalidConditionDepth(){return 1;}
#define AMS_UNUSED(...) ((void)0)
template<class F> struct SE{F f;~SE(){f();}};struct SEt{template<class F>SE<F> operator+(F f){return{f};}};
#define CC2(a,b) a##b
#define CC(a,b) CC2(a,b)
#define ON_SCOPE_EXIT auto CC(se,__LINE__)=SEt{}+[&]()
#define AMS_ABORT_UNLESS(...) ((void)0)
namespace ams{
namespace os{typedef u32 NativeHandle;struct ProcessId{u64 value;};}
namespace ncm{struct ProgramId{u64 value;};}
namespace sf{struct LargeData{};struct PrefersMapAliasTransferMode{};}
namespace svc{struct MemoryInfo{};}
namespace util{template<class T>struct is_pod{static constexpr bool value=true;};inline int SNPrintf(char*d,size_t n,const char*f,...){va_list v;va_start(v,f);int r=vsnprintf(d,n,f,v);va_end(v);return r;}}
namespace fs{struct FileHandle{};constexpr size_t EntryNameLengthMax=300;enum{OpenMode_Write=1,OpenMode_AllowAppend=2};struct WriteOption{static constexpr int Flush=1;};inline Result EnsureDirectory(const char*){return 1;}inline Result OpenFile(FileHandle*,const char*,int){return 1;}inline void CloseFile(FileHandle){}inline Result GetFileSize(s64*,FileHandle){return 1;}inline Result WriteFile(FileHandle,s64,const void*,size_t,int){return 1;}}
namespace hid{extern u64 g_keys;inline Result GetKeysHeld(u64*k){*k=g_keys;return 0;}}
}
#include "dmnt_cheat_types.hpp"
