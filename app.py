import os
import re
from urllib.parse import urlparse, parse_qs
from fastapi import FastAPI, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
import httpx

app = FastAPI(title="Clip AI Starter")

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
        raise ValueError("有効なYouTube動画URLを入力してください。")
    return video_id

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTMLResponse("""
<!doctype html><html lang="ja"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Clip AI</title>
<style>
body{font-family:system-ui;margin:0;background:#10131b;color:#f4f5f7}
main{max-width:620px;margin:40px auto;padding:22px}
.card{background:#1b2230;padding:20px;border-radius:18px;margin:14px 0}
input,button{box-sizing:border-box;width:100%;padding:14px;border-radius:10px;border:0;font-size:16px;margin:7px 0}
button{background:#e11d48;color:white;font-weight:700}
small{color:#aab3c2;line-height:1.6}
h1{margin-bottom:4px}
</style><main>
<h1>✂️ Clip AI</h1><small>許可を得た動画向けの切り抜き制作アシスタント</small>
<div class="card"><form action="/analyze" method="post">
<label>YouTube動画URL</label><input name="url" type="url" required placeholder="https://www.youtube.com/watch?v=...">
<button>動画情報を確認</button></form>
<small>この試作版はURLの形式と公開メタデータを確認します。動画ファイルの取得・切り抜き・投稿はまだ実装していません。</small>
</div>
<div class="card"><b>次のステップ</b><p>動画制作者から提供された元動画ファイル、または公式に取得可能な字幕データを追加し、AIで候補抽出・字幕編集を行います。</p></div>
</main></html>
""")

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
        return HTMLResponse(f"<p>動画情報を取得できませんでした。URLや公開設定を確認してください。</p><a href='/'>戻る</a>", status_code=200)
    data = r.json()
    title = data.get("title", "タイトル不明")
    author = data.get("author_name", "投稿者不明")
    thumb = data.get("thumbnail_url", "")
    return HTMLResponse(f"""
    <html lang="ja"><meta name="viewport" content="width=device-width,initial-scale=1">
    <body style="font-family:system-ui;background:#10131b;color:white;padding:24px">
    <h2>動画情報を確認しました</h2><img src="{thumb}" style="width:100%;max-width:420px;border-radius:12px">
    <p><b>タイトル：</b>{title}</p><p><b>投稿者：</b>{author}</p>
    <p>動画ID：{video_id}</p>
    <hr><p>次は、投稿者から提供された元動画ファイルを取り込む工程を追加します。</p>
    <a style="color:#fda4af" href="/">別のURLを確認</a></body></html>
    """)

@app.get("/health")
async def health():
    return {"status": "ok"}
