#!/bin/bash
# Text of every page of the PEMC monthly market reports.
#   page_text.sh PDF_DIR OUT_DIR
# Pages with a text layer: pdftotext -layout. Scanned pages (fewer than 80 non-blank characters of text): OCR with
# tesseract at 200 dpi. Writes OUT_DIR/<report>/pNNN.txt and OUT_DIR/manifest.csv (report, page, method, characters).
set -euo pipefail
pdf_dir=$1; out=$2; mkdir -p "$out"

one_page() {  # report pdf page out
  local b=$1 f=$2 i=$3 o; o=$(printf "%s/%s/p%03d" "$4" "$1" "$3")
  pdftotext -layout -f "$i" -l "$i" "$f" "$o.txt" 2>/dev/null || : > "$o.txt"
  local method=text
  if [ "$(tr -d '[:space:]' < "$o.txt" | wc -c)" -lt 80 ]; then
    method=ocr
    pdftoppm -r 200 -gray -f "$i" -l "$i" -singlefile "$f" "$o" 2>/dev/null \
      && OMP_THREAD_LIMIT=1 tesseract "$o.pgm" "$o" --psm 6 >/dev/null 2>&1 || : > "$o.txt"
    rm -f "$o.pgm"
  fi
  echo "$b,$i,$method,$(wc -c < "$o.txt")" > "$o.meta"
}
export -f one_page

for f in "$pdf_dir"/*.pdf; do
  b=$(basename "$f" .pdf); mkdir -p "$out/$b"
  n=$(pdfinfo "$f" 2>/dev/null | awk '/^Pages/{print $2}')
  [ -z "$n" ] && { echo "$b,0,unreadable,0" > "$out/$b/p000.meta"; continue; }
  for ((i=1;i<=n;i++)); do echo "$b $f $i $out"; done
done | xargs -P "$(nproc)" -n 4 bash -c 'one_page "$@"' _

{ echo "report,page,method,characters"; cat "$out"/*/*.meta | sort -t, -k1,1 -k2,2n; } > "$out/manifest.csv"
rm -f "$out"/*/*.meta
echo "pages: $(($(wc -l < "$out/manifest.csv") - 1)), OCR: $(grep -c ',ocr,' "$out/manifest.csv" || true)"
