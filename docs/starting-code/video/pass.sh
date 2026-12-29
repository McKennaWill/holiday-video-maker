#!/bin/bash
# One pass of a full render that ends by itself, for a cloud session that sleeps when nothing is running.
#   LIMIT=6000 bash pass.sh /full/path/to/workspace:60:Name_Of_Video [another ...]      (give full paths)
# Run it as a tracked background job and start it again until it prints ALL_DONE; finished pieces are kept.
T0=$(date +%s); LIMIT=${LIMIT:-6000}
for x in "$@"; do IFS=: read w p n <<< "$x"; cd "$w" || exit 1; export PIECES=$p NAME=$n WORK_DIR=$PWD
 [ -f "out/${n}_4K.sha256" ] && continue
 while [ "$(ls full/p??.mp4 2>/dev/null | wc -l)" != "$p" ]; do export BUDGET=$((LIMIT-$(date +%s)+T0))
  [ $BUDGET -gt 60 ] || { echo "PASS_OVER $n $(ls full/p??.mp4 2>/dev/null | wc -l) of $p"; exit 0; }
  r=$(bash full.sh 2>&1); echo "$(date -u +%H:%M) $n $r"; case "$r" in *CODE_CHANGED*|*WORKER_FAILED*|*ALREADY*|*NOT_ALL*) exit 1;; esac; done
 bash finish.sh || exit 1
done; echo ALL_DONE
