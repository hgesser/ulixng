all: build

include ../toolchain.mk

BOOT_IMG=ulixboot.img
HDA_IMG=minixdata.img
HDB_IMG=bigdisk.img
FD1_IMG=minixdata-old.img

TEXSRC_FILE=../ulix-book.nw
TEXSRC_MODULE_FILE=../module.nw

# --- qemu: use hardware virtualization if possible, otherwise emulate
QEMU ?= $(shell command -v qemu-system-x86_64 || command -v qemu-system-i386)
ifeq ($(shell uname -s),Darwin)
  ACCEL ?= -accel hvf -accel tcg
else
  ACCEL ?= -accel kvm -accel tcg
endif

QEMU_OPTIONS=-m 64 -rtc base=localtime -boot a \
  -drive if=floppy,index=0,format=raw,file=$(BOOT_IMG) \
  -drive if=floppy,index=1,format=raw,file=$(FD1_IMG) \
  -drive if=ide,index=0,format=raw,file=$(HDA_IMG) \
  -drive if=ide,index=1,format=raw,file=$(HDB_IMG)

build: check-toolchain extract parse asm compile linking objdump mtools

# module.c and module.h are only extracted if there is a module.nw file
extract:
	notangle -L -Rulix.c $(TEXSRC_FILE) > ulix.c.pre; true
	notangle -Rstart.asm $(TEXSRC_FILE) > start.asm
	notangle -Rulix.ld $(TEXSRC_FILE) > ulix.ld
	if [ -f $(TEXSRC_MODULE_FILE) ]; then \
	  notangle -L -Rmodule.c $(TEXSRC_MODULE_FILE) > module.c.pre && \
	  notangle -L -Rmodule.h $(TEXSRC_MODULE_FILE) > module.h; fi

parse: extract
	sed -e 's/^#line .*/\/\/ old line comment removed/' \
	    -e "s/SCRIPTBUILDDATE/`LC_ALL=C date`/" ulix.c.pre > ulix.c.tmp
	$(PYTHON) assembler-parser.py ulix.c.tmp ulix.c
	rm ulix.c.tmp
	$(PYTHON) assembler-parser.py module.c.pre module.c

asm: extract
	$(ASM) $(ASMFLAGS) -o start.o start.asm

compile: parse
	$(COMPILE) -o module.o module.c
	$(COMPILE) -o ulix.o -aux-info ulix.aux ulix.c

linking: asm compile
	$(LD) $(LDFLAGS) -T ulix.ld -o ulix.bin start.o module.o ulix.o

mtools: linking
	mcopy -o -i $(BOOT_IMG) ulix.bin ::

objdump: linking
	$(OBJDUMP) -M intel -D ulix.bin > ulix.dump
	grep -e '^[^ ]* <' ulix.dump | sed -e 's/<//' -e 's/>://' > ulix.sym

clean:
	rm -f ./*.o ./ulix.c ./ulix.c.pre ./module.c ./ulix.bin ./ulix.aux
	rm -f ./ulix.dump ./start.asm ./ulix.ld ./ulix.sym

run:
	$(QEMU) $(ACCEL) $(QEMU_OPTIONS) -d cpu_reset $(DEBUGGER) -serial mon:stdio | \
	  tee ulix.output

runs nolog:
	$(QEMU) $(ACCEL) $(QEMU_OPTIONS)

# pure emulation, never uses the virtualization functions of the CPU;
# gdb can connect to port 1234 (not available with every kind of virtualization)
emulate:
	$(MAKE) run ACCEL="-accel tcg" DEBUGGER=-s

# disk images for other virtualization programs: VirtualBox (vdi), VMware (vmdk)
vm-disks:
	for disk in $(HDA_IMG) $(HDB_IMG); do for format in vdi vmdk; do \
	  qemu-img convert -f raw -O $$format $$disk $${disk%.img}.$$format || exit 1; \
	done; done

.PHONY: all build extract parse asm compile linking mtools objdump clean \
  run runs nolog emulate vm-disks
