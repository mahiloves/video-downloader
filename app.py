import os, re, threading, time, uuid, glob, json
from flask import Flask, request, jsonify, send_file, Response
import yt_dlp

app = Flask(__name__)
JOBS = {}
BASE = "/tmp/dl"
os.makedirs(BASE, exist_ok=True)
MAX_BYTES = 450_000_000

HTML = r"""<!doctype html>
<html lang="kn"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fo ಡೌನ್‌ಲೋಡರ್</title>
<style>
:root{color-scheme:dark}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;min-height:100vh;font-family:'Noto Sans Kannada',system-ui,sans-serif;
background:linear-gradient(160deg,#0f1226 0%,#1a1040 55%,#2b1055 100%);color:#eee;
display:flex;flex-direction:column;align-items:center;padding:28px 16px}
.logo{font-size:34px;font-weight:800;letter-spacing:.5px;
background:linear-gradient(90deg,#7c4dff,#ff4d94);-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{opacity:.75;margin:6px 0 22px;font-size:14px}
.card{width:100%;max-width:520px;background:rgba(255,255,255,.06);
border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:20px;backdrop-filter:blur(8px)}
input[type=text]{width:100%;padding:15px 16px;border-radius:14px;border:1px solid rgba(255,255,255,.2);
background:rgba(0,0,0,.35);color:#fff;font-size:16px;outline:none}
input[type=text]:focus{border-color:#7c4dff}
.seg{display:flex;gap:8px;margin:14px 0 4px}
.seg button{flex:1;padding:11px 6px;border-radius:12px;border:1px solid rgba(255,255,255,.18);
background:transparent;color:#ccc;font-size:14px;cursor:pointer;font-family:inherit}
.seg button.on{background:linear-gradient(90deg,#7c4dff,#ff4d94);color:#fff;border-color:transparent;font-weight:700}
select{width:100%;margin-top:10px;padding:12px;border-radius:12px;border:1px solid rgba(255,255,255,.2);
background:rgba(0,0,0,.35);color:#fff;font-size:15px;font-family:inherit}
.go{width:100%;margin-top:16px;padding:15px;border:none;border-radius:14px;font-size:17px;font-weight:800;
color:#fff;background:linear-gradient(90deg,#7c4dff,#ff4d94);cursor:pointer;font-family:inherit}
.go:disabled{opacity:.55}
.bar{height:9px;border-radius:6px;background:rgba(255,255,255,.15);margin-top:16px;overflow:hidden;display:none}
.bar i{display:block;height:100%;width:0%;border-radius:6px;background:linear-gradient(90deg,#7c4dff,#ff4d94);transition:width .5s}
.msg{margin-top:12px;font-size:14px;min-height:20px;text-align:center}
.err{color:#ff8080}.ok{color:#8affc1}
.note{width:100%;max-width:520px;opacity:.55;font-size:12.5px;margin-top:14px;text-align:center;line-height:1.6}
</style></head><body>
<div class="logo">Fo ಡೌನ್‌ಲೋಡರ್</div>
<div class="sub">YouTube · Instagram · Facebook · TikTok ಮತ್ತು ಇನ್ನಷ್ಟು — ಜಾಹೀರಾತು ಇಲ್ಲ</div>
<div class="card">
  <input type="text" id="url" placeholder="ಲಿಂಕ್ ಅಂಟಿಸಿ..." autocomplete="off">
  <div class="seg">
    <button id="mV" class="on" onclick="mode('v')">ವಿಡಿಯೋ (MP4)</button>
    <button id="mA" onclick="mode('a')">ಆಡಿಯೋ (MP3)</button>
  </div>
  <select id="q">
    <option value="360">360p — ವೇಗ</option>
    <option value="480">480p</option>
    <option value="720" selected>720p HD</option>
    <option value="1080">1080p ಪೂರ್ಣ HD</option>
  </select>
  <button class="go" id="go" onclick="go()">ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ</button>
  <div class="bar" id="bar"><i id="fill"></i></div>
  <div class="msg" id="msg"></div>
</div>
<div class="note">ಕೆಲವು ಖಾಸಗಿ ವಿಡಿಯೋಗಳು ಮತ್ತು ಪ್ರೀಮಿಯಂ (DRM) ವಿಷಯ ಡೌನ್‌ಲೋಡ್ ಆಗುವುದಿಲ್ಲ. ದೊಡ್ಡ ಫೈಲ್‌ಗಳಿಗೆ ಸ್ವಲ್ಪ ಸಮಯ ಬೇಕು.</div>
<script>
var m='v',t=null;
function mode(x){m=x;document.getElementById('mV').classList.toggle('on',x=='v');document.getElementById('mA').classList.toggle('on',x=='a')}
function say(s,c){var e=document.getElementById('msg');e.textContent=s;e.className='msg '+(c||'')}
function go(){
 var url=document.getElementById('url').value.trim();
 if(!url){say('ಮೊದಲು ಲಿಂಕ್ ಅಂಟಿಸಿ','err');return}
 document.getElementById('go').disabled=true;
 document.getElementById('bar').style.display='block';
 document.getElementById('fill').style.width='4%';
 say('ಶುರು ಆಗುತ್ತಿದೆ...');
 fetch('/api/start',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({url:url,mode:m,quality:document.getElementById('q').value})})
 .then(function(r){return r.json()}).then(function(d){
  if(d.error){say(d.error,'err');reset();return}
  poll(d.id);
 }).catch(function(){say('ಸಂಪರ್ಕ ದೋಷ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ','err');reset()})
}
function poll(id){
 t=setInterval(function(){
  fetch('/api/status/'+id).then(function(r){return r.json()}).then(function(s){
   if(s.progress)document.getElementById('fill').style.width=s.progress+'%';
   if(s.status=='downloading'){say('ಡೌನ್‌ಲೋಡ್ ಆಗುತ್ತಿದೆ... '+(s.progress||0)+'%')}
   else if(s.status=='processing'){say('ಫೈಲ್ ಸಿದ್ಧಪಡಿಸುತ್ತಿದೆ...')}
   else if(s.status=='done'){clearInterval(t);document.getElementById('fill').style.width='100%';
    say('ಸಿದ್ಧ! ಡೌನ್‌ಲೋಡ್ ಶುರು ಆಗುತ್ತಿದೆ','ok');
    var a=document.createElement('a');a.href='/api/file/'+id;a.click();reset()}
   else if(s.status=='error'){clearInterval(t);say(s.error||'ದೋಷ ಸಂಭವಿಸಿದೆ','err');reset()}
  }).catch(function(){})
 },1500)
}
function reset(){document.getElementById('go').disabled=false}
</script></body></html>"""

