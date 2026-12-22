#!/bin/zsh
# bodies.sh NAME [set] [tod]: everybody of a cast from head to foot at 2.3 m, a little from the side
cd ${0:h}/..; W=700 H=1000 WAIT=1300 MAX=230000 JS="$(cat people/close.js)" timeout 240 node shot.mjs shots-people/$1_b "js:cast(20,-31.3,0,${2:-0},1.3)" $(for k in 0 1 2 3 4 5 6; do echo "js:cu(2.3,$k,${3:-12},{a:$(( (k%3-1)*0.6 )),h:.95,fov:52,eye:1.5})"; done) | grep -v fps
.venv/bin/python people/strip.py shots-people/$1_b.jpg shots-people/$1_b 1 8 60 640 0 1000 4
