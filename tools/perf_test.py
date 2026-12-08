# -*- coding: utf-8 -*-
"""페이지의 받는 용량 · 뜨는 시간 · 실행 중 부하를 잰다. 로컬 서버 필요(_common.py 참고).
사용: python perf_test.py [gpu|soft]   (gpu: 이 컴퓨터의 그래픽 장치로, soft: 소프트웨어 그리기로)
- 통신 속도를 낮춰 가며(제한 없음 · 빠른 4G · 느린 4G) 캐시 없이 열어, 겉(블렌더 파일)이 올라올 때까지의 시간과 받은 바이트를 적는다.
- 올라온 뒤에는 화면 한 장을 그리는 데 드는 시간(JS + 그리기 명령 + gl.finish)을 상태별로 재고, CPU를 4배·6배 느리게 해서도 잰다.
주의: 로컬 서버는 압축해 보내지 않는다(깃허브 페이지는 HTML·JS를 gzip으로 보낸다). 받은 바이트의 HTML 몫은 실제보다 크게 나온다."""
import asyncio, json, subprocess, time, sys, urllib.request, shutil
from pathlib import Path
import websockets
from _common import CHROME, BASE, PROFILE_COLD
PORT = 9347
MODE = sys.argv[1] if len(sys.argv) > 1 else "gpu"
QUERY = sys.argv[2] if len(sys.argv) > 2 else "look=1,1,4"
PROFILE = PROFILE_COLD
NETS = [("no limit", None), ("fast 4G (9 Mbps, 60 ms)", (9e6 / 8, 1.5e6 / 8, 60)), ("slow 4G (1.6 Mbps, 150 ms)", (1.6e6 / 8, 0.75e6 / 8, 150))]
MEASURE = r"""
(async () => {
  const v = window.__v3d, cv = document.querySelector('canvas'), gl = cv.getContext('webgl2') || cv.getContext('webgl');
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const out = { gpu: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '?', canvas: [cv.width, cv.height], css: [cv.clientWidth, cv.clientHeight], dpr: devicePixelRatio, heapMB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null, states: {} };
  let calls = 0, tris = 0; const de = gl.drawElements.bind(gl), da = gl.drawArrays.bind(gl);
  gl.drawElements = (m, c, t, o) => { calls++; tris += c / 3; return de(m, c, t, o); }; gl.drawArrays = (m, f, c) => { calls++; tris += c / 3; return da(m, f, c); };
  const one = (name, setup) => { setup(); v.controls.update(); for (let i = 0; i < 5; i++) { v.update(performance.now()); gl.finish(); }
    calls = tris = 0; v.update(performance.now()); const c1 = calls, t1 = Math.round(tris);
    const ts = []; for (let i = 0; i < 40; i++) { const a = performance.now(); v.update(a + i * 16.7); gl.finish(); ts.push(performance.now() - a); } ts.sort((a, b) => a - b);
    out.states[name] = { calls: c1, tris: t1, ms_median: +ts[20].toFixed(2), ms_p90: +ts[36].toFixed(2) }; };
  one('whole head, 3/4', () => { v.setXray(false); v.setCut(0); v.setView('q', true); });
  one('cut in half, side', () => { v.setXray(false); v.setCut(100); v.setView('side', true); });
  one('x-ray, 3/4', () => { v.setCut(0); v.setXray(true); v.setView('q', true); });
  one('whole head, speaking s', () => { v.setXray(false); v.setCut(0); v.setView('q', true); v.select('s'); });
  gl.drawElements = de; gl.drawArrays = da;
  // 실제 화면 주기(rAF 간격): 2초
  const fr = []; await new Promise(res => { let last = 0, t0 = performance.now(); const f = t => { if (last) fr.push(t - last); last = t; if (t - t0 < 2000) requestAnimationFrame(f); else res(); }; requestAnimationFrame(f); });
  fr.sort((a, b) => a - b); out.raf = { n: fr.length, median: fr.length ? +fr[fr.length >> 1].toFixed(1) : null, p95: fr.length ? +fr[Math.floor(fr.length * 0.95)].toFixed(1) : null, worst: fr.length ? +fr[fr.length - 1].toFixed(1) : null };
  return JSON.stringify(out);
})()
"""
async def main():
    shutil.rmtree(PROFILE, ignore_errors=True)
    flags = ["--enable-unsafe-swiftshader"] if MODE == "soft" else ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", "--window-size=1280,800", "--no-first-run", "--enable-precise-memory-info",
                             "--user-data-dir=" + str(PROFILE), *flags, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try: targets = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json")); break
            except Exception: time.sleep(0.25)
        page = [t for t in targets if t["type"] == "page"][0]
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=256 * 1024 * 1024) as ws:
            i = 0; reqs = {}; done = {}
            async def send(method, **params):
                nonlocal i
                i += 1; mid = i
                await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
                while True:
                    msg = json.loads(await ws.recv()); m = msg.get("method"); p = msg.get("params", {})
                    if m == "Network.requestWillBeSent": reqs[p["requestId"]] = p["request"]["url"]
                    elif m == "Network.loadingFinished": done[p["requestId"]] = p["encodedDataLength"]
                    if msg.get("id") == mid:
                        if "error" in msg: raise RuntimeError(msg["error"])
                        return msg.get("result", {})
            ev = lambda expr, **k: send("Runtime.evaluate", expression=expr, returnByValue=True, **k)
            await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", cacheDisabled=True)
            await send("Emulation.setDeviceMetricsOverride", width=1280, height=800, deviceScaleFactor=1, mobile=False)
            for name, net in NETS:
                reqs.clear(); done.clear()
                if net: await send("Network.emulateNetworkConditions", offline=False, downloadThroughput=net[0], uploadThroughput=net[1], latency=net[2])
                else: await send("Network.emulateNetworkConditions", offline=False, downloadThroughput=-1, uploadThroughput=-1, latency=0)
                await send("Page.navigate", url="about:blank"); await asyncio.sleep(0.3)
                t0 = time.time(); await send("Page.navigate", url=f"{BASE}?{QUERY}&t={int(t0 * 1000)}")
                st = {}; shown = None
                for _ in range(400):
                    await asyncio.sleep(0.1)
                    r = (await ev("window.__v3d && window.__v3d.BLST ? JSON.stringify([window.__v3d.BLST, document.querySelector('canvas').style.opacity, Math.round(performance.now())]) : ''"))["result"].get("value")
                    if not r: continue
                    st, op, now = json.loads(r)
                    if shown is None and op in ("1", ""): shown = now
                    if st.get("state") in ("ready", "failed", "none"): break
                await asyncio.sleep(1.5)
                by = {}
                for rid, n in done.items():
                    u = reqs.get(rid, "?"); k = "three.js + loaders (CDN)" if "jsdelivr" in u and "draco" not in u else "draco decoder (CDN)" if "draco" in u else "fonts" if "fonts.g" in u else "model .glb" if u.split("?")[0].endswith(".glb") else "page html" if "vocal3d.html" in u else "pictures (webp)" if ".webp" in u else "other"
                    by[k] = by.get(k, 0) + n
                print(f"[{name}] state {st.get('state')} · model on screen at {st.get('ms')} ms after script start (fallback shown first: {st.get('fbms')}) · first picture at {shown} ms since navigation · parse {st.get('parse')} ms")
                print("   received:", " · ".join(f"{k} {v / 1024:.0f} KB" for k, v in sorted(by.items(), key=lambda x: -x[1])), f"· total {sum(by.values()) / 1024:.0f} KB in {len(done)} requests")
            await send("Network.emulateNetworkConditions", offline=False, downloadThroughput=-1, uploadThroughput=-1, latency=0)
            for rate in (1, 4, 6):
                await send("Emulation.setCPUThrottlingRate", rate=rate)
                r = (await ev(MEASURE, awaitPromise=True))["result"].get("value"); o = json.loads(r)
                if rate == 1: print("GPU:", o["gpu"], "· canvas", o["canvas"], "· JS heap", o["heapMB"], "MB")
                print(f"[CPU x{rate} slower] frame interval median {o['raf']['median']} ms · p95 {o['raf']['p95']} · worst {o['raf']['worst']} ({o['raf']['n']} frames in 2 s)")
                for k, s in o["states"].items(): print(f"   {k}: {s['calls']} draw calls · {s['tris']:,} triangles · one frame {s['ms_median']} ms (p90 {s['ms_p90']})")
            await send("Emulation.setCPUThrottlingRate", rate=1)
            # 휴대폰 크기(375x812, 화소 비율 3)
            await send("Emulation.setDeviceMetricsOverride", width=375, height=812, deviceScaleFactor=3, mobile=True)
            await send("Page.navigate", url=f"{BASE}?{QUERY}&t=m{int(time.time())}")
            for _ in range(100):
                await asyncio.sleep(0.2)
                if (await ev("window.__v3d && window.__v3d.BLST ? window.__v3d.BLST.state : ''"))["result"].get("value") in ("ready", "failed", "none"): break
            await asyncio.sleep(1.0); await send("Emulation.setCPUThrottlingRate", rate=4)
            o = json.loads((await ev(MEASURE, awaitPromise=True))["result"].get("value"))
            print(f"[phone size 375x812 @3x, CPU x4 slower] canvas {o['canvas']} · frame interval median {o['raf']['median']} ms · p95 {o['raf']['p95']}")
            for k, s in o["states"].items(): print(f"   {k}: {s['calls']} draw calls · {s['tris']:,} triangles · one frame {s['ms_median']} ms (p90 {s['ms_p90']})")
    finally:
        proc.terminate()
asyncio.run(main())
