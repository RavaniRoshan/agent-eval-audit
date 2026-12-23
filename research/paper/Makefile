PYTHON ?= python3
TECTONIC ?= tectonic
SVGDIR := ../figures
FIGDIR := figures

SVGS := $(wildcard $(SVGDIR)/*.svg)
PDFS := $(patsubst $(SVGDIR)/%.svg,$(FIGDIR)/%.pdf,$(SVGS))

.PHONY: all figures pdf clean

all: pdf

figures: $(PDFS)

$(FIGDIR)/%.pdf: $(SVGDIR)/%.svg
	mkdir -p $(FIGDIR)
	$(PYTHON) -c "import cairosvg; cairosvg.svg2pdf(url='$<', write_to='$@')"

pdf: figures
	$(TECTONIC) main.tex

clean:
	rm -f main.aux main.log main.out main.toc main.pdf
