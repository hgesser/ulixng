OUTPUT_FORMAT("binary")
SECTIONS {
  . = 0;

  /* execution starts at address 0:
     umain must be the first function */
  .text : {
    init.o(.text)
    *(.text .text.*)
    *(.rodata*)
    . = ALIGN(4096);
  }

  /* a flat binary has no header which could
     tell the size of the BSS section: make
     it a part of the initialized data */
  .data : {
    *(.data .data.*)
    *(COMMON)
    *(.bss .bss.*)
    . = ALIGN(4096);
  }
  end = .;

  /DISCARD/ : {
    *(.comment) *(.note*) *(.eh_frame*)
  }
}
