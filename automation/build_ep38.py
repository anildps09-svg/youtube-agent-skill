#!/usr/bin/env python3
"""SURYAGARH Ep38 build (staged 2026-12-30, follows the Ep16 rebuild
pattern exactly). Every story beat = a real generated motion clip
(beat1: the night ride; beat2: the council chamber; beat3: the great
doors). Cards are designed stills (allowed). Narration fitted ~51s
from suryagarh-ep38-script-2026-12-26.txt, war-line drawtext beats,
drone+bed mix ducked under the voice, 6-frame strip at the end.
NO stills/zooms as story beats; Agniveer never kneels or bows.

Fails cleanly — exit 2 with "MISSING CLIP <name> <path>" — if any beat
clip is absent, before any rendering work happens.
Output: movie-suryagarh-ep38-2026-12-26.mp4 (the e2e pipeline's
final_file for suryagarh-ep38).
"""
import subprocess, os, sys, re
D = "/home/hatch/workspace/youtube/zaptechdaily"
A = f"{D}/ep38-assets"
W = f"{D}/ep38-work"
os.makedirs(W, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL", " ".join(str(c) for c in cmd)[:250]); print(r.stderr[-1800:]); sys.exit(1)
    return r

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())

def speak(text, raw):
    rc = subprocess.run(["tts", "speak", "--text", text, "--speed", "100", "--output", raw]).returncode
    return rc == 0 and os.path.exists(raw) and os.path.getsize(raw) > 5000

def make_voice(scriptfile, name, target=51.0):
    txt = " ".join(open(f"{D}/{scriptfile}").read().split())
    print(name, len(txt.split()), "words", flush=True)
    raw = f"{W}/voice-{name}-raw.mp3"; out = f"{W}/voice-{name}.mp3"
    if not speak(txt, raw):
        sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', txt) if s.strip()]
        parts = []
        for i, s in enumerate(sents):
            p = f"{W}/voice-{name}-part{i}.mp3"
            if not speak(s, p):
                print("tts fail", name, i); sys.exit(1)
            parts.append(p)
        lst = f"{W}/voice-{name}-parts.txt"
        open(lst, "w").write("\n".join(f"file '{p}'" for p in parts))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw])
    d = dur(raw); tempo = d / target
    if abs(tempo - 1) < 0.03:
        run(["cp", raw, out])
    else:
        run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", f"atempo={tempo:.3f}", out])
    print(out, f"{dur(out):.1f}s", flush=True)
    return out

def card(lines, bgimg, name, dur_s):
    f = "[0:v]scale=1080:1920,eq=brightness=-0.25[bg];\n"; last = "[bg]"; y = 700
    for i, (txt, fs, col) in enumerate(lines):
        f += f"{last}drawtext=fontfile={FONT}:text='{txt}':fontsize={fs}:fontcolor={col}:x=(w-text_w)/2:y={y}[c{i}];\n"
        last = f"[c{i}]"; y += 115
    f += f"{last}trim=duration={dur_s},setpts=PTS-STARTPTS,fps=30,format=yuv420p[vout];\nanoisesrc=color=brown:duration={dur_s}:amplitude=0.5,lowpass=f=300,volume=0.05[aout]"
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", bgimg, "-filter_complex", f,
         "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
         "-c:a", "aac", "-b:a", "128k", f"{W}/{name}"])

def scene(src, name, outdur):
    """Normalize a real motion clip to 1080x1920/30fps and stretch to outdur. No zoompan, no stills."""
    sd = dur(src)
    f = outdur / sd
    vf = (f"setpts={f:.4f}*(PTS-STARTPTS),scale=1080:1920:force_original_aspect_ratio=increase,"
          f"crop=1080:1920,setsar=1,fps=30,format=yuv420p")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", vf, "-t", str(outdur), "-an",
         "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", f"{W}/{name}"])
    print(name, f"src {sd:.1f}s -> {dur(f'{W}/{name}'):.1f}s", flush=True)

CLIPS = {
    "beat1": f"{A}/beat1-night-ride.mp4",
    "beat2": f"{A}/beat2-council-chamber.mp4",
    "beat3": f"{A}/beat3-great-doors.mp4",
}
for k, p in CLIPS.items():
    if not (os.path.exists(p) and os.path.getsize(p) > 100000):
        print("MISSING CLIP", k, p); sys.exit(2)

