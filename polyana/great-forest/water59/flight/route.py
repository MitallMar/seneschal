writable([route])
seq = exact(route)
(b,) = seq.get_bindings()
assert str(b.get_name()) == "Cine_W_Shore" and not b.get_tracks()
t = b.add_track(u.MovieScene3DTransformTrack)
s = t.add_section()
s.set_range(-2, 180)
(ch,) = channels()
assert len(ch) == 9
for i in list(range(0, 149, 5)) + [149]:
    t = i / 149
    x, y, z = -460 + 125 * t, 2190 + 370 * t, 105 + 1535 * t
    yaw = math.degrees(math.atan2(2490 - y, -x))
    pitch = -math.degrees(math.atan2(z + 125, math.hypot(x, 2490 - y)))
    for c, v in zip(ch, (x, y, z, 0, pitch, yaw, 1, 1, 1)):
        c.add_key(
            u.FrameNumber(i),
            float(v),
            interpolation=u.MovieSceneKeyInterpolation.LINEAR,
        )
assert dirty() == [route] and u.EditorAssetLibrary.save_loaded_asset(seq)
guard_water()
