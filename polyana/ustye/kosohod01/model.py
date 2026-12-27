"""Rebuild one art direction study from the selected library assets."""
import sys
from pincers import *
from face import face
from shield import crown

def build(work,key,dst):
    s=Body(work,key)
    s.relief="--flat" not in sys.argv
    crown(s)
    face(s)
    legs(s)
    arms(s)
    scoop(s,'L')
    if s.hook:hook(s)
    else:scoop(s,'R')
    s.finish(dst/key)

if __name__=='__main__':
    for key in sys.argv[3:]:
        if key.startswith("--"):continue
        build(Path(sys.argv[1]),key,Path(sys.argv[2]))
