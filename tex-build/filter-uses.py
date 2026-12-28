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
      
  if deletemode and "nwidentuses" in line:
    line = sub (r"nwidentuses.*nwindexuse", r"nwindexuse", line)
    deletemode = False
  
  print (line)
