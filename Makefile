all: tools bin

pdf: ulix-book.nw
	$(MAKE) -C tex-build

bin: ulix-book.nw
	$(MAKE) -C bin-build

run runs emulate nolog vm-disks:
	$(MAKE) -C bin-build $@

tools: ulix-book.nw
	$(MAKE) -C lib-build

clean:
	$(MAKE) -C lib-build clean
	$(MAKE) -C bin-build clean
	$(MAKE) -C tex-build clean

# create a new root disk (deletes all changes made from inside Ulix)
mkfs:
	$(MAKE) -C lib-build clean-image

.PHONY: all pdf bin run runs emulate nolog vm-disks tools clean mkfs
