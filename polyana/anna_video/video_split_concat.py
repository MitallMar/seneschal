"""Нарезка ролика на части (для SeedVR2 без нехватки ОЗУ) и склейка обратно.

Питоном ComfyUI (есть av):
  python.exe -I video_split_concat.py split  <in.mp4> <out_{}.mp4> <кадров_в_части>
  python.exe -I video_split_concat.py concat <out.mp4> <часть0.mp4> <часть1.mp4> ...

Без нахлёста на стыках частей виден лёгкий скачок мелочи (+15–25 % межкадровой разницы, замер 10.12.2026).
В следующий раз — нахлёст ~8 кадров и плавное сведение.
"""
import sys
import av

def read(p):
    c = av.open(p); fr = [f.to_ndarray(format="rgb24") for f in c.decode(c.streams.video[0])]; c.close(); return fr

def write(p, frames, crf="14"):
    o = av.open(p, "w"); st = o.add_stream("libx264", rate=24)
    st.width, st.height = frames[0].shape[1], frames[0].shape[0]; st.pix_fmt = "yuv420p"; st.options = {"crf": crf, "preset": "medium"}
    for a in frames:
        for pk in st.encode(av.VideoFrame.from_ndarray(a, format="rgb24")): o.mux(pk)
    for pk in st.encode(): o.mux(pk)
    o.close()

if sys.argv[1] == "split":
    fr = read(sys.argv[2]); n = int(sys.argv[4])
    parts = [fr[i:i + n] for i in range(0, len(fr), n)]
    for k, p in enumerate(parts): write(sys.argv[3].format(k), p, "12")
    print(len(fr), [len(p) for p in parts])
else:
    fr = []
    for p in sys.argv[3:]: fr += read(p)
    write(sys.argv[2], fr); print(len(fr))
