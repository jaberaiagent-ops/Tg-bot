cd /tmp/claude-0/s/838404106459/scratchpad/cut; P=../axil/v/bin/python; mkdir -p F
for k in 0 1 2 3; do $P cut.py F 1080 6 1 $((k*2)) 1364 8 > F$k.log 2>&1 & done; wait
i=0; mkdir -p FF; rm -f FF/*; for f in F/*.png; do ln -s ../$f FF/$(printf %04d $i).png; i=$((i+1)); done; echo frames $i
D=$(python3 -c "print(1435/60)")
ffmpeg -v error -y -framerate 30 -i FF/%04d.png -i s.wav -vf "tpad=stop_mode=clone:stop_duration=3" -t $D -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -c:a aac -b:a 224k -movflags +faststart cut-final.mp4; ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of csv cut-final.mp4
