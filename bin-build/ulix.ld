OUTPUT_FORMAT("elf32-i386")
ENTRY(start)
phys = 0x00100000;
virt = 0xC0000000;
SECTIONS {
  . = phys;
  
  .setup : AT(phys)       { *(.setup) }

  . += virt;

  .text : AT(code - virt) { code = .;
                            *(.text .text.*)
                            *(.rodata*)
                            . = ALIGN(4096); }

  .data : AT(data - virt) { data = .;
                            *(.data .data.*)
                            . = ALIGN(4096); }

  .bss  : AT(bss - virt)  { bss = .;
                            *(COMMON)
                            *(.bss .bss.*)
                            . = ALIGN(4096); }
  end = .;

  /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) } }

ASSERT (end - virt <= 0x3FF000, "kernel does not fit into the first 4 MByte")
