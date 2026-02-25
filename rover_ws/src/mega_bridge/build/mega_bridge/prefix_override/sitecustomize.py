import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/home/pnt/rover_ws/src/mega_bridge/install/mega_bridge'
