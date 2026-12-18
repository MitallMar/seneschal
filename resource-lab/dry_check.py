"""Offline test of the protocol. Does not launch Harness or write to the job."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
import dispatch as d

def exercise(staging,layer):
    d.ROOT=staging.resolve()
    d.WORK=d.ROOT/'worker'
    d.RUN=d.ROOT/'runner'
    d.OUT=d.ROOT/'result'
    d.ROOT.mkdir()
    for path in [d.WORK/'lab', d.RUN, d.OUT]:
        path.mkdir(parents=True)
    for name in ['TASK.md','probe.mjs']:
        shutil.copyfile(Path(__file__).with_name(name),d.ROOT/name)
    shutil.copyfile(layer,d.RUN/'layer.json')
    assert hashlib.sha256(layer.read_bytes()).hexdigest()==d.MAP_SHA
    events=[]
    def mock(turn,prompt,sid,end):
        events.append(turn)
        if turn==1:
            assert not sid
        if turn==2:
            assert sid=='mock' and prompt.startswith('FAILED')
            (d.WORK/'lab/sim.mjs').write_text("""
export function run(map, mode, seed) {
 const rows=[0,1,2].map(n=>({density:n,regen:n,rivals:n,strategy:n,
   relocation:n%2,rate:seed,empty:0,samples:10000}));
 return {map_id:map.map_id,histories:30000,trips:60000,rows,summary:'fixture',chart:'fixture'};
}
""",encoding='utf-8')
            (d.WORK/'lab/test.mjs').write_text("export function test(){return [...'abcdefgh']}",encoding='utf-8')
        if turn==3:
            assert sid=='mock' and prompt.startswith('PASS')
            return 'mock','FIXTURE ONLY REVIEW'
        return 'mock','RUN_TEST'
    d.harness=mock
    d.preflight=lambda:None
    d.busy=lambda:False
    d.dispatch()
    d.dispatch()
    assert events==[1,2,3] and (d.OUT/'REPORT.md').is_file()
    assert json.loads((d.OUT/'results.json').read_text('utf-8'))['result']['summary']=='fixture'
    print('OFFLINE PASS: failure, correction, Node, report, duplicate skipped')

if __name__=='__main__':
    exercise(Path(sys.argv[1]),Path(sys.argv[2]))
