"""Where the bulky working data lies (photos from the air, lidar, steps in between; none of it in git): the environment variable HANOVER_DATA, else the path in the untracked file data.path beside this one, else ./data."""
import os
_h = os.path.dirname(os.path.abspath(__file__)); _f = os.path.join(_h, 'data.path')
DATA = os.environ.get('HANOVER_DATA') or (open(_f).read().strip() if os.path.exists(_f) else os.path.join(_h, 'data'))
if not os.path.isdir(DATA): raise SystemExit(f'The working data is not there: {DATA}\nIs the external drive plugged in? Nothing was downloaded or changed.')
