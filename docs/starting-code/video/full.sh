cd "${WORK_DIR:-$(cd "$(dirname "$0")" && pwd)}"; [ $(pgrep -fc "^python3 render_full.py") = 0 ] || { echo ALREADY_RUNNING; exit 1; }
mkdir -p full out
[ -f full/code.sha256 ] || find *.py plates.npz hvnew.npz art cut fonts photos $(ls qr.json 2>/dev/null) -type f ! -path '*__pycache__*' -print0 | sort -z | xargs -0 sha256sum > full/code.sha256
sha256sum -c --quiet full/code.sha256 || { echo CODE_CHANGED; exit 1; }
rm -f full/*.lock full/tmp*.mp4; P=; BAD=; for k in 0 1 2 3; do python3 render_full.py $k 4 >> full/log.txt 2>&1 & P="$P $!"; done; for p in $P; do wait $p || { BAD=1; echo WORKER_FAILED, see full/log.txt; }; done
n=$(ls full/p??.mp4 | wc -l); echo pieces $n; [ -z "$BAD" ] && [ $n = ${PIECES:-60} ] && echo FULL_OK
