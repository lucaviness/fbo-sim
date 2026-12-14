#!/bin/sh
# Build the final report PDF: Markdown -> LaTeX (pandoc) -> PDF (XeLaTeX).
# Run from anywhere:  sh report/build.sh   ->  report/Staffing_the_Ramp_final.pdf
set -e
cd "$(dirname "$0")"
pandoc final_report.md --pdf-engine=xelatex --resource-path=.:.. \
  --shift-heading-level-by=-1 -H preamble.tex \
  -V documentclass=article -V fontsize=11pt -V geometry:margin=1in \
  -V mainfont="STIX Two Text" -V monofont="Menlo" -V monofontoptions="Scale=0.85" \
  -V mathfont="STIX Two Math" -V colorlinks=true -V linkcolor=black -V urlcolor=black \
  -o Staffing_the_Ramp_final.pdf
echo "wrote report/Staffing_the_Ramp_final.pdf"
