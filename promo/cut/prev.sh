cd /tmp/claude-0/s/838404106459/scratchpad/cut; P=../axil/v/bin/python; rm -rf w ww; mkdir w ww
for k in 0 1 2 3; do ($P cut.py w 360 4 1 $((k*2)) 960 8 > w$k.log 2>&1; $P cut.py w 360 4 1 $((960+k*4)) 2500 16 > x$k.log 2>&1) & done; wait
grep -hE "Error|line [0-9]" w?.log x?.log; i=0
for f in $(seq 0 2 2498); do g=$f; [ $f -ge 960 ] && g=$((f/4*4)); ln -s ../w/$(printf %04d $g).png ww/$(printf %04d $i).png; i=$((i+1)); done
ffmpeg -v error -y -framerate 30 -i ww/%04d.png -i s.wav -vf "scale=720:720:flags=lanczos,tpad=stop_mode=clone:stop_duration=3" -t 42.8 -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 224k -movflags +faststart cut-preview3.mp4
ffmpeg -v error -y -ss 5 -i cut-preview3.mp4 -vf "fps=1.9,scale=230:-1,tile=11x7" -frames:v 1 -q:v 3 t.jpg
ls w | wc -l; ffprobe -v error -show_entries stream=codec_name,nb_frames,duration -of csv cut-preview3.mp4
