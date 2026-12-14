#!/bin/sh
# Build the final report: Markdown -> self-contained HTML (figures embedded) -> PDF (headless Chrome).
# Run from the repo root:  sh report/build.sh
set -e
cd "$(dirname "$0")"
pandoc final_report.md -s --embed-resources --resource-path=.:.. --css style.css \
  --metadata title="Staffing the Ramp" --metadata pagetitle="Staffing the Ramp" \
  --variable title= -o final_report.html
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf="$PWD/Staffing_the_Ramp_final.pdf" \
  "file://$PWD/final_report.html" 2>/dev/null
echo "wrote report/Staffing_the_Ramp_final.pdf"
