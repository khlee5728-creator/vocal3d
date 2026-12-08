# -*- coding: utf-8 -*-
"""첫 방문(빈 캐시)에서 화면이 뜰 때까지 주 스레드가 무엇에 시간을 쓰는지 본다. 로컬 서버 필요(_common.py 참고). 사용: python cold_profile.py [query]
환경 변수: SHOT=파일(불러오는 중 표시가 뜬 화면을 저장) · XRAY=초(화면이 열리고 그만큼 뒤에 X-ray·자르기·꾸미기를 차례로 해 보며 새로 준비하는 셰이더가 있는지 본다)"""
import asyncio, json, subprocess, time, sys, urllib.request, shutil, collections, os, base64
from pathlib import Path
import websockets
from _common import CHROME, BASE, PROFILE_COLD
PORT = 9348
QUERY = sys.argv[1] if len(sys.argv) > 1 else "look=1,1,1"
PROFILE = PROFILE_COLD
async def main():
    shutil.rmtree(PROFILE, ignore_errors=True)
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", "--window-size=1280,800", "--no-first-run", "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist",
                             "--user-data-dir=" + str(PROFILE), "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try: targets = json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json")); break
            except Exception: time.sleep(0.25)
        page = [t for t in targets if t["type"] == "page"][0]
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=512 * 1024 * 1024) as ws:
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
            await send("Page.enable"); await send("Runtime.enable"); await send("Profiler.enable"); await send("Profiler.setSamplingInterval", interval=500)
            await asyncio.sleep(2.0)      # 브라우저가 막 켜진 직후의 부하는 빼고 잰다
            await send("Page.addScriptToEvaluateOnNewDocument", source="window.__lt = []; try { new PerformanceObserver(l => { for (const e of l.getEntries()) window.__lt.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ entryTypes: ['longtask'] }); } catch (e) {} window.__lp = []; for (const C of [window.WebGL2RenderingContext, window.WebGLRenderingContext]) if (C) { const f = C.prototype.linkProgram; C.prototype.linkProgram = function (p) { window.__lp.push(Math.round(performance.now())); return f.call(this, p); }; }")
            await send("Profiler.start"); t0 = time.time()
            await send("Page.navigate", url=f"{BASE}?{QUERY}&t={int(t0 * 1000)}")
            st = {}; shot = os.environ.get("SHOT")
            for _ in range(300):
                await asyncio.sleep(0.1)
                if shot and (await send("Runtime.evaluate", returnByValue=True, expression="(() => { const l = document.getElementById('loading'); return !!l && l.classList.contains('on') && getComputedStyle(l).opacity > 0.95 && /scaleX[(]0[.][3-9]/.test(l.querySelector('b').style.transform); })()"))["result"].get("value"):
                    Path(shot).write_bytes(base64.b64decode((await send("Page.captureScreenshot", format="png"))["data"])); print("loading indicator captured ->", shot); shot = None
                r = (await send("Runtime.evaluate", returnByValue=True, expression="window.__v3d && window.__v3d.BLST ? JSON.stringify([window.__v3d.BLST, Math.round(performance.now()), performance.getEntriesByType('paint').map(p => [p.name, Math.round(p.startTime)]), performance.getEntriesByType('navigation').map(n => [Math.round(n.responseEnd), Math.round(n.domContentLoadedEventEnd)])]) : ''"))["result"].get("value")
                if r and json.loads(r)[0].get("shown") is not None: await asyncio.sleep(1.2); st = json.loads(r); break
            prof = (await send("Profiler.stop"))["profile"]
            await asyncio.sleep(1.5)
            lp = json.loads((await send("Runtime.evaluate", returnByValue=True, expression="JSON.stringify(window.__lp)"))["result"]["value"])
            print("shader programs linked:", len(lp), "· at ms", lp)
            lt = json.loads((await send("Runtime.evaluate", returnByValue=True, expression="JSON.stringify([window.__lt, window.__v3d.WST, window.__v3d.BLST])"))["result"]["value"])
            print("long tasks [start, ms]:", lt[0], "· sum", sum(d for _, d in lt[0]), "· longest", max([d for _, d in lt[0]] or [0]))
            print("WST", lt[1], "· BLST", lt[2])
            if os.environ.get("XRAY"):      # X-ray를 처음 켤 때: 뒤에서 미리 준비해 둔 덕에 새로 준비하는 셰이더가 없어야 한다
                await asyncio.sleep(float(os.environ["XRAY"]))
                r = (await send("Runtime.evaluate", returnByValue=True, expression="(() => { const n0 = window.__lp.length, t = performance.now(); window.__v3d.setXray(true); window.__v3d.update(performance.now()); const d = performance.now() - t; return JSON.stringify({ linkedBefore: n0, newWhenXrayOn: window.__lp.length - n0, firstXrayFrameMs: Math.round(d), WST: window.__v3d.WST }); })()"))["result"].get("value")
                print("xray:", r)
                r = (await send("Runtime.evaluate", returnByValue=True, awaitPromise=True, expression="""(async () => { const v = window.__v3d, out = {}, step = async (name, f) => { const n0 = window.__lp.length, t = performance.now(); await f(); v.update(performance.now()); out[name] = [window.__lp.length - n0, Math.round(performance.now() - t)]; };
                  await step('xray off', () => v.setXray(false)); await step('cut 120', () => v.setCut(120)); await step('cut 0 (median)', () => v.setCut(0)); await step('xray at median', () => v.setXray(true)); await step('xray off 2', () => v.setXray(false));
                  await step('labels', () => { const b = [...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Labels'); if (b) b.click(); });
                  await step('select p', () => v.select('p')); for (let i = 0; i < 40; i++) { await new Promise(r => setTimeout(r, 50)); v.update(performance.now()); } await step('after p burst', () => {});
                  await step('look 2,2,2', () => v.applyLook([2, 2, 2])); await step('look 3,3,3', () => v.applyLook([3, 3, 3])); await step('look 0,0,4', () => v.applyLook([0, 0, 4])); await step('cut whole', () => v.setCut(999));
                  await step('practice', () => { const b = [...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Practice'); if (b) b.click(); });
                  return JSON.stringify(out); })()"""))["result"].get("value")
                print("later [new programs, ms]:", r)
            print("BLST", st[0], "· now", st[1], "· paint", st[2], "· nav", st[3])
            nodes = {n["id"]: n for n in prof["nodes"]}; dt = prof["timeDeltas"]; self_t = collections.Counter()
            for sid, d in zip(prof["samples"], dt): self_t[sid] += d
            byfn = collections.Counter(); parent = {}
            for n in prof["nodes"]:
                for c in n.get("children", []): parent[c] = n["id"]
            def top_user(nid):      # 가장 가까운 페이지 쪽 함수
                p = nid
                while p in nodes:
                    cf = nodes[p]["callFrame"]
                    if cf.get("url", "").startswith(BASE): return (cf["functionName"] or "(top level)") + " @" + str(cf["lineNumber"] + 1)
                    p = parent.get(p)
                return None
            bypage = collections.Counter()
            for nid, t in self_t.items():
                cf = nodes[nid]["callFrame"]; u = cf.get("url", ""); nm = cf["functionName"] or "(anonymous)"
                byfn[(nm, u.split("/")[-1].split("?")[0][:28])] += t
                bypage[top_user(nid) or ("[" + nm + "]")] += t
            if len(lp) > 6 and st and st[0].get("shown") is not None:      # 셰이더를 맡긴 뒤부터 화면을 열 때까지(기다리는 동안) 주 스레드가 한 일
                w0, w1 = max(lp[5:42] or [0]) * 1000.0, (st[0]["t0"] + st[0]["shown"]) * 1000.0; t = 0.0; win = collections.Counter()
                for sid, d in zip(prof["samples"], dt):
                    t += d
                    if w0 <= t <= w1: cf = nodes[sid]["callFrame"]; win[(cf["functionName"] or "(anonymous)") + " " + cf.get("url", "").split("/")[-1].split("?")[0][:24]] += d
                print("-- while waiting for shaders (%.0f..%.0f ms): " % (w0 / 1000, w1 / 1000) + " · ".join("%s %.0f" % (k, v / 1000) for k, v in win.most_common(7)))
            tot = sum(self_t.values())
            print("total sampled %.0f ms" % (tot / 1000))
            print("-- by function (self time)")
            for (nm, u), t in byfn.most_common(16): print("  %7.0f ms  %s  %s" % (t / 1000, nm, u))
            print("-- by nearest page function (inclusive of library time below it)")
            for k, t in bypage.most_common(16): print("  %7.0f ms  %s" % (t / 1000, k))
    finally:
        proc.terminate()
asyncio.run(main())
