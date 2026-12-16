from inspect_trace import *
marks=json.loads((root/"marks.json").read_text())
req=[query("assets","asset_load_requests",top_n=4)]
for m in marks.values():req.append(query("cpu","csv_frames",start_time=m["START"],end_time=m["END"],max_samples=150))
all_data=batch(req)
save("crosscheck.json",all_data)
print(str(all_data[1])[:220],str(all_data[2])[:360])
