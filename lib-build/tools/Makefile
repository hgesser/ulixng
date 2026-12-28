OBJECTS = $(patsubst %.c, %, $(wildcard *.c))

all: $(OBJECTS) copy

include ../../toolchain.mk

%: %.c ../ulixlib.o ../ulixlib.h process.ld
	$(COMPILE) -o $@.o $<
	$(LD) $(LDFLAGS) -s -T process.ld -o $@ $@.o ../ulixlib.o
	$(OBJDUMP) -M intel -D $@ > $@.dump
	rm $@.o

clean:
	rm -f $(OBJECTS) *.dump

copy: $(OBJECTS)
	mkdir -p ../diskfiles/bin
	cp $(OBJECTS) ../diskfiles/bin/

.PHONY: all clean copy
