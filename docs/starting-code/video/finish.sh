cd "${WORK_DIR:-$(cd "$(dirname "$0")" && pwd)}"; [ $(ls full/p??.mp4 | wc -l) = ${PIECES:-60} ] || { echo NOT_ALL; exit 1; }
for i in $(seq -f %02g 0 $((${PIECES:-60}-1))); do echo "file 'p$i.mp4'"; done > full/list.txt
O="out/${NAME:-Holiday_Video}_4K.mp4"
ffmpeg -v error -y -f concat -safe 0 -i full/list.txt -i assets/soundtrack_30min.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -movflags +faststart -metadata title="${NAME:-Holiday_Video}" "$O" || exit 1
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of csv=p=0 "$O"; ls -la "$O"; sha256sum "$O" | tee "${O%.mp4}.sha256"; echo FINISH_OK
