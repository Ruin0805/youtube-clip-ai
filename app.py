import os
import re
import html
import uuid
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import httpx
from fastapi import FastAPI, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse

app = FastAPI(title="Clip AI Starter")

UPLOAD_DIR = Path("/tmp/clip_ai_uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB: short test videos only
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".webm", ".m4v"}

def normalize_youtube_url(url: str):
    p = urlparse(url.strip())
    host = p.netloc.lower().removeprefix("www.")
    video_id = None
    if host == "youtu.be":
        video_id = p.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "m.youtube.com", "youtube-nocookie.com"):
        if p.path == "/watch":
            video_id = parse_qs(p.query).get("v", [None])[0]
        elif p.path.startswith(("/shorts/", "/embed/")):
            video_id = p.path.split("/")[2]
    if not video_id or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("æå¹ãªYouTubeåç»URLãå¥åãã¦ãã ããã")
    return video_id

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTMLResponse("""<!doctype html><html lang="ja"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Clip AI</title>
<style>
body{font-family:system-ui;margin:0;background:#10131b;color:#f4f5f7}
main{max-width:620px;margin:32px auto;padding:22px}
.card{background:#1b2230;padding:20px;border-radius:18px;margin:14px 0}
input,button{box-sizing:border-box;width:100%;padding:14px;border-radius:10px;border:0;font-size:16px;margin:7px 0}
button{background:#e11d48;color:white;font-weight:700}
small{color:#aab3c2;line-height:1.7}
h1{margin-bottom:4px}
</style><main>
<h1>âï¸ Clip AI</h1><small>è¨±å¯ãå¾ãåç»åãã®åãæãå¶ä½ã¢ã·ã¹ã¿ã³ã</small>
<div class="card"><form action="/analyze" method="post">
<label>YouTubeåç»URL</label><input name="url" type="url" required placeholder="https://www.youtube.com/watch?v=...">
<button>åç»æå ±ãç¢ºèª</button></form>
<small>URLããå¬éã¡ã¿ãã¼ã¿ãç¢ºèªãã¾ããURLã ãã§åç»æ¬ä½ããã¦ã³ã­ã¼ãããæ©è½ã¯ããã¾ããã</small></div>
<div class="card"><h3>ååç»ãã¡ã¤ã«ãã¢ããã­ã¼ã</h3>
<form action="/upload" method="post" enctype="multipart/form-data">
<input type="file" name="video" accept=".mp4,.mov,.webm,.m4v,video/*" required>
<button>åç»ãã¡ã¤ã«ãåãè¾¼ã</button></form>
<small>æç¨¿èããæä¾ãããå©ç¨è¨±å¯ã®ããåç»ã®ã¿é¸æãã¦ãã ããããã¹ãç¨ã¯50MBä»¥ä¸ã®ç­ãåç»ã«ãã¦ãã ããã</small></div>
<div class="card"><b>ç¾å¨ã®æ®µé</b><p>åç»ãã¡ã¤ã«ã®åãåããã¹ãã¾ã§ã§ããAIã«ããåãæãã»å­å¹ã»YouTubeæç¨¿ã¯ã¾ã æªå®è£ã§ãã</p></div>
</main></html>""")

@app.post("/analyze", response_class=HTMLResponse)
async def analyze(url: str = Form(...)):
    try:
        video_id = normalize_youtube_url(url)
    except ValueError as e:
        raise HTTPException(400, str(e))
    endpoint = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(endpoint)
    if r.status_code != 200:
        return HTMLResponse("<p>åç»æå ±ãåå¾ã§ãã¾ããã§ãããURLãå¬éè¨­å®ãç¢ºèªãã¦ãã ããã</p><a href='/'>æ»ã</a>")
    data = r.json()
    title = html.escape(data.get("title", "ã¿ã¤ãã«ä¸æ"))
    author = html.escape(data.get("author_name", "æç¨¿èä¸æ"))
    thumb = html.escape(data.get("thumbnail_url", ""), quote=True)
    return HTMLResponse(f"""<!doctype html><html lang="ja"><meta name="viewport" content="width=device-width,initial-scale=1">
    <body style="font-family:system-ui;background:#10131b;color:white;padding:24px">
    <h2>åç»æå ±ãç¢ºèªãã¾ãã</h2><img src="{thumb}" style="width:100%;max-width:420px;border-radius:12px">
    <p><b>ã¿ã¤ãã«ï¼</b>{title}</p><p><b>æç¨¿èï¼</b>{author}</p>
    <p>åç»IDï¼{video_id}</p><hr><a style="color:#fda4af" href="/">æ»ã</a></body></html>""")

@app.post("/upload", response_class=HTMLResponse)
async def upload_video(video: UploadFile = File(...)):
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "MP4ã»MOVã»WebMã»M4Vå½¢å¼ã®åç»ãé¸ãã§ãã ããã")
    file_id = uuid.uuid4().hex
    destination = UPLOAD_DIR / f"{file_id}{suffix}"
    size = 0
    try:
        with destination.open("wb") as out:
            while True:
                chunk = await video.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    out.close()
                    destination.unlink(missing_ok=True)
                    raise HTTPException(413, "ãã¹ãçã®ä¸éã¯50MBã§ããç­ãåç»ãé¸ãã§ãã ããã")
                out.write(chunk)
    finally:
        await video.close()

    return HTMLResponse(f"""<!doctype html><html lang="ja"><meta name="viewport" content="width=device-width,initial-scale=1">
    <body style="font-family:system-ui;background:#10131b;color:white;padding:24px">
    <h2>åç»ãã¡ã¤ã«ãåãåãã¾ãã</h2>
    <p>ãã¡ã¤ã«ãµã¤ãºï¼ç´{size // (1024*1024)}MB</p>
    <p>æ¬¡ã¯ããã®åç»ãAIã§æå­èµ·ããã»è¦ã©ããæ½åºããæ©è½ãè¿½å ãã¾ãã</p>
    <p style="color:#fda4af">æ³¨æï¼ãã®è©¦ä½çã§ã¯ãã¡ã¤ã«ã¯ä¸æä¿å­ã§ããRenderã®åèµ·åã»åããã­ã¤ç­ã§æ¶ããå ´åãããã¾ãã</p>
    <a style="color:#fda4af" href="/">ãããã¸æ»ã</a></body></html>""")

@app.get("/health")
async def health():
    return {"status": "ok"}

