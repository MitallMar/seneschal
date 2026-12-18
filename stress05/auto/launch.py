import os,subprocess,pathlib,time,sys,re
root=pathlib.Path(__file__).resolve().parent
cli=pathlib.Path(os.environ["LOCALAPPDATA"])/"Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd"
env=os.environ.copy()
for key in ("HF_MODELRUN_API_KEY","DEEPSEEK_API_KEY","HF_TOKEN","DSH_SESSION_ID"): env.pop(key,None)
name=sys.argv[1]
if not re.fullmatch("task[0-9]*", name): raise ValueError("Invalid job name")
if len(sys.argv)>2 and not re.fullmatch("session-[a-f0-9-]+",sys.argv[2]): raise ValueError("Invalid session")
if any(c in str(root)+str(cli) for c in '%!&|^"'): raise ValueError("Unsupported shell path")
resume=' --session-id '+sys.argv[2] if len(sys.argv)>2 else ''
start=time.monotonic()
with (root/(name+".jsonl")).open("xb") as out,(root/(name+".err")).open("xb") as err:
 p=subprocess.Popen(f'call "{cli}" headless --patch "{root/"sail.yml"}" --json --permission-mode workspace-write --approval-policy never{resume} -',shell=True,cwd=root/"worker",stdin=subprocess.PIPE,stdout=out,stderr=err,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
 try:p.communicate((root/(name+".txt")).read_bytes(),timeout=1100)
 except subprocess.TimeoutExpired:
  subprocess.run(["taskkill","/PID",str(p.pid),"/T","/F"],capture_output=True)
  raise
(root/(name+".time")).write_text(str((p.returncode,time.monotonic()-start)))
if p.returncode: raise SystemExit(p.returncode)
