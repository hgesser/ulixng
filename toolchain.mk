# Compiler, assembler and linker settings shared by all makefiles.
#
# Ulix is a 32-bit x86 system. The first toolchain found in this list is used;
# force another one with, e.g.,  make CROSS=i686-elf-  or  make CC=... LD=...

CROSS_CANDIDATES = i686-elf- i586-elf- i386-elf- x86_64-elf- \
                   i686-linux-gnu- x86_64-linux-gnu-

ifndef CROSS
  CROSS := $(shell for p in $(CROSS_CANDIDATES); do \
             if command -v $${p}gcc >/dev/null 2>&1; then echo $$p; break; fi; done)
endif

# make predefines CC=cc and LD=ld: replace these, but respect the user's choice
ifeq ($(origin CC),default)
  CC := $(CROSS)gcc
endif
ifeq ($(origin LD),default)
  LD := $(CROSS)ld
endif
OBJDUMP ?= $(CROSS)objdump
ASM     ?= nasm
PYTHON  ?= python3

ASMFLAGS = -f elf32

# The compiler must create plain 32-bit code for a program without a runtime
# environment: no FPU/SSE registers (the kernel does not save them), no
# position-independent code, no stack protector, no calls to C library functions
OPTFLAGS = -O0 -g
ARCHFLAGS = -m32 -march=i686 -mgeneral-regs-only \
  -std=gnu99 -fgnu89-inline -ffreestanding -nostdlib -nostdinc -fno-builtin \
  -fno-stack-protector -fno-pic -fno-pie -fcf-protection=none \
  -fno-asynchronous-unwind-tables -fno-strict-aliasing -fwrapv \
  -fno-delete-null-pointer-checks -fno-tree-loop-distribute-patterns

# gcc 14 turned these into errors; older versions shall behave identically
WARNFLAGS = -Werror=implicit-function-declaration -Werror=implicit-int \
  -Werror=int-conversion -Werror=incompatible-pointer-types -Werror=return-type

COMPILE = $(CC) $(ARCHFLAGS) $(OPTFLAGS) $(WARNFLAGS) $(CFLAGS) -c

LDFLAGS := -m elf_i386 -static -z noexecstack --build-id=none \
  $(shell $(LD) --help 2>/dev/null | grep -q no-warn-rwx-segments && \
          echo --no-warn-rwx-segments)

.PHONY: check-toolchain
check-toolchain:
	@echo 'int x;' | $(CC) $(ARCHFLAGS) -x c -c -o check.tmp - || \
	  { echo "$(CC) cannot create 32-bit x86 code. Install an i686-elf or"; \
	    echo "x86_64-elf cross compiler (see README.md)."; exit 1; }
	@rm -f check.tmp
	@$(LD) -V | grep -q elf_i386 || \
	  { echo "$(LD) cannot create 32-bit x86 ELF files (see README.md)."; exit 1; }
