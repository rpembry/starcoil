# SPDX-License-Identifier: MIT
"""Mock-only D-Bus exercise. Always start with an isolated bus and home."""
from pathlib import Path
import subprocess
import sys
import tempfile
import os
import time

here = Path(__file__).resolve().parent
if sys.argv[1:] != ['--isolated']:
    with tempfile.TemporaryDirectory(prefix='quick-note-', dir='/tmp') as home:
        env = dict(HOME=home, PATH='/usr/bin:/bin', WAYLAND_DISPLAY='quick-qa', LANG='C.UTF-8')
        subprocess.run(['dbus-run-session', '--', sys.executable, '-IB', __file__, '--isolated'],
                       env=env, check=True, timeout=12)
    raise SystemExit
home = Path.home()
if not (home.parent == Path('/tmp') and home.name.startswith('quick-note-')
        and os.environ.get('DBUS_SESSION_BUS_ADDRESS','').startswith('unix:path=/tmp/')
        and os.environ.get('WAYLAND_DISPLAY')=='quick-qa'):
    raise SystemExit('Test isolation missing.')
sys.path.insert(0,str(here))
from wispr import Flow
p = subprocess.Popen([sys.executable,'-IB',here/'mock_wispr.py'])
try:
    for _ in range(100):
        if (home/'ready-wispr').exists() and p.poll() is None:
            break
        time.sleep(.03)
    else:
        raise SystemExit('Test provider unavailable.')
    flow = Flow()
    for action,value in [('Start',True),('Stop',False),('Start',True),('Cancel',False)]:
        flow.command(action)
        assert flow.active() is value
    assert (home/'events').read_text().splitlines()==['Start','Stop','Start','Cancel']
    print('PASS simulated start, stop and cancel')
finally:
    p.terminate()
    p.wait(timeout=2)
