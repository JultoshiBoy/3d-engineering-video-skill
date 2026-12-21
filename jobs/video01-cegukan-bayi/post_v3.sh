#!/bin/bash
# post_v3.sh - finish for v3 (Gadis voice, scene v2): voice track, upscale, SFX + music from the scene's own event times,
# frame scan, final video (watermark + captions + mix), clean master, probe, loudness, QA sheets.
# usage: nohup bash post_v3.sh > logs/post_v3.log 2>&1 &
cd "$(dirname "$0")"
export PY=python3 PROCS=2 FR=$PWD/frames1080 QA=$PWD/qa
. ./job.sh
SRC=$PWD/frames720v3
bash vo_final.sh
rm -rf "$FR"; mkdir -p "$FR"
ffmpeg -y -loglevel error -framerate $FPS -i $SRC/f_%05d.png -vf scale=1080:1920:flags=lanczos -start_number 1 "$FR/f_%05d.png"
echo "UPSCALED $(ls "$FR" | wc -l) of $FRAMES frames"
python3 dump_events.py hiccup_video2.py sfx_events2.json | tail -1 && python3 sfx2.py
rm -f qa/scanv3_*; nice python3 scan720.py $SRC qa/scanv3 $FRAMES $PROCS > logs/scan_v3.log 2>&1 &
WATERMARK=watermark.png $PY captions.py video $FR mix_final.wav $OUT > logs/post_video_v3.log 2>&1 &
$PY captions.py clean $FR $CLEAN > logs/post_clean_v3.log 2>&1 &
wait
tail -1 logs/post_video_v3.log; tail -1 logs/post_clean_v3.log
for f in $OUT $CLEAN; do ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,pix_fmt,color_space,nb_frames,sample_rate,channels:format=duration,size -of compact=p=0:nk=0 $f | tr '\n' ' '; echo; done
ffmpeg -hide_banner -nostats -i $OUT -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+I:|Peak:" | tr -s ' ' | tr '\n' ' '; echo
md5sum $OUT $CLEAN
$PY qa_final.py $OUT $QA/final $FR $CLEAN
cat logs/scan_v3.log
echo "POST_V3_DONE $(date -u +%H:%M:%S)"
