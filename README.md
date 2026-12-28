# Ulix-NG: Ulix for current tools and virtual machines

This is a fork of [Ulix](https://github.com/hgesser/ulix). The original version had to be compiled with gcc 4.4 and only ran in old qemu versions. This version (0.14)

* can be built with current versions of gcc, binutils, nasm and Python 3,
* boots in current versions of qemu,
* also runs in virtual machines (hardware virtualization instead of emulation).

See [CHANGES-NG.md](CHANGES-NG.md) for the bugs that were found and fixed.

## Building

You need GNU make, nasm, noweb, mtools, Python 3, qemu, and a gcc with binutils that can create 32-bit x86 code:

* **Linux (x86, Debian/Ubuntu):** `apt install build-essential nasm noweb mtools python3 qemu-system-x86` (the native compiler is sufficient)
* **macOS (Homebrew):** `brew install x86_64-elf-gcc nasm noweb mtools qemu`

`toolchain.mk` finds the compiler; choose another one with e.g. `make CROSS=i686-elf-`.

    make            # library, applications and kernel; updates the disk images
    make run        # start Ulix: virtualized (KVM / Hypervisor.framework) if possible, else emulated
    make emulate    # always emulate the CPU
    make mkfs       # create a new, clean root disk
    make pdf        # typeset the book (ulix.pdf)

Two users are logged in automatically: esser on the first console, root on the second one ([Alt-2]). [Ctrl-L] switches between the German and English keyboard layout.

## The book as PDF

`make pdf` creates `ulix.pdf` from `ulix-book.nw` (this takes a few minutes). You need XeLaTeX, not pdflatex, because the book uses OpenType fonts:

* **Linux (Debian/Ubuntu):** `apt install texlive-xetex texlive-latex-extra texlive-fonts-extra texlive-lang-german texlive-bibtex-extra`
* **macOS:** MacTeX or a full TeX Live installation

The repository contains both editions of the book:

* [ulix-book-v2.pdf](ulix-book-v2.pdf): second edition (12/2026, Ulix 0.14)
* [old/ulix-book-v1.pdf](old/ulix-book-v1.pdf): first edition (09/2015, Ulix 0.13), without the changes of Ulix-NG

`make pdf` does not change these files. To update the PDF of the second edition, copy the new `ulix.pdf` to `ulix-book-v2.pdf`.

## Other virtual machines

`make vm-disks` converts the hard disk images for VirtualBox (`.vdi`) and VMware (`.vmdk`). The virtual machine needs

* BIOS mode (no EFI), one CPU, 64 MByte RAM,
* an IDE controller (PIIX3/PIIX4) with `minixdata` as primary master and `bigdisk` as primary slave,
* a floppy controller with `ulixboot.img` as first and `minixdata-old.img` as second drive; boot from floppy.

An example for VirtualBox (start it in `bin-build/`):

    VBoxManage createvm --name Ulix --ostype Other --register
    VBoxManage modifyvm Ulix --memory 64 --boot1 floppy --rtcuseutc off
    VBoxManage storagectl Ulix --name IDE --add ide --controller PIIX4
    VBoxManage storagectl Ulix --name Floppy --add floppy
    VBoxManage storageattach Ulix --storagectl IDE --port 0 --device 0 --type hdd --medium minixdata.vdi
    VBoxManage storageattach Ulix --storagectl IDE --port 0 --device 1 --type hdd --medium bigdisk.vdi
    VBoxManage storageattach Ulix --storagectl Floppy --port 0 --device 0 --type fdd --medium ulixboot.img
    VBoxManage storageattach Ulix --storagectl Floppy --port 0 --device 1 --type fdd --medium minixdata-old.img

# Ulix, the Literate Unix
Ulix (Literate Unix) is a Unix-like operating system that was developed at University of Erlangen-Nuremberg. We used Donald E. Knuth's concept of Literate Programming for the implementation and documentation. The intention was to create a fully working system which can be used in operating system courses to show students how OS concepts (such as paging and scheduling) can be implemented. Literate programs are very accessible because they can be read like a book; the order of presentation is not enforced by program logic or compiler restrictions, but instead is guided by the implementer's creative process.

Ulix was written in C and Assembler for the Intel x86 architecture; for literate programming we used Norman Ramsey's noweb tool.

Ulix has already been used twice in operating system courses at TH Nürnberg (Nuremberg Institute of Technology); lecture slides and videos in German language are online (see below).

Your options are ...
* [Ulix Development Blog](http://hgesser.de/ulix/)
* Ulix Source Code (released under the GPL, version 3, on this GitHub page)
* The [Wiki](https://github.com/hgesser/ulix/wiki) (here on GitHub)
* [The Ulix Book](ulix-book-v2.pdf) (Hans-Georg Eßer and Felix Freiling: The Design and Implementation of the Ulix Operating System, second edition, 746 pages, December 2026); [first edition](old/ulix-book-v1.pdf) (708 pages, September 2015)
* [Development VM](https://www.dropbox.com/s/3x3iwzvygecivf6/Ulix-0.13-Debian.ova?dl=1) (OVA format, tested with VirtualBox, Debian-based, 1 GByte, expands to ca. 3 GByte)
* the full list of publications about Ulix (on the [http://ulixos.org/](http://ulixos.org/) page)
* lecture notes of Ulix-based courses (on the [http://ulixos.org/](http://ulixos.org/) page) 

Note: ulix-book.nw is the literate document.
