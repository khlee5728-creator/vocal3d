# -*- coding: utf-8 -*-
"""페이지를 헤드리스 Chrome으로 열어 여러 각도의 정지 화면을 저장한다. 사용: python cap_shell.py <shell.glb 이름> <출력 접두어>"""
import asyncio, json, base64, subprocess, time, sys, urllib.request
from pathlib import Path
import websockets
from _common import CHROME, BASE, PROFILE
PORT = 9336
shell, prefix = sys.argv[1], sys.argv[2]
URL = BASE + (f"?shell=assets/v3d-blender/{shell}" if shell != "none" else "?shell=none")
VIEWS = {
  "front": "v.setCut(0); v.setView('front', true);",
  "q": "v.setCut(0); v.setView('q', true);",
  "side": "v.setCut(0); v.setView('side', true);",
  "back": "v.setCut(0); v.setView('q', true); { const c = v.camera, t = v.controls.target; c.position.set(2*t.x - c.position.x, c.position.y, 2*t.z - c.position.z); }",
  "top": "v.setCut(0); v.setView('front', true); { const c = v.camera, t = v.controls.target; const d = c.position.distanceTo(t); c.position.set(t.x - d*0.35, t.y + d*0.85, t.z + d*0.4); }",
  "low": "v.setCut(0); v.setView('q', true); { const c = v.camera, t = v.controls.target; const d = c.position.distanceTo(t); const dx = c.position.x - t.x, dz = c.position.z - t.z, h = Math.hypot(dx, dz); c.position.set(t.x + dx / h * d * 0.9, t.y - d * 0.42, t.z + dz / h * d * 0.9); }",
  "rearlow": "v.setCut(0); v.setView('q', true); { const c = v.camera, t = v.controls.target; const d = c.position.distanceTo(t); const dx = c.position.x - t.x, dz = c.position.z - t.z, h = Math.hypot(dx, dz); c.position.set(t.x - dx / h * d * 0.75, t.y - d * 0.3, t.z + dz / h * d * 0.6); }",
  "sideback": "v.setCut(0); v.setView('side', true); { const c = v.camera, t = v.controls.target; const d = c.position.distanceTo(t); const dx = c.position.x - t.x, dz = c.position.z - t.z; c.position.set(t.x + d * 0.5, t.y - d * 0.1, t.z + (dz > 0 ? 1 : -1) * d * 0.86); }",
  "cut": "v.setCut(100); v.setView('q', true);",
}
async def main():
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", "--window-size=1280,800", "--enable-unsafe-swiftshader", "--no-first-run",
                             "--user-data-dir=" + PROFILE, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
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
            await send("Page.enable"); await send("Runtime.enable")
            await send("Emulation.setDeviceMetricsOverride", width=1280, height=800, deviceScaleFactor=1, mobile=False)
            await send("Page.navigate", url=URL); await asyncio.sleep(3.0)
            for _ in range(80):      # 겉 파일이 올라올 때까지 기다린다(헤드리스는 느려서 정해 둔 시간으로는 바뀌는 순간에 걸린다)
                st = (await send("Runtime.evaluate", returnByValue=True, expression="window.__v3d && window.__v3d.BLST ? window.__v3d.BLST.state : ''"))["result"].get("value")
                if st in ("ready", "failed", "none"): break
                await asyncio.sleep(0.5)
            await asyncio.sleep(2.0)
            for name, js in VIEWS.items():
                await send("Runtime.evaluate", expression="(()=>{const v=window.__v3d;" + js + "v.controls.update();})()")
                await asyncio.sleep(1.5)
                r = await send("Page.captureScreenshot", format="png", clip={"x": 0, "y": 0, "width": 900, "height": 800, "scale": 1})
                Path(f"{prefix}_{name}.png").write_bytes(base64.b64decode(r["data"]))
                if name == "front":
                    r = await send("Runtime.evaluate", returnByValue=True, expression="(()=>{const v=window.__v3d;const cv=document.querySelector('canvas');const b=cv.getBoundingClientRect();return JSON.stringify({pos:v.camera.position.toArray(),tgt:v.controls.target.toArray(),fov:v.camera.fov,aspect:v.camera.aspect,rect:[b.left,b.top,b.width,b.height]})})()")
                    Path(f"{prefix}_cam.json").write_text(r["result"]["value"])
            print("saved", prefix)
    finally:
        proc.terminate()
asyncio.run(main())
