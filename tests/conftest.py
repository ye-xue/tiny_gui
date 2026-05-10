import sys
import os

_src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')
_src_path = os.path.normpath(_src_path)
if _src_path not in sys.path:
    sys.path.insert(0, _src_path)
