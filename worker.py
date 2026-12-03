import os, subprocess, sys
QUAL = int(os.environ["QUAL"]); SEG = int(os.environ["SEG"]); SEGS = int(os.environ["SEGS"])
DUR = float(os.environ["DUR"]); CRF = os.environ["CRF"]; URL = os.environ["URL"]

dur = DUR / SEGS
start = round(SEG * dur, 3)
length = round(min(dur, DUR - start), 3)
if length <= 0:
    print("nothing to do"); raise SystemExit(0)
# each worker encodes one slice of one quality; join.py stitches the slices back
subprocess.run(["ffmpeg", "-y", "-ss", str(start), "-t", str(length), "-i", URL,
                "-vf", "scale=-2:'min(%d,ih)'" % QUAL, "-c:v", "libx264", "-preset", "veryfast",
                "-crf", CRF, "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                "seg.mp4"], check=True)
print("encoded", QUAL, SEG)
