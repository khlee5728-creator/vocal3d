# -*- coding: utf-8 -*-
"""꾸미기 아이템 확인용 캡처. 사용: python cap_acc.py <출력 접두어> <주소 뒤에 붙일 질의(예: look=1,1,1&shell=none)> [화면 이름들, 쉼표로]
화면: front · q · side · back · xq(X-ray, 비스듬히) · cutq(반쯤 자름, 비스듬히). 페이지를 헤드리스 Chrome으로 연다(로컬 서버 필요: _common.py 참고)."""
import asyncio, json, base64, subprocess, time, sys, urllib.request
from pathlib import Path
import websockets
from _common import CHROME, BASE, PROFILE
PORT = 9351
prefix, query = sys.argv[1], sys.argv[2]
want = sys.argv[3].split(",") if len(sys.argv) > 3 else ["front", "q", "side"]
import os
PAGE = os.environ.get("V3D_PAGE", "")      # 다른 사본과 견줄 때: V3D_PAGE=파일이름(저장소 폴더 안)
URL = BASE + PAGE + "?" + query + "&t=" + str(int(time.time()))
VIEWS = {
  "front": "v.setXray(false); v.setCut(0); v.setView('front', true);",
  "q": "v.setXray(false); v.setCut(0); v.setView('q', true);",
  "side": "v.setXray(false); v.setCut(0); v.setView('side', true);",
  "back": "v.setXray(false); v.setCut(0); v.setView('q', true); { const c = v.camera, t = v.controls.target; c.position.set(2*t.x - c.position.x, c.position.y, 2*t.z - c.position.z); }",
  "xq": "v.setCut(0); v.setXray(true); v.setView('q', true);",
  "cutq": "v.setXray(false); v.setCut(50); v.setView('q', true);",
  "cut25q": "v.setXray(false); v.setCut(25); v.setView('q', true);",
  "cut75q": "v.setXray(false); v.setCut(75); v.setView('q', true);",
  "cut100q": "v.setXray(false); v.setCut(100); v.setView('q', true);",
  "cut100side": "v.setXray(false); v.setCut(100); v.setView('side', true);",
  "cut50top": "v.setXray(false); v.setCut(50); v.setView('q', true); { const c = v.camera, t = v.controls.target; const d = c.position.distanceTo(t); c.position.set(t.x - d*0.25, t.y + d*0.75, t.z + d*0.6); }",
  "cut50back": "v.setXray(false); v.setCut(50); v.setView('q', true); { const c = v.camera, t = v.controls.target; c.position.set(2*t.x - c.position.x, c.position.y, c.position.z); }",
  "xcutq": "v.setCut(50); v.setXray(true); v.setView('q', true);",
  "ear1": "v.setXray(false); v.setCut(0); v.setView('side', true); { let e = null; let top = v.head; while (top.parent) top = top.parent; top.updateMatrixWorld(true); top.traverse(o => { if (o.isMesh && o.visible && (o.material === v.mat.ear || /shell-ear/.test(o.name))) { o.geometry.computeBoundingBox(); const c = o.geometry.boundingBox.getCenter(v.camera.position.clone()); o.localToWorld(c); if (c.z > 0 && !e) e = c; } }); if (e) { v.controls.target.copy(e); v.camera.position.set(e.x + (0), e.y + (0), e.z + (425)); } }",
  "ear2": "v.setXray(false); v.setCut(0); v.setView('side', true); { let e = null; let top = v.head; while (top.parent) top = top.parent; top.updateMatrixWorld(true); top.traverse(o => { if (o.isMesh && o.visible && (o.material === v.mat.ear || /shell-ear/.test(o.name))) { o.geometry.computeBoundingBox(); const c = o.geometry.boundingBox.getCenter(v.camera.position.clone()); o.localToWorld(c); if (c.z > 0 && !e) e = c; } }); if (e) { v.controls.target.copy(e); v.camera.position.set(e.x + (-300), e.y + (30), e.z + (300)); } }",
  "ear3": "v.setXray(false); v.setCut(0); v.setView('side', true); { let e = null; let top = v.head; while (top.parent) top = top.parent; top.updateMatrixWorld(true); top.traverse(o => { if (o.isMesh && o.visible && (o.material === v.mat.ear || /shell-ear/.test(o.name))) { o.geometry.computeBoundingBox(); const c = o.geometry.boundingBox.getCenter(v.camera.position.clone()); o.localToWorld(c); if (c.z > 0 && !e) e = c; } }); if (e) { v.controls.target.copy(e); v.camera.position.set(e.x + (320), e.y + (40), e.z + (280)); } }",
  "ear4": "v.setXray(false); v.setCut(0); v.setView('side', true); { let e = null; let top = v.head; while (top.parent) top = top.parent; top.updateMatrixWorld(true); top.traverse(o => { if (o.isMesh && o.visible && (o.material === v.mat.ear || /shell-ear/.test(o.name))) { o.geometry.computeBoundingBox(); const c = o.geometry.boundingBox.getCenter(v.camera.position.clone()); o.localToWorld(c); if (c.z > 0 && !e) e = c; } }); if (e) { v.controls.target.copy(e); v.camera.position.set(e.x + (425), e.y + (70), e.z + (30)); } }",
  "ear5": "v.setXray(false); v.setCut(0); v.setView('side', true); { let e = null; let top = v.head; while (top.parent) top = top.parent; top.updateMatrixWorld(true); top.traverse(o => { if (o.isMesh && o.visible && (o.material === v.mat.ear || /shell-ear/.test(o.name))) { o.geometry.computeBoundingBox(); const c = o.geometry.boundingBox.getCenter(v.camera.position.clone()); o.localToWorld(c); if (c.z > 0 && !e) e = c; } }); if (e) { v.controls.target.copy(e); v.camera.position.set(e.x + (-415), e.y + (0), e.z + (110)); } }",
  "gl1": "v.setXray(false); v.setCut(0); v.setView('front', true); { const t = v.controls.target, c = v.camera.position, d = c.clone().sub(t); c.copy(t).add(d.multiplyScalar(0.5)); }",
  "gl2": "v.setXray(false); v.setCut(0); v.setView('q', true); { const t = v.controls.target, c = v.camera.position, d = c.clone().sub(t); c.copy(t).add(d.multiplyScalar(0.5)); }",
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
            i = 0; logs = []
            async def send(method, **params):
                nonlocal i
                i += 1; mid = i
                await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
                while True:
                    msg = json.loads(await ws.recv())
                    if msg.get("method") == "Runtime.consoleAPICalled":
                        logs.append(msg["params"]["type"] + ": " + " ".join(str(a.get("value", a.get("description", ""))) for a in msg["params"]["args"])[:300])
                    if msg.get("method") == "Runtime.exceptionThrown":
                        logs.append("exception: " + json.dumps(msg["params"]["exceptionDetails"])[:400])
                    if msg.get("id") == mid:
                        if "error" in msg: raise RuntimeError(msg["error"])
                        return msg.get("result", {})
            await send("Page.enable"); await send("Runtime.enable")
            await send("Emulation.setDeviceMetricsOverride", width=1280, height=800, deviceScaleFactor=1, mobile=False)
            await send("Page.navigate", url=URL); await asyncio.sleep(3.0)
            st = ""
            for _ in range(80):
                st = (await send("Runtime.evaluate", returnByValue=True, expression="window.__v3d && window.__v3d.BLST ? window.__v3d.BLST.state : ''"))["result"].get("value")
                if st in ("ready", "failed", "none"): break
                await asyncio.sleep(0.5)
            await asyncio.sleep(2.0)
            for name in want:
                await send("Runtime.evaluate", expression="(()=>{const v=window.__v3d;" + VIEWS[name] + "v.controls.update();})()")
                await asyncio.sleep(1.8)
                r = await send("Page.captureScreenshot", format="png", clip={"x": 0, "y": 0, "width": 900, "height": 800, "scale": 1})
                Path(f"{prefix}_{name}.png").write_bytes(base64.b64decode(r["data"]))
            print("saved", prefix, "state", st, "|", " || ".join(l for l in logs if "blender shell" in l or l.startswith(("error", "exception")))[:600])
    finally:
        proc.terminate()
asyncio.run(main())
