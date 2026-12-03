import os, subprocess, sys
QUAL = int(os.environ["QUAL"]); SEG = int(os.environ["SEG"]); SEGS = int(os.environ["SEGS"])
DUR = float(os.environ["DUR"]); CRF = os.environ["CRF"]; URL = os.environ["URL"]

dur = DUR / SEGS
start = round(SEG * dur, 3)
length = round(min(dur, DUR - start), 3)
if length <= 0:
    print("nothing to do"); raise SystemExit(0)
# each worker encodes one slice of one quality; join.py stitches the slices back
import time
UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
# The source host throttles when many machines open it at once, so retry with a growing wait.
cmd = ["ffmpeg", "-y", "-user_agent", UA, "-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "10",
       "-ss", str(start), "-t", str(length), "-i", URL,
       "-vf", "scale=-2:'min(%d,ih)'" % QUAL, "-c:v", "libx264", "-preset", "veryfast",
       "-crf", CRF, "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "seg.mp4"]
for attempt in range(8):
    if subprocess.run(cmd).returncode == 0:
        break
    print("source busy, retry", attempt + 1)
    time.sleep(5 * (attempt + 1) + (SEG % 7))
else:
    raise SystemExit("encode failed after retries")
print("encoded", QUAL, SEG)
