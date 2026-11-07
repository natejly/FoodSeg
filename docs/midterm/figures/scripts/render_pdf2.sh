#!/bin/bash
# usage: render_pdf.sh in1.md [in2.md ...] out.pdf   (images resolved relative to /Users/natejly/Desktop/Thesis/docs/midterm)
set -e
out="${@: -1}"; args=("${@:1:$#-1}")
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
tmp=$(mktemp -d); css="$tmp/s.css"
cat > "$css" <<'C'
body{font:11pt/1.45 -apple-system,Helvetica,Arial,sans-serif;max-width:none;margin:0;color:#111}
h1,h2,h3{break-after:avoid;line-height:1.2} h1{font-size:20pt;border-bottom:1px solid #ccc;padding-bottom:4px} h2{font-size:15pt;margin-top:1.4em} h3{font-size:12.5pt}
img{max-width:100%;height:auto;display:block;margin:6px auto}
figure,p:has(>img){break-inside:avoid;margin:8px 0} figcaption{font-size:9.5pt;color:#444;text-align:center}
table{border-collapse:collapse;width:100%;font-size:8pt;margin:8px 0;break-inside:avoid;table-layout:fixed} td,th{overflow-wrap:anywhere;padding:2px 3px!important} th,td{border:1px solid #bbb;padding:3px 6px;text-align:left;vertical-align:top} th{background:#eee}
code{font:9pt Menlo,monospace;background:#f3f3f3;padding:0 2px} pre{background:#f3f3f3;padding:6px;white-space:pre-wrap;font-size:8.5pt;break-inside:avoid}
blockquote{border-left:3px solid #ccc;margin-left:0;padding-left:10px;color:#444}
#title-block-header{display:none}
h1:not(.title){break-before:page}
p:has(>img+img){display:flex;gap:8px;break-after:avoid}
p:has(>img+img) img{width:49%;min-width:0}
@page{size:Letter;margin:0.7in}
C
for f in "${args[@]}"; do cat "$f"; printf '\n\n'; done > "$tmp/all.md"
/opt/homebrew/bin/pandoc "$tmp/all.md" -f gfm -t html5 -s --metadata title=" " -H <(echo "<style>$(cat $css)</style>") --resource-path=/Users/natejly/Desktop/Thesis/docs/midterm -o "$tmp/o.html" --embed-resources 2>/dev/null || /opt/homebrew/bin/pandoc "$tmp/all.md" -f gfm -t html5 -s --metadata pagetitle=report -H <(echo "<style>$(cat $css)</style>") --resource-path=/Users/natejly/Desktop/Thesis/docs/midterm --self-contained -o "$tmp/o.html"
"$CHROME" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$out" "file://$tmp/o.html" 2>/dev/null
echo "wrote $out"