def cleanup_loop():
    while True:
        time.sleep(600)
        now = time.time()
        for jid, job in list(JOBS.items()):
            p = job.get("path")
            if p and os.path.exists(p) and now - os.path.getmtime(p) > 1800:
                try:
                    shutil.rmtree(job["dir"], ignore_errors=True)
                except Exception:
                    pass
                JOBS.pop(jid, None)

import shutil

def progress_hook(jid):
    def h(d):
        try:
            if d.get("status") == "downloading":
                tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                got = d.get("downloaded_bytes") or 0
                JOBS[jid]["progress"] = int(got * 100 / tot) if tot else 0
                JOBS[jid]["status"] = "downloading"
        except Exception:
            pass
    return h

def run_job(jid, url, mode, quality):
    job = JOBS[jid]
    outdir = os.path.join(BASE, jid)
    os.makedirs(outdir, exist_ok=True)
    opts = {
        "outtmpl": os.path.join(outdir, "%(title).60B-%(id)s.%(ext)s"),
        "noplaylist": True, "quiet": True, "no_warnings": True,
        "socket_timeout": 30, "retries": 3,
        "extractor_args": {"youtube": {"player_client": ["android", "tv"]}},
        "progress_hooks": [progress_hook(jid)],
    }
    yt_chains = [["android"], ["tv"], ["android_vr"], ["mweb", "web_safari"]]
    if mode == "a":
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
    else:
        q = quality or "720"
        opts["format"] = ("bestvideo[height<=%s][ext=mp4]+bestaudio[ext=m4a]/"
                          "best[height<=%s][ext=mp4]/best[height<=%s]/best") % (q, q, q)
    last_err = None
    try:
        chains = yt_chains if "youtube.com" in url or "youtu.be" in url else [None]
        for chain in chains:
            o = opts
            if chain:
                o = dict(opts)
                o["extractor_args"] = {"youtube": {"player_client": chain}}
            try:
                with yt_dlp.YoutubeDL(o) as ydl:
                    info = ydl.extract_info(url, download=True)
                break
            except Exception as ex:
                last_err = ex
                continue
        else:
            raise last_err
        job["title"] = info.get("title") or "download"
        size = info.get("filesize") or info.get("filesize_approx") or 0
        if size and size > MAX_BYTES:
            job["status"] = "error"
            job["error"] = "ಫೈಲ್ ತುಂಬಾ ದೊಡ್ಡದಿದೆ. ಚಿಕ್ಕ ಗುಣಮಟ್ಟ ಆಯ್ಕೆ ಮಾಡಿ."
            return
        files = sorted(glob.glob(os.path.join(outdir, "*")), key=os.path.getmtime)
        if not files:
            job["status"] = "error"; job["error"] = "ಫೈಲ್ ಸಿಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."; return
        job["path"] = files[-1]
        job["status"] = "done"
    except Exception as e:
        msg = str(e)
        if "Sign in to confirm" in msg or "bot" in msg.lower():
            job["error"] = "ಈ ವಿಡಿಯೋ ಈಗ ಸರ್ವರ್ ಅನುಮತಿಸುತ್ತಿಲ್ಲ. ಸ್ವಲ್ಪ ಹೊತ್ತಿನ ನಂತರ ಪ್ರಯತ್ನಿಸಿ."
        elif "Private video" in msg or "login" in msg.lower() or "cookies" in msg.lower():
            job["error"] = "ಇದು ಖಾಸಗಿ ವಿಷಯ; ಲಾಗಿನ್ ಇಲ್ಲದೆ ಸಾಧ್ಯವಿಲ್ಲ."
        elif "player response" in msg:
            job["error"] = "ಯೂಟ್ಯೂಬ್ ಈಗ ಸರ್ವರ್ ಐಪಿಯನ್ನು ತಡೆದಿದೆ; ಸ್ವಲ್ಪ ಹೊತ್ತಿನ ನಂತರ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಇತರ ಪ್ಲಾಟ್‌ಫಾರ್ಮ್ ಲಿಂಕ್ ಕೊಡಿ."
        else:
            job["error"] = "ಡೌನ್‌ಲೋಡ್ ಆಗಲಿಲ್ಲ: ಲಿಂಕ್ ಪರಿಶೀಲಿಸಿ ಅಥವಾ ಬೇರೆ ಪ್ಲಾಟ್‌ಫಾರ್ಮ್ ಪ್ರಯತ್ನಿಸಿ."
        job["status"] = "error"

