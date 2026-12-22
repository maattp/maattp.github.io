"""strip.py out.jpg w first last x0 x1 y0 y1 files prefix: consecutive pictures of shot.mjs cut out and set side by side."""
import sys, cv2, numpy as np
o, pre, a, b, x0, x1, y0, y1, cols = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:10]); I = [cv2.imread(f'{pre}{i}.jpg')[y0:y1, x0:x1] for i in range(a, b)]
R = [np.concatenate(I[k:k + cols] + [np.zeros_like(I[0])] * (cols - len(I[k:k + cols])), 1) for k in range(0, len(I), cols)]; cv2.imwrite(o, np.concatenate(R))
