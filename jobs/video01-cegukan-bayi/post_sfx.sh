#!/bin/bash
# post_sfx.sh - v2 finish: synthesised SFX mixed under the voice + "titian.lona" watermark on the final video (clean master unchanged)
cd "$(dirname "$0")"
export PY=python3 PROCS=2 FR=$PWD/frames1080 QA=$PWD/qa
. ./job.sh
python3 sfx.py
WATERMARK=watermark.png $PY captions.py video $FR mix_final.wav $OUT > logs/post_video_v2.log 2>&1 || { tail logs/post_video_v2.log; exit 1; }
tail -1 logs/post_video_v2.log
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,pix_fmt,color_space,nb_frames,sample_rate,channels:format=duration,size -of compact=p=0:nk=0 $OUT | tr '\n' ' '; echo
ffmpeg -hide_banner -nostats -i $OUT -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+I:|Peak:" | tr -s ' ' | tr '\n' ' '; echo
md5sum $OUT $CLEAN
$PY qa_final.py $OUT $QA/final $FR $CLEAN
echo "POST_SFX_DONE $(date -u +%H:%M:%S)"
