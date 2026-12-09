# -*- coding: utf-8 -*-
"""
3D 조음 모형 화면 캡처 — 헤드리스 Chrome을 DevTools 프로토콜로 제어.
로컬 서버가 떠 있어야 한다(_common.py 참고). 산출물: tools/out/v3d_*.png
사용: python tools/capture_vocal3d.py NAME WIDTH HEIGHT DPR "QUERY" ["JS 표현식"]
  예) python tools/capture_vocal3d.py og 1200 630 2 "?s=k"      (공유 미리보기 그림 assets/og.jpg 의 바탕)
저장 공간은 임시 프로필이라 사용자의 진행 상황(v3d-save-1)과 무관하다.
"""
import asyncio, json, base64, subprocess, time, sys, urllib.request
from pathlib import Path
import websockets

from _common import OUT, CHROME, BASE as _BASE, PROFILE
PORT = 9334
BASE = _BASE

async def main(name, w, h, dpr, query, js, wait=2.5):
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--window-size={w},{h}",
                             "--hide-scrollbars", "--enable-unsafe-swiftshader", "--no-first-run",
                             "--user-data-dir=" + PROFILE, "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                targets = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json")); break
            except Exception: time.sleep(0.25)
        page = [t for t in targets if t["type"] == "page"][0]
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024) as ws:
            i = 0
            async def send(method, **params):
                nonlocal i; i += 1; mid = i
                await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
                while True:
                    msg = json.loads(await ws.recv())
                    if msg.get("id") == mid:
                        if "error" in msg: raise RuntimeError(msg["error"])
                        return msg.get("result", {})
            await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", cacheDisabled=True)      # 고친 파일을 바로 읽는다
            await send("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=dpr, mobile=False)
            await send("Page.navigate", url=BASE + query); await asyncio.sleep(5.0)
            await send("Runtime.evaluate", expression="document.fonts.ready.then(()=>1)", awaitPromise=True)
            if js:
                r = await send("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True)
                sys.stdout.buffer.write(("js: " + str(r.get("result", {}).get("value")) + "\n").encode("utf-8", "replace")); await asyncio.sleep(wait)
            r = await send("Page.captureScreenshot", format="png")
            (OUT / f"v3d_{name}.png").write_bytes(base64.b64decode(r["data"])); print("saved", OUT / f"v3d_{name}.png")
    finally:
        proc.terminate()

if __name__ == "__main__":
    a = sys.argv
    asyncio.run(main(a[1], int(a[2]), int(a[3]), float(a[4]), a[5] if len(a) > 5 else "", a[6] if len(a) > 6 else "", float(a[7]) if len(a) > 7 else 2.5))
