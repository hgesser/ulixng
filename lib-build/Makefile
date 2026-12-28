all: build

include ../toolchain.mk

NOWEBFILE=../ulix-book.nw
ROOTDISK=../bin-build/minixdata.img
MINIXFS=$(PYTHON) minixfs.py

build: check-toolchain extract compile image

extract:
	notangle -L -Rulixlib.c $(NOWEBFILE) | \
	  sed 's/^#line .*/\/\/ old line comment removed/' > ulixlib.c
	notangle -L -Rulixlib.h $(NOWEBFILE) | \
	  sed 's/^#line .*/\/\/ old line comment removed/' > ulixlib.h

compile: extract
	$(COMPILE) -o ulixlib.o ulixlib.c
	$(COMPILE) -o init.o init.c
	# link it with linker script "process.ld"
	$(LD) $(LDFLAGS) -s -T process.ld -o init init.o ulixlib.o
	$(MAKE) -C tools

# copy init and the contents of diskfiles/ to the root disk
image: compile
	$(MINIXFS) $(ROOTDISK) put init /init
	$(MINIXFS) $(ROOTDISK) sync diskfiles

# same, but start with an empty filesystem
clean-image: extract compile
	$(MINIXFS) $(ROOTDISK) mkfs 1440
	$(MINIXFS) $(ROOTDISK) mkdir /dev /mnt /root /tmp
	$(MINIXFS) $(ROOTDISK) put init /init
	$(MINIXFS) $(ROOTDISK) sync diskfiles

clean:
	rm -f ./*.o ./init
	$(MAKE) -C tools clean

.PHONY: all build extract compile image clean-image clean
