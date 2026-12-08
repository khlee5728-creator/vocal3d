# -*- coding: utf-8 -*-
"""접촉 그늘 굽기: 페이지를 헤드리스 Chrome으로 열어 페이지가 계산한 그늘을 읽어 와, 겉 파일(.glb)의 scenes[0].extras.v3dAO 에 넣은 새 파일을 쓴다.
사용: python bake_ao.py <넣기 전 파일 이름> <넣은 뒤 파일 이름>   (둘 다 assets/v3d-blender/ 안. 로컬 서버 필요: _common.py 참고)
머리 모양(살갗 그물)이나 겉(머리카락·깃)을 고치면 다시 구워야 한다. 굽지 않아도 페이지는 맞지 않는 그늘을 버리고 그 자리에서 계산한다."""
import asyncio, json, struct, subprocess, time, sys, urllib.request
from pathlib import Path
import websockets
from _common import MODELS as DIR, CHROME, BASE, PROFILE
PORT = 9343
src, dst = sys.argv[1], sys.argv[2]
URL = BASE + "?shell=assets/v3d-blender/" + src + "&aobake=0&look=1,1,0&t=" + str(int(time.time()))
async def dump():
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
            await send("Page.navigate", url=URL)
            for _ in range(80):
                await asyncio.sleep(0.5)
                r = await send("Runtime.evaluate", returnByValue=True, expression="window.__v3d && window.__v3d.BLST ? window.__v3d.BLST.state : ''")
                st = r["result"].get("value")
                if st in ("ready", "failed"): break
            assert st == "ready", "shell did not load: " + str(st)
            r = await send("Runtime.evaluate", returnByValue=True, expression="window.__v3d.blBakeDump()")
            return json.loads(r["result"]["value"])
    finally:
        proc.terminate()
d = asyncio.run(dump()); info, ao = d["info"], d["v3dAO"]
print("page:", info, "| grid %dx%d · samples %d" % (ao["nr"], ao["nc"], len(ao["idx"])))
assert info["n0"] > 1000, "start-pose normals are empty"
assert isinstance(info["how"], (int, float)), "the page did not compute the shade itself: " + str(info["how"])
b = (DIR / src).read_bytes(); assert b[:4] == b"glTF"
n = struct.unpack("<I", b[12:16])[0]; assert b[16:20] == b"JSON"; j = json.loads(b[20:20 + n]); rest = b[20 + n:]
sc = j["scenes"][j.get("scene", 0)]; sc.setdefault("extras", {})["v3dAO"] = ao
js = json.dumps(j, separators=(",", ":")).encode("utf-8"); js += b" " * (-len(js) % 4)
out = b"glTF" + struct.pack("<II", 2, 12 + 8 + len(js) + len(rest)) + struct.pack("<I", len(js)) + b"JSON" + js + rest
(DIR / dst).write_bytes(out)
print("wrote", dst, len(out), "bytes (was %d)" % len(b))