@app.route("/")
def index():
    return Response(HTML, mimetype="text/html")

@app.route("/api/start", methods=["POST"])
def start():
    d = request.get_json(silent=True) or {}
    url = (d.get("url") or "").strip()
    if not re.match(r"^https?://", url):
        return jsonify({"error": "ಸರಿಯಾದ ಲಿಂಕ್ ಕೊಡಿ"})
    mode = "a" if d.get("mode") == "a" else "v"
    jid = uuid.uuid4().hex[:12]
    JOBS[jid] = {"status": "starting", "progress": 0}
    threading.Thread(target=run_job, args=(jid, url, mode, d.get("quality")), daemon=True).start()
    return jsonify({"id": jid})

@app.route("/api/status/<jid>")
def status(jid):
    j = JOBS.get(jid) or {}
    return jsonify({"status": j.get("status"), "progress": j.get("progress"),
                    "error": j.get("error"), "title": j.get("title")})

@app.route("/api/file/<jid>")
def file_dl(jid):
    j = JOBS.get(jid)
    if not j or j.get("status") != "done" or not j.get("path") or not os.path.exists(j["path"]):
        return "ಫೈಲ್ ಸಿಗಲಿಲ್ಲ", 404
    return send_file(j["path"], as_attachment=True, download_name=os.path.basename(j["path"]))

threading.Thread(target=cleanup_loop, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
