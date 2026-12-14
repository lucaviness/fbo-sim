#!/bin/sh
# Build the final report PDF: Markdown -> LaTeX (pandoc) -> PDF (XeLaTeX).
# Run from anywhere:  sh report/build.sh   ->  report/Staffing_the_Ramp_final.pdf
set -e
cd "$(dirname "$0")"
pandoc final_report.md --pdf-engine=xelatex --resource-path=.:.. \
  --shift-heading-level-by=-1 -H preamble.tex --lua-filter keep_tables.lua \
  -V documentclass=article -V fontsize=11pt -V geometry:margin=1in \
  -V mainfont=LibertinusSerif -V mainfontoptions="Extension=.otf,UprightFont=*-Regular,BoldFont=*-Bold,ItalicFont=*-Italic,BoldItalicFont=*-BoldItalic" \
  -V monofont="Menlo" -V monofontoptions="Scale=0.82" \
  -V mathfont=LibertinusMath-Regular.otf -V colorlinks=true -V linkcolor=black -V urlcolor=black \
  -o Staffing_the_Ramp_final.pdf
echo "wrote report/Staffing_the_Ramp_final.pdf"
