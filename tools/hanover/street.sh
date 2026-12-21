cd "$(dirname "$0")"; mkdir -p "${D:=data/shots}"; export D; n=$1; shift; IFS=$'\n' ; W=${W:-1500} H=${H:-800} JS=${JS:-1} node shot.mjs $D/$n $(.venv/bin/python st.py "$@") | grep -v "^[0-9] "
.venv/bin/python - $n $# ${C:-2} <<'P'
import cv2,sys,numpy as np
import os; D=os.environ['D']; n,k,c=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); I=[cv2.imread(f'{D}/{n}{i}.jpg') for i in range(k)]
while len(I)%c: I.append(I[0]*0)
cv2.imwrite(f'{D}/{n}.jpg',np.vstack([np.hstack(I[i:i+c]) for i in range(0,len(I),c)]),[1,85])
P
