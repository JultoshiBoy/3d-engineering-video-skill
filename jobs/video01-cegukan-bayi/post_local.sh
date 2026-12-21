#!/bin/bash
# post_local.sh - local stand-in for the GPU-box finish (no Higgsfield): voice track, upscale 720x1280 frames to 1080x1920,
# then the kit's own finish.sh (frame scan, captions + encode, clean master, probe, loudness, QA sheets, colour check).
# usage: nohup bash post_local.sh > logs/post_local.log 2>&1 &
cd "$(dirname "$0")"
export PY=python3 PROCS=2 FR=$PWD/frames1080 QA=$PWD/qa
. ./job.sh
bash vo_final.sh
mkdir -p "$FR"
ffmpeg -y -loglevel error -framerate $FPS -i frames720/f_%05d.png -vf scale=1080:1920:flags=lanczos -start_number 1 "$FR/f_%05d.png"
echo "UPSCALED $(ls "$FR" | wc -l) frames"
bash finish.sh
