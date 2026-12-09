# -*- coding: utf-8 -*-
"""모든 소리의 조음 모습을 한 장씩 찍어 한 판에 모은다. 사용: python tools/cap_sounds.py [화면: side|q|front|xq] [주소 뒤에 붙일 질의]
소리를 고른 뒤 조음이 자리를 잡은 순간(기본 0.9초 뒤, 환경 변수 HOLD)에 모형 영역만 찍는다. 산출물: tools/out/sounds_<화면>_N.jpg (12개씩)
로컬 서버 필요(_common.py 참고)."""
import asyncio, json, base64, subprocess, time, sys, io, os, shutil, urllib.request
import websockets
from PIL import Image, ImageDraw, ImageFont
from _common import OUT, CACHE, CHROME, BASE

PORT = 9363
view = sys.argv[1] if len(sys.argv) > 1 else "side"
query = sys.argv[2] if len(sys.argv) > 2 else ""
HOLD = float(os.environ.get("HOLD", "0.9"))
SET = {"side": "v.setXray(false); v.setCut(100); v.setView('side', true);", "q": "v.setXray(false); v.setCut(100); v.setView('q', true);",
       "front": "v.setXray(false); v.setCut(0); v.setView('front', true);", "xq": "v.setCut(0); v.setXray(true); v.setView('q', true);"}[view]


async def main():
    prof = CACHE / "profile_qa"; shutil.rmtree(prof, ignore_errors=True)
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", "--window-size=1280,800", "--hide-scrollbars", "--no-first-run", "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist",
                             "--user-data-dir=" + str(prof), "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try: targets = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json")); break
            except Exception: time.sleep(0.25)
        page = [t for t in targets if t["type"] == "page"][0]
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=256 * 1024 * 1024) as ws:
            i = 0
            async def send(method, **params):
                nonlocal i
                i += 1; mid = i
                await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
                while True:
                    msg = json.loads(await ws.recv())
                    if msg.get("id") == mid:
                        if "error" in msg: raise RuntimeError(msg["error"])
                        return msg.get("result", {})
            ev = lambda js, wait=False: send("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=wait)
            await send("Page.enable"); await send("Runtime.enable")
            await send("Emulation.setDeviceMetricsOverride", width=1280, height=800, deviceScaleFactor=1, mobile=False)
            await send("Page.navigate", url=BASE + ("?" + query if query else ""))
            for _ in range(80):
                await asyncio.sleep(0.4)
                if (await ev("window.__v3d && window.__v3d.BLST ? window.__v3d.BLST.state : ''"))["result"].get("value") in ("ready", "failed", "none"): break
            await asyncio.sleep(1.0); await ev("(() => { const v = window.__v3d; " + SET + " v.controls.update(); })()"); await asyncio.sleep(1.2)
            box = (await ev("(() => { const r = document.getElementById('stage').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()"))["result"]["value"]
            syms = (await ev("window.__v3d.ALL.map(s => [s.sym, s.word || ''])"))["result"]["value"]; shots = []
            for sym, word in syms:
                await ev("window.__v3d.select(" + json.dumps(sym) + ")"); await asyncio.sleep(HOLD)
                png = (await send("Page.captureScreenshot", format="png", clip={"x": box[0], "y": box[1], "width": box[2], "height": box[3], "scale": 1}))["data"]
                shots.append((sym, word, Image.open(io.BytesIO(base64.b64decode(png))).convert("RGB")))
    finally:
        proc.terminate()
    try: font = ImageFont.truetype("arial.ttf", 30)
    except Exception: font = ImageFont.load_default()
    tw = 560; n = 0
    for k in range(0, len(shots), 12):
        part = shots[k:k + 12]; w, h = part[0][2].size; th = int(h * tw / w); sheet = Image.new("RGB", (tw * 4, th * 3), "white"); d = ImageDraw.Draw(sheet)
        for j, (sym, word, im) in enumerate(part):
            x, y = (j % 4) * tw, (j // 4) * th; sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y)); d.rectangle([x + 6, y + 6, x + 150, y + 46], fill="white"); d.text((x + 12, y + 8), f"{sym} {word}", fill="black", font=font)
        n += 1; f = OUT / f"sounds_{view}_{n}.jpg"; sheet.save(f, quality=88); print("saved", f)

asyncio.run(main())
