#!/usr/bin/env python3

import sys
from re import sub

# Markers are LaTeX comments (percent sign and text). noweave may put them behind
# the end of a code chunk. (Program lines which contain a marker do not count.)
def marker (line, text):
  return line.split (r"\nwbegindocs{")[-1].split ("}")[-1].startswith ("%" + text)

deletemode = False
codemode = False
asmmode = False
breakmode = False
nosyntaxmode = False

output = []
chunkstart = None    # position of the header line of the current code chunk

# No page breaks after the header and the first line of a code chunk, before its
# last line, and before lines which only contain a closing brace: such single
# lines at the top or bottom of a page look ugly.
def keep_lines (first, last):
  code = [first]
  for i in range (first + 1, last + 1):       # ignore invisible index entries
    if output[i].strip () != "" and not output[i].startswith (r"\nwindexdefn"):
      code.append (i)
  for n in range (len (code) - 1):
    brace = sub (r"\\Orange|[{}\\;\s]", "", output[code[n+1]]) == ""
    if n < 2 or n == len (code) - 2 or brace:
      for i in range (code[n], code[n+1]):    # including empty lines in between
        output[i] = output[i] + r"\nwkeep{}"

sys.stdin.reconfigure (encoding="utf-8")
sys.stdout.reconfigure (encoding="utf-8")

for line in sys.stdin:
  line = line.rstrip ("\n")
  if line == "%nouse":
    deletemode = True

  if marker (line, "BEGIN ASM CHUNK"):
    asmmode = True
  
  if marker (line, "END ASM CHUNK"):
    asmmode = False

  if marker (line, "BEGIN NOSYNTAX"):
    nosyntaxmode = True
  
  if marker (line, "END NOSYNTAX"):
    nosyntaxmode = False

  if marker (line, "BREAK BEFORE DEFINES"):
    breakmode = True

  if "nwendcode" in line:
    codemode = False
    if chunkstart is not None:
      keep_lines (chunkstart, len (output) - 1)
      chunkstart = None

  if breakmode and "nwindexdefn" in line:
    line = sub (r"\\nwindexdefn", r"\\pagebreak\\nwindexdefn", line)
    breakmode = False

  # names in comments end in "_" if noweb shall not treat them as identifiers
  if codemode and not nosyntaxmode and "//" in line:
    code, comment = line.split ("//", 1)
    comment = sub (r"([a-zA-Z0-9])_(?![a-zA-Z0-9_])", r"\1", comment)
    line = code + "//" + comment

  if not nosyntaxmode:

    if codemode == True:
      if asmmode == False:
        # highlight C comments
        line = sub (r"(//.*)$", r"\\Green{\\emph{\1}}", line)
        line = sub (r"/\*", r"\\Green{\\emph{/*", line)
        line = sub (r"\*/", r"*/}}", line)
      else:
        # highlight ASM comments
        line = sub (r"(;.*)$", r"\\Green{\\emph{\1}}", line)
      line = sub (r"\(", r"\\Lightblue{(}", line)
      line = sub (r"\)", r"\\Lightblue{)}", line)
      line = sub (r"\[", r"\\Red{[}", line)
      line = sub (r"\]", r"\\Red{]}", line)
      line = sub (r"!", r"\\Red{!}", line)
      line = sub (r"\\\{", r"\\Orange{\\{}", line)
      line = sub (r"\\\}", r"\\Orange{\\}}", line)
      for keyword in (r"#define", r"#include"):
        line = sub (keyword, r"\\emph{"+keyword+r"}", line)
      # for typ in (r"for ", r"if ", r"else ", r"void ", r"uint ", r"int ", r"char ", r"word ", r"byte ", r"unsigned ", r"short "):
      #   line = sub (typ, r"\\textbf{"+typ+r"}", line)
  
  if "nwenddeflinemarkup" in line:
    codemode = True
    chunkstart = len (output)
      
  if deletemode and "nwidentuses" in line:
    line = sub (r"nwidentuses.*nwindexuse", r"nwindexuse", line)
    deletemode = False
  
  output.append (line)

for line in output:
  print (line)