for beat, ss, out in [("beat1", 5, "frame-ride.jpg"), ("beat3", 5, "frame-doors.jpg")]:
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(ss), "-i", CLIPS[beat], "-frames:v", "1", "-q:v", "3", f"{W}/{out}"])

voice = make_voice("suryagarh-ep38-script-2026-12-26.txt", "suryagarh-ep38")

card([("PREVIOUSLY ON SURYAGARH", 44, "0xFFD93B"),
      ("THE FALSE SIGNAL WAS RAISED", 38, "white"),
      ("THE COUNCIL STRIPPED HIS COMMAND", 38, "white")],
     f"{W}/frame-ride.jpg", "recap.mp4", 3)
card([("SURYAGARH", 72, "0xFFD93B"),
      ("EPISODE 38", 44, "white"),
      ("THE NIGHT OF THE BETRAYAL", 40, "0xFFD93B")],
     f"{W}/frame-ride.jpg", "title.mp4", 3)
scene(CLIPS["beat1"], "s1.mp4", 17)
scene(CLIPS["beat2"], "s2.mp4", 17)
scene(CLIPS["beat3"], "s3.mp4", 17)
card([("TO BE CONTINUED...", 56, "white")], f"{W}/frame-doors.jpg", "end.mp4", 3)

names = ["recap.mp4", "title.mp4", "s1.mp4", "s2.mp4", "s3.mp4", "end.mp4"]
fixed = []
for n in names:
    src = f"{W}/{n}"
    if n.startswith("s"):
        o = f"{W}/x{n}"
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-f", "lavfi", "-i",
             "anullsrc=channel_layout=stereo:sample_rate=44100", "-shortest",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", o])
        fixed.append(o)
    else:
        fixed.append(src)
lst = f"{W}/concat.txt"
open(lst, "w").write("\n".join(f"file '{p}'" for p in fixed))
raw = f"{W}/raw.mp4"
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw])
total = dur(raw)
print("raw total", round(total, 2), flush=True)

# timeline: recap 0-3, title 3-6, s1 6-23, s2 23-40, s3 40-57, end 57-60
f = (f"[0:v]drawtext=fontfile={FONT}:text='HE RIDES THROUGH THE DARK':fontsize=40:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=16:x=(w-text_w)/2:y=1500:enable='between(t,10,16)'[w1];\n"
     f"[w1]drawtext=fontfile={FONT}:text='A HAND GUIDED FROM SHADOW':fontsize=42:fontcolor=0xFFD93B:box=1:boxcolor=black@0.55:boxborderw=16:x=(w-text_w)/2:y=1500:enable='between(t,27,33)'[w2];\n"
     f"[w2]drawtext=fontfile={FONT}:text='THE GREAT DOORS SHAKE':fontsize=40:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=16:x=(w-text_w)/2:y=1500:enable='between(t,46,52)'[vout];\n"
     f"sine=frequency=55:duration={total:.2f}:sample_rate=44100,volume=0.05[drone];"
     f"anoisesrc=color=brown:duration={total:.2f}:amplitude=0.6,lowpass=f=280,volume=0.06[bed];"
     f"[1:a]volume=1.0,adelay=6000|6000,apad=whole_dur={total:.2f}[vox];"
     f"[drone][bed][vox]amix=inputs=3:duration=first:normalize=0,atrim=duration={total:.2f},afade=t=in:st=0:d=1,afade=t=out:st={total-2:.2f}:d=2[aout]")
outname = "movie-suryagarh-ep38-2026-12-26.mp4"
run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-i", voice, "-filter_complex", f,
     "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
     "-c:a", "aac", "-b:a", "128k", f"{D}/{outname}"])
print(outname, f"{dur(f'{D}/{outname}'):.2f}s", flush=True)
run(["ffmpeg", "-y", "-v", "error", "-i", f"{D}/{outname}",
     "-vf", r"select='eq(n\,90)+eq(n\,360)+eq(n\,660)+eq(n\,960)+eq(n\,1260)+eq(n\,1560)',scale=360:640,tile=3x2",
     "-frames:v", "1", f"{W}/strip6.jpg"])
print("DONE", flush=True)
