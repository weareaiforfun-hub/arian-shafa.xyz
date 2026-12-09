#!/bin/bash
# Stream every 1-gram shard of the chosen languages through ngfilter (nothing but the
# filtered rows is written to disk). Usage: fetch_filter.sh RAWDIR NGFILTER_BIN [langs...]
# RAWDIR must contain <lang>_urls.txt (shard URLs) and totalcounts-<lang>.txt.
set -u
RAW=$1; BIN=$2; shift 2
LANGS=${@:-eng ger fre spa ita rus heb chi_sim}
mkdir -p "$RAW/filtered"
one() {
  lang=$1; url=${2/http:/https:}; RAW=$3; BIN=$4
  name=$(basename "$url" .gz); out="$RAW/filtered/$lang-$name.tsv.gz"
  [ -s "$out.done" ] && return 0
  for try in 1 2 3; do
    set -o pipefail
    if curl -sS --fail --retry 3 "$url" | gzip -dc | "$BIN" "$RAW/totalcounts-$lang.txt" 0.2 | gzip -1 > "$out.part"; then
      mv "$out.part" "$out"; echo ok > "$out.done"; echo "$(date +%T) done $lang $name $(zcat "$out" | wc -l)"; return 0
    fi
    echo "$(date +%T) retry $try $lang $name" >&2; sleep 5
  done
  echo "$(date +%T) FAILED $lang $name" >&2; return 1
}
export -f one
for l in $LANGS; do sed "s|^|$l |" "$RAW/${l}_urls.txt"; done | \
  xargs -P 4 -L 1 bash -c 'one "$0" "$1" "'"$RAW"'" "'"$BIN"'"'
echo "$(date +%T) ALL FINISHED"
