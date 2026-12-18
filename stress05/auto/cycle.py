from pathlib import Path
import json,re,subprocess,sys
root=Path(__file__).resolve().parent
def events(name):
    return [json.loads(l) for l in (root/(name+".jsonl")).read_text(encoding="utf8").splitlines()]
def usage():
    cost=0
    for f in root.glob("task*.jsonl"):
        for e in events(f.stem):
            if e.get("phase")=="step_end":
                u=e["usage"]
                cost+=u["inputTokens"]*.09+u.get("cacheReadTokens",0)*.0006+u["outputTokens"]*.3
    return cost/1e6
def run_test(name,quick):
    rel="dolya-3d/party/march.gd"
    src=root/"worker"/rel
    assert src.resolve()==src.absolute() and 0<src.stat().st_size<48000
    code=src.read_text(encoding="utf8")
    if re.search(r'\b(OS|Engine|FileAccess|DirAccess|HTTP\w*|TCP\w*|Resource\w*|ProjectSettings|JavaScriptBridge|load|GDScript|Expression|ClassDB|Callable|call\w*|get_tree|Thread|WorkerThreadPool|DisplayServer|RenderingServer|Time|print\w*|quit|preload|set_script|create_instance|Marshalls|StreamPeer\w*|PacketPeer\w*|IP|JSON|ZIP\w*)\b',code.replace('const Trail=preload("res://party/trail.gd")','').split('func advance')[1]): raise ValueError("unexpected capabilities")

    initial=(root/"approved.gd").read_text(encoding="utf8")
    assert code.count("func advance")==1 and code.split("func advance")[0]==initial.split("func advance")[0]
    (root/(name+".gd")).write_text(code,encoding="utf8")
    (root/"runner"/rel).write_text(code,encoding="utf8")
    cmd=["pwsh","-NoProfile","-File",str(root/"runner/check.ps1")]+(["-Quick"] if quick else [])
    p=subprocess.run(cmd,cwd=root/"runner",stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
    output=p.stdout.decode("utf8",errors="replace")[:2300]
    (root/(name+(".quick" if quick else ".all"))).write_text(output,encoding="utf8")
    print(name,output[:120],flush=True)
    return p.returncode==0,output
def loop():
    name=sys.argv[1]
    if not re.fullmatch("task[0-9]*",name) or not __debug__: raise ValueError("Use python -B cycle.py task")
    sid=events(name)[-1]["sessionId"]
    assert re.fullmatch("session-[a-f0-9-]+",sid)
    for k in range(6):
        final=events(name)[-1]
        assert final["type"]=="final" and final["reason"]["kind"]=="completed" and final["sessionId"]==sid
        ok,text=run_test(name,True)
        if ok: ok,text=run_test(name,False)
        if ok and k>0 and final.get("text","").strip().endswith("REVIEW"):
            print(f"REVIEW {name}.gd USD estimate {usage():.6f}")
            return
        if usage()>.12 or k==5: raise SystemExit("Stopped before another request. Review test logs.")
        name="task"+str(len(list(root.glob("task*.jsonl"))))
        prompt="""Automatic Godot test controller. Your patch was run in another clean copy. Results below. Shell unavailable, use ONLY read/apply_patch on dolya-3d/party/march.gd, changes only from func advance downward. Controller executes tests when you finish the turn with RUN_TEST and sends results to this same session. No need for shell. Do not edit tests. Aim <=.20 jump with >=.72 separation, never relax safety, no seed-specific logic. Prioritize a small robust fix. Think about 4-8 tick lookahead near obstacles to shrink lateral bias BEFORE blocked cells (often steering two agents along instead of across at narrow turns). Test controller handles Quick then all. If all 160 PASS just summarize in Russian and finish with REVIEW. If failed edit now, then end with RUN_TEST. Budget 5 rounds.\n"""+("ALL PASS" if ok else "FAILED")+"\n"+text
        (root/(name+".txt")).write_text(prompt,encoding="utf8")
        subprocess.run([sys.executable,"-B",str(root/"launch.py"),name,sid],check=True)
if __name__=="__main__": loop()
