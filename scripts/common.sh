# Paths shared by the scripts. Source this file. Override any of them in the environment.
# RATTLE_SRC: the compiler's source tree (its `rattle/` folder), which holds the library and the logic.
# TOOLCHAIN: this folder's parent, which holds bin/, rlib/ and logic/.
TOOLCHAIN=${TOOLCHAIN:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}
RATTLE_SRC=${RATTLE_SRC:-$TOOLCHAIN/src/rattle}
RATTLE=${RATTLE:-$TOOLCHAIN/bin/rattle}
RLIB=${RLIB:-$TOOLCHAIN/rlib}
LOGIC=${LOGIC:-$TOOLCHAIN/logic}
THREADS=${THREADS:-$(nproc)}
LIBS=core,os,access,heap,global,alloc,std
ORDER=(core os access heap global alloc std)
# The arguments that name each library of a logic: --logic NAME=FOLDER, from a roots file.
logic_args() { local n f; while read -r n f; do echo "--logic"; echo "$n=$f"; done < "$1"; }
