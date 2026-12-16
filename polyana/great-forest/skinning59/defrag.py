assert state()[0] == 779
key = "r.Skinning.Buffers.Defrag.Force"
assert cv(key) == 0 and cv("r.Skinning.Buffers.Defrag") == 1
u.log("S59 defrag with original layer")
u.SystemLibrary.execute_console_command(w, key + " 1")
lev.editor_invalidate_viewports()
"defrag"
