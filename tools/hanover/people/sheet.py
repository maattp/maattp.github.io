"""sheet.py out.jpg prefix i j k ...: pictures side by side at half size."""
import sys, cv2, numpy as np
I = [cv2.resize(cv2.imread(f'{sys.argv[2]}{i}.jpg'), None, fx=.62, fy=.62, interpolation=cv2.INTER_AREA) for i in sys.argv[3:]]; n = 2 if len(I) < 5 else 3
I += [np.zeros_like(I[0])] * (-len(I) % n); cv2.imwrite(sys.argv[1], np.concatenate([np.concatenate(I[k:k + n], 1) for k in range(0, len(I), n)]))
