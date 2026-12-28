# creates ../ulix.pdf from ../ulix-book.nw; needs XeLaTeX (pdflatex cannot
# use the OpenType fonts), bibtex, makeindex, noweb and Python 3

TEX    = xelatex -8bit -interaction=nonstopmode -halt-on-error
RUNTEX = $(TEX) tmp > tmp.screen || { tail -n 30 tmp.screen; exit 1; }
PYTHON = python3
OUTPUT = ../ulix.pdf

all: $(OUTPUT)

$(OUTPUT): ../ulix-book.nw ulix-book.bib noweb.sty bchart.sty diss.ist \
           hge-is-alpha.bst grep-patterns filter-uses.py Makefile
	# preprocessing
	grep -v "REMOVE_DEBUGGING_CODE" ../ulix-book.nw > tmp.nw
	nodefs -auto cee tmp.nw | sort -u > noweb.defs
	grep -v -f grep-patterns noweb.defs > noweb.filtered.defs
	noweave -indexfrom noweb.filtered.defs -delay tmp.nw > tmp.tex.in
	$(PYTHON) filter-uses.py < tmp.tex.in > tmp.tex.filtered
	sed -e "s/SCRIPTBUILDDATE/`LC_ALL=C date`/" \
	    -e 's/<=/≤/g' -e 's/>=/≥/g' \
	    -e 's/<<module\.\([ch]\)>≥/<<module.\1>>=/' \
	    tmp.tex.filtered > tmp.tex

	# processing: table of contents, bibliography and index need several runs
	$(RUNTEX)
	bibtex tmp
	makeindex -s diss.ist tmp.idx
	noindex tmp
	$(RUNTEX)
	$(RUNTEX)
	# repeat until the page references are stable (at most four times)
	for i in 1 2 3 4; do \
	  grep -q 'Rerun to get cross' tmp.log || break; \
	  $(RUNTEX); \
	done
	mv tmp.pdf $(OUTPUT)

clean:
	rm -f ./tmp.* noweb.defs noweb.filtered.defs

.PHONY: all clean
