#!/bin/sh
# Build ReBalanceOfSouls/pl033rw.dll without a Windows SDK (clang 18 + lld-link, as Claude does in its
# cloud workspace). The project's own toolchain works too:
#   zig cc -target x86_64-windows-gnu -O2 -shared -I../../../Files/Matchmaking pl033rw_plugin.c -o pl033rw.dll
set -e
cd "$(dirname "$0")"
HDR=${HDR:-../../../Files/Matchmaking}
cat > kernel32.def <<'DEF'
LIBRARY kernel32.dll
EXPORTS
VirtualProtect
FlushInstructionCache
GetCurrentProcess
GetModuleFileNameA
CreateFileA
ReadFile
GetFileSize
CloseHandle
VirtualAlloc
VirtualFree
GetCurrentThreadId
DEF
llvm-dlltool -m i386:x86-64 -d kernel32.def -l kernel32.lib
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -funwind-tables -fno-builtin -fms-extensions -fno-stack-protector \
      -mno-stack-arg-probe -DBROS_FREESTANDING -I"$HDR" -c pl033rw_plugin.c -o pl033rw.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /Brepro /out:pl033rw.dll pl033rw.obj kernel32.lib
rm -f pl033rw.obj pl033rw.lib kernel32.lib kernel32.def
sha256sum pl033rw.dll
