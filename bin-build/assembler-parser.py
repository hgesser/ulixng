#!/usr/bin/env python3

"""
This Parser replaces code of the following form:
    asm {
      starta: mov eax, 0x1001   // comment
      mov ebx, 'A'              // more comment
      int 0x80
    }

with code that looks like this:
    asm volatile (".intel_syntax noprefix; \\
      starta: mov eax, 0x1001; \\
      mov ebx, 'A'; \\
      int 0x80; \\
      .att_syntax; " : : : "eax", ..., "memory", "cc");

It also understands  asm volatile { ... }.

What it cannot cope with is variable / register usage. The compiler is told
that the code may have changed all registers and the memory.

Note that it does not change the number or position of code lines.
"""

import re
import sys

START = re.compile(r"^( *)asm( volatile)? *\{")
END = ('.att_syntax; " : : : "eax", "ebx", "ecx", "edx", "esi", "edi", '
       '"memory", "cc");')


def transform(lines):
    in_assembler = False
    for line in lines:
        line = line.rstrip("\n")
        if in_assembler:
            if "}" in line:                     # reached the end
                blanks = len(line) - len(line.lstrip(" "))
                line = (blanks + 2) * " " + END
                in_assembler = False
            else:                               # remove comment, quote "%"
                line = line.split("//")[0].rstrip().replace("%", "%%") + "; \\"
        else:
            match = START.match(line)
            if match:
                line = match.group(1) + 'asm volatile (".intel_syntax noprefix; \\'
                in_assembler = True
        yield line + "\n"


if len(sys.argv) != 3:
    sys.exit("Error: give input and output filenames")

# latin-1 maps every byte to one character, so any encoding survives unchanged
with open(sys.argv[1], encoding="latin-1", newline="\n") as infile:
    result = list(transform(infile))
with open(sys.argv[2], "w", encoding="latin-1", newline="\n") as outfile:
    outfile.writelines(result)
