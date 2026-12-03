import hashlib, json, os, subprocess, sys, time

JOB = os.environ["JOB"]; TITLE = os.environ["TITLE"]; KEY = bytes.fromhex(os.environ["KEY"])
QUAL = int(os.environ["QUAL"]); CHAT = os.environ["TG_CHAT"]
import re
BOTS = [b for b in re.split(r"[,\s]+", os.environ.get("TG_BOTS") or os.environ.get("TG_BOT") or "") if b]
BI = int(os.environ.get("BI") or 0)
BOT = BOTS[BI % len(BOTS)] if BOTS else ""
print("upload bot %d of %d" % ((BI % len(BOTS)) + 1 if BOTS else 0, len(BOTS)))
ENC = os.environ.get("ENC", "ctr"); PART = 18 * 1024 * 1024

segs = sorted([f for f in os.listdir("segs") if f.endswith(".mp4")])
if not segs:
    print("no segments"); raise SystemExit(1)
segs.sort(key=lambda n: int(n.split("-")[-1].split(".")[0]) if n.split("-")[-1].split(".")[0].isdigit() else 0)
with open("list.txt", "w") as f:
    for s in segs:
        f.write("file '%s'\n" % os.path.abspath(os.path.join("segs", s)))
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy",
                "-movflags", "+faststart", "film.mp4"], check=True)

nonce = os.urandom(16)
cipher = "-aes-256-cbc" if ENC == "cbc" else "-aes-256-ctr"
subprocess.run(["openssl", "enc", cipher, "-K", KEY.hex(), "-iv", nonce.hex(),
                "-in", "film.mp4", "-out", "film.enc"], check=True)
size = os.path.getsize("film.enc")
sha = hashlib.sha256(open("film.enc", "rb").read()).hexdigest()
data = open("film.enc", "rb").read()

os.makedirs("out", exist_ok=True)
parts = []
for i in range(0, len(data), PART):
    chunk = data[i:i + PART]
    p = "part%03d.bin" % (i // PART)
    open(p, "wb").write(chunk)
    iv = nonce.hex() if i == 0 else data[i - 16:i].hex()
    parts.append({"file": p, "size": len(chunk), "i": i // PART, "iv": iv})

SINK = os.environ.get("SINK", "")

def up(path, attempt=0):
    if SINK:
        import shutil
        os.makedirs(SINK, exist_ok=True)
        name = os.path.basename(path)
        shutil.copy(path, os.path.join(SINK, "%s-%s" % (QUAL, name)))
        return {"msg": 0, "file_id": "%s-%s" % (QUAL, name), "size": os.path.getsize(path)}
    r = subprocess.run(["curl", "-s", "-S", "-X", "POST",
                        "https://api.telegram.org/bot%s/sendDocument" % BOT,
                        "-F", "chat_id=%s" % CHAT, "-F", "disable_notification=true",
                        "-F", "document=@%s" % path], capture_output=True, text=True, timeout=900)
    try:
        j = json.loads(r.stdout)
    except Exception:
        raise SystemExit("telegram bad response: %s %s" % (r.stdout[:300], r.stderr[:300]))
    if not j.get("ok"):
        if attempt < 3:
            time.sleep(3 * (attempt + 1)); return up(path, attempt + 1)
        raise SystemExit("telegram: %s" % json.dumps(j)[:300])
    d = j["result"]["document"]
    return {"msg": j["result"]["message_id"], "file_id": d["file_id"], "size": d["file_size"]}

for p in parts:
    p.update(up(p["file"]))
    p.pop("file", None)

h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                    "-of", "default=nw=1:nk=1", "film.mp4"], capture_output=True, text=True).stdout.strip()
res = {"job": JOB, "enc": ENC, "title": TITLE, "quality": QUAL, "height": int(h or QUAL), "segment": 0, "segments": 1,
       "start": 0, "length": 0, "nonce": nonce.hex(), "size": size, "sha256": sha, "parts": parts}
json.dump(res, open("out/%d.json" % QUAL, "w"))
print("joined", QUAL, size, len(parts))
