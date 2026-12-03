import subprocess

# frame, duration (s) — order defines the storyboard
SEGS = [
    ("c1-title.png",        4.5),
    ("f1-dashboard.png",   10.0),
    ("c2-step1.png",        2.5),
    ("f2-checkin.png",     10.0),
    ("c3-step2.png",        2.5),
    ("f3-quote.png",       10.0),
    ("c4-step3.png",        2.5),
    ("phone-pending.png",   8.0),
    ("phone-approved.png",  5.0),
    ("c5-rgpd.png",         5.0),
    ("c6-end.png",          8.0),
]
FPS = 30
XF = 0.6  # crossfade seconds
W, H = 1920, 864

inputs = []
for f, _ in SEGS:
    inputs += ["-i", f]

# per-segment: normalize + slow zoom (Ken Burns)
fc = []
for i, (_, d) in enumerate(SEGS):
    n = int(d * FPS)
    fc.append(
        f"[{i}:v]scale={W}:{H},setsar=1,"
        f"zoompan=z='min(zoom+0.00015,1.025)':d={n}:s={W}x{H}:fps={FPS},"
        f"setpts=PTS-STARTPTS,format=yuv420p[v{i}]"
    )

# xfade chain
prev, length = "v0", SEGS[0][1]
for i in range(1, len(SEGS)):
    offset = length - XF
    out = f"x{i}"
    fc.append(f"[{prev}][v{i}]xfade=transition=fade:duration={XF}:offset={offset:.3f}[{out}]")
    prev = out
    length = length + SEGS[i][1] - XF

# global fade in/out + silent audio
fc.append(
    f"[{prev}]fade=t=in:st=0:d=0.5,fade=t=out:st={length-0.8:.3f}:d=0.8,"
    f"format=yuv420p[vout]"
)
fc.append("anullsrc=r=48000:cl=stereo[aout]")

script = ";".join(fc)
open("graph.txt", "w").write(script)

cmd = (
    ["ffmpeg", "-y", "-loglevel", "error"]
    + inputs
    + [
        "-filter_complex", script,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        "oficinaos-demo.mp4",
    ]
)
print("expected duration:", round(length, 1), "s")
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-2000:])
    raise SystemExit(r.returncode)
print("OK")
