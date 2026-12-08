# -*- coding: utf-8 -*-
"""index.html 을 file:// 로 열어(폴더에서 더블클릭한 것과 같은 조건) 겉이 올라오는지 본다. 사용: python file_open_test.py <출력 png> [query]"""
import asyncio, json, base64, subprocess, time, sys, urllib.request
from pathlib import Path
import websockets
from _common import ROOT, CHROME, PROFILE
PORT = 9341
out = sys.argv[1]
URL = (ROOT / "index.html").as_uri() + (sys.argv[2] if len(sys.argv) > 2 else "")
async def main():
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", "--window-size=1280,800", "--enable-unsafe-swiftshader", "--no-first-run",
                             "--user-data-dir=" + PROFILE, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try: targets = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json")); break
            except Exception: time.sleep(0.25)
        page = [t for t in targets if t["type"] == "page"][0]
        logs = []
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=256 * 1024 * 1024) as ws:
            i = 0
            async def send(method, **params):
                nonlocal i
                i += 1; mid = i
                await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
                while True:
                    msg = json.loads(await ws.recv())
                    if msg.get("method") == "Runtime.consoleAPICalled":
                        logs.append(msg["params"]["type"] + ": " + " ".join(str(a.get("value", a.get("description", ""))) for a in msg["params"]["args"])[:400])
                    if msg.get("method") == "Log.entryAdded":
                        logs.append("log/" + msg["params"]["entry"]["level"] + ": " + msg["params"]["entry"]["text"][:400])
                    if msg.get("method") == "Runtime.exceptionThrown":
                        logs.append("exception: " + json.dumps(msg["params"]["exceptionDetails"])[:400])
                    if msg.get("id") == mid:
                        if "error" in msg: raise RuntimeError(msg["error"])
                        return msg.get("result", {})
            await send("Runtime.enable"); await send("Log.enable"); await send("Page.enable")
            await send("Page.navigate", url=URL)
            st = None
            for _ in range(80):
                await asyncio.sleep(0.25)
                r = await send("Runtime.evaluate", expression="window.__v3d && window.__v3d.BLST ? JSON.stringify(window.__v3d.BLST) : ''", returnByValue=True)
                st = r["result"].get("value")
                if st and json.loads(st)["state"] in ("ready", "failed", "none"): break
            await asyncio.sleep(1.2)
            r = await send("Runtime.evaluate", expression="JSON.stringify({proto: location.protocol, left: Object.keys(window.__shellB64 || {}).length, ears: (() => { let n = 0; window.__v3d.scene && window.__v3d.scene.traverse(o => { if (o.name === 'shell-ear' && o.visible) n++; }); return n; })()})", returnByValue=True)
            print("BLST", st); print("page", r["result"].get("value"))
            shot = await send("Page.captureScreenshot", format="png")
            Path(out).write_bytes(base64.b64decode(shot["data"]))
        print("\n".join(logs))
    finally:
        proc.terminate()
asyncio.run(main())
