cd /tmp/claude-0/s/838404106459/scratchpad/like; P=../axil/v/bin/python
for k in 0 1 2 3; do $P fx.py $k 180 4 & done; wait
ffmpeg -v error -y -framerate 60 -i f/%04d.png -i s.wav -c:v libx264 -preset slow -crf 13 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709:out_range=tv -c:a aac -b:a 256k -movflags +faststart -t 3 like-2027.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,bit_rate -of csv like-2027.mp4; ls -la like-2027.mp4
ffmpeg -hide_banner -i like-2027.mp4 -af ebur128=peak=true -vn -f null - 2>&1 | grep -E " I:|Peak:" | tail -2
