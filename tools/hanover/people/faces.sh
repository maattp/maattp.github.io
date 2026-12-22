#!/bin/zsh
# faces.sh NAME [set] [tod]: every face of a cast enlarged from 1.5 m, straight on and from the side
cd ${0:h}/..; W=900 H=900 WAIT=1300 MAX=230000 JS="$(cat people/close.js people/zoom.js)" timeout 240 node shot.mjs shots-people/$1_z "js:cast(20,-31.3,0,${2:-0})" $(for k in 0 1 2 3 4 5 6; do echo "js:zm($k,${3:-12},{a:$(( (k%2)*0.7 ))})"; done) | grep -v fps
.venv/bin/python people/strip.py shots-people/$1_z.jpg shots-people/$1_z 1 8 100 800 100 800 4
