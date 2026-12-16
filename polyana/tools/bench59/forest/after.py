post=before()
pre=json.loads((work/"main/before.json").read_text())
assert post==pre and cv("r.GPUCsvStatsEnabled")==0,post
assert json.loads((work/"detail/before.json").read_text())==pre
assert json.loads((work/"repeat/before.json").read_text())==pre
assert all((work/t/"rows.json").is_file() and not (work/t/"error.txt").exists() for t in ("main","detail","repeat"))
(work/"after.json").write_text(json.dumps(post))
post
