# -*- coding: utf-8 -*-
"""
페이지가 코드로 그리는 모형(머리카락·옷·깃 + 맞춰 볼 참고용 살갗·귀 등 ref_*)을 GLB로 내보낸다: blender_host_look.py 의 입력이 된다.
헤드리스 Chrome을 DevTools 프로토콜로 제어한다(capture_vocal3d.py와 같은 방식).
로컬 서버가 떠 있어야 한다(_common.py 참고).
사용: python tools/export_v3d_glb.py [출력 경로]      기본: tools/out/head_base.glb
"""
import asyncio, json, base64, subprocess, time, sys, urllib.request
from pathlib import Path
import websockets

from _common import ROOT, CHROME, BASE, PROFILE
PORT = 9335
URL = BASE + "?shell=none"      # 코드로 그린 모습을 내보낸다(블렌더로 만든 겉을 올리지 않은 채)


async def main(out):
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", "--window-size=1280,800",
                             "--enable-unsafe-swiftshader", "--no-first-run",
                             "--user-data-dir=" + PROFILE, "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                targets = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json")); break
            except Exception:
                time.sleep(0.25)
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
                        if "error" in msg:
                            raise RuntimeError(msg["error"])
                        return msg.get("result", {})

            await send("Page.enable"); await send("Runtime.enable")
            await send("Page.navigate", url=URL); await asyncio.sleep(5.0)
            r = await send("Runtime.evaluate", expression="window.__v3d.exportB64()", awaitPromise=True, returnByValue=True)
            if "exceptionDetails" in r:
                raise RuntimeError(r["exceptionDetails"])
            data = base64.b64decode(r["result"]["value"])
            out.write_bytes(data)
            print("saved", out, f"{len(data) / 1024:.0f} KB")
    finally:
        proc.terminate()


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tools" / "out" / "head_base.glb"))
