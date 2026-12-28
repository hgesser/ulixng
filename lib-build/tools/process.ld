OUTPUT_FORMAT("elf32-i386")
ENTRY(main)

/* one segment for code and data */
PHDRS { all PT_LOAD FLAGS(7); }

SECTIONS {
  . = 0;

  .text : {
    *(.text .text.*)
    *(.rodata*)
    . = ALIGN(4096);
  } :all

  .data : {
    *(.data .data.*)
    . = ALIGN(4096);
  } :all

  .bss : {
    *(COMMON)
    *(.bss .bss.*)
    . = ALIGN(4096);
  } :all
  end = .;

  /DISCARD/ : {
    *(.comment) *(.note*) *(.eh_frame*)
  }
}
