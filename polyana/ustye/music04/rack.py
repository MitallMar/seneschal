"""Use the VST3 editor to prepare a local, reusable SINE multi."""
import sys, time, threading
from pathlib import Path
import pedalboard as pb

def load():
    return pb.load_plugin(next(x for x in pb.VST3Plugin.installed_plugins
                               if x.endswith('SINE Player.vst3')), initialization_timeout=3)

if __name__ == '__main__':
    base=Path(sys.argv[1])
    plug=load()
    if len(sys.argv)>3:
        plug.raw_state=(base/sys.argv[3]).read_bytes()
    print(plug.name, 'ready',flush=True)
    closed=threading.Event()
    signal=base/(sys.argv[2]+'.done')
    def monitor():
        while not closed.wait(.4):
            if signal.exists():
                closed.set()
    threading.Thread(target=monitor,daemon=True).start()
    plug.show_editor(closed)
    closed.set()
    time.sleep(1)
    with (base/sys.argv[2]).open('xb') as f:
        print('Saved',f.write(plug.raw_state),flush=True)
