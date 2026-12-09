# -*- coding: utf-8 -*-
"""화면 크기별 전체 점검. 사용: python tools/qa_sweep.py [화면 이름들, 쉼표로] [주소 뒤에 붙일 질의]
화면: desktop · laptop · embed(강의 슬라이드 안) · tablet · phone · phoneL(가로) · small
하는 일: 첫 화면 → 모든 소리 한 번씩 → View 탭(시점·X-ray·라벨·자르기) → Practice(시작 카드 · 문제 · 답 · 보상 · 결과).
단계마다 그림을 tools/out/qa/ 에 남기고, 오류(콘솔·예외) · 화면 밖으로 나간 단추 · 잘린 글자 · 서로 겹친 조각을 적어 준다.
로컬 서버 필요(_common.py 참고). 도구 전용 빈 프로필로 열므로 내 브라우저의 진행 기록과 무관하다."""
import asyncio, json, base64, subprocess, time, sys, shutil, urllib.request
import websockets
from _common import OUT, CACHE, CHROME, BASE

PORT = 9362
VP = {"desktop": (1280, 800, 1, False), "laptop": (1366, 650, 1, False), "embed": (1100, 560, 1, False), "tablet": (768, 1024, 2, True),
      "phone": (390, 844, 2, True), "phoneL": (844, 390, 2, True), "small": (360, 640, 2, True)}
want = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else list(VP)
query = sys.argv[2] if len(sys.argv) > 2 else ""
QA = OUT / "qa"; QA.mkdir(parents=True, exist_ok=True)

CHECK = r"""
(() => { const W = innerWidth, H = innerHeight, out = [], de = document.documentElement;
  const nm = e => (e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.className && e.className.baseVal === undefined ? '.' + String(e.className).trim().split(/\s+/).join('.') : '')) + ' "' + (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 22) + '"';
  const vis = e => { for (let p = e; p && p !== document; p = p.parentElement) { const s = getComputedStyle(p); if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return false; } const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const scroller = e => { for (let p = e.parentElement; p; p = p.parentElement) { const s = getComputedStyle(p); if (/(auto|scroll)/.test(s.overflowY) && p.scrollHeight > p.clientHeight + 1) return p; } return null; };
  if (de.scrollWidth > W + 1) out.push('page wider than the screen: ' + de.scrollWidth + ' > ' + W);
  if (de.scrollHeight > H + 1) out.push('page taller than the screen: ' + de.scrollHeight + ' > ' + H);
  const coarse = matchMedia('(pointer: coarse)').matches;
  for (const e of document.querySelectorAll('button, a, input, h1, h2, .now, #nowMain, .voice, .front, .hint, .qfb, .gnum, .gprog, .note, .foot')) { if (!vis(e)) continue; const r = e.getBoundingClientRect(), sc = scroller(e);
    if (r.left < -1 || r.right > W + 1) out.push('off the screen sideways: ' + nm(e) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
    if (!sc && (r.top < -1 || r.bottom > H + 1)) out.push('off the screen vertically: ' + nm(e) + ' ' + Math.round(r.top) + '..' + Math.round(r.bottom));
    if (sc) { const q = sc.getBoundingClientRect(); if (r.left < q.left - 1 || r.right > q.right + 1) out.push('wider than its box: ' + nm(e)); }
    const cs = getComputedStyle(e); if (cs.overflowX !== 'visible' && e.scrollWidth > e.clientWidth + 1) out.push('text cut: ' + nm(e) + ' ' + e.scrollWidth + ' > ' + e.clientWidth);
    if (coarse && /^(BUTTON|A|INPUT)$/.test(e.tagName) && !e.disabled && !e.closest('.foot') && Math.min(r.width, r.height) < 30) out.push('small touch target: ' + nm(e) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }
  const boxes = ['#nowMain', '.voice', '.front', '.hint', '.modebar', '#ghud', '#gtools', '#dock', '#host', '#bubble.on', '#loading.on'].map(s => document.querySelector(s)).filter(e => e && vis(e));
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) { const a = boxes[i], b = boxes[j]; if (a.contains(b) || b.contains(a)) continue; const p = a.getBoundingClientRect(), q = b.getBoundingClientRect();
    const w = Math.min(p.right, q.right) - Math.max(p.left, q.left), h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top); if (w > 2 && h > 2) out.push('overlap: ' + nm(a) + ' × ' + nm(b) + ' ' + Math.round(w) + 'x' + Math.round(h)); }
  return out; })()
"""
SEL = "window.__v3d.select"      # 기호로 고른다
STEPS = [("01_home", "", 0.3),
         ("02_p", SEL + "('p')", 1.2), ("03_th", SEL + "('θ')", 1.2), ("04_r", SEL + "('r')", 1.2), ("05_ng", SEL + "('ŋ')", 1.2), ("06_i", "document.querySelector('#tabs [data-tab=vows]').click();" + SEL + "('i')", 1.2),
         ("07_view", "document.querySelector('#tabs [data-tab=view]').click()", 0.5),
         ("08_q_labels", "document.querySelector('[data-view=q]').click(); document.getElementById('tags').click()", 1.6),
         ("09_xray", "document.getElementById('xray').click()", 1.2),
         ("10_front_cut50", "document.getElementById('xray').click(); document.getElementById('tags').click(); document.querySelector('[data-view=front]').click(); { const c = document.getElementById('cut'); c.value = 50; c.dispatchEvent(new Event('input', { bubbles: true })); }", 1.6),
         ("11_lobby", "{ const c = document.getElementById('cut'); c.value = 100; c.dispatchEvent(new Event('input', { bubbles: true })); } document.querySelector('[data-view=side]').click(); document.querySelector('[data-mode=practice]').click()", 1.4),
         ("12_question", "document.getElementById('gStart').click()", 1.6),
         ("13_answer", "document.querySelector('#qOpts .qopt').click()", 1.4),
         ("14_tools", "document.getElementById('gView').click()", 0.8),
         ("15_rewards", "document.getElementById('gView').click(); document.getElementById('gRank').click()", 0.8),
         ("16_result", "document.getElementById('gRewClose').click(); (async () => { for (let i = 0; i < 14 && document.getElementById('gResult').hidden; i++) { document.getElementById('qNext').click(); await new Promise(r => setTimeout(r, 60)); } })()", 2.2),
         ("17_back", "document.querySelector('[data-mode=explore]').click(); document.querySelector('#tabs [data-tab=cons]').click()", 1.2)]


async def run(name):
    w, h, dpr, mob = VP[name]; prof = CACHE / "profile_qa"; shutil.rmtree(prof, ignore_errors=True); bad = []
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--window-size={w},{h}", "--hide-scrollbars", "--no-first-run", "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist",
                             "--user-data-dir=" + str(prof), "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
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
                    msg = json.loads(await ws.recv()); m = msg.get("method"); p = msg.get("params", {})
                    if m == "Runtime.consoleAPICalled" and p["type"] in ("error", "warning"): logs.append(p["type"] + ": " + " ".join(str(a.get("value", a.get("description", ""))) for a in p["args"])[:300])
                    elif m == "Runtime.exceptionThrown": logs.append("exception: " + json.dumps(p["exceptionDetails"].get("exception", p["exceptionDetails"]), ensure_ascii=False)[:400])
                    elif m == "Log.entryAdded" and p["entry"]["level"] == "error": logs.append("log: " + p["entry"]["text"][:200] + " " + p["entry"].get("url", "")[-60:])
                    if msg.get("id") == mid:
                        if "error" in msg: raise RuntimeError(msg["error"])
                        return msg.get("result", {})
            async def ev(js, wait=False):
                r = await send("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=wait)
                if "exceptionDetails" in r: logs.append("exception in step: " + json.dumps(r["exceptionDetails"].get("exception", {}).get("description", r["exceptionDetails"].get("text", "")), ensure_ascii=False)[:300])
                return r
            await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable")
            await send("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=dpr, mobile=mob)
            if mob: await send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
            await send("Page.navigate", url=BASE + ("?" + query if query else "")); st = ""
            for _ in range(80):
                await asyncio.sleep(0.4); st = (await ev("window.__v3d && window.__v3d.BLST ? window.__v3d.BLST.state : ''"))["result"].get("value")
                if st in ("ready", "failed", "none"): break
            if st != "ready": bad.append(f"model state: {st!r}")
            await ev("document.fonts.ready.then(() => 1)", True); await asyncio.sleep(1.0)
            for step, js, wait in STEPS:
                if js: await ev("(() => {" + js + "})()", True)
                await asyncio.sleep(wait)
                if step == "02_p":      # 모든 소리를 한 번씩 고른다(오류가 나는 소리가 없는지)
                    r = await ev("(async () => { const v = window.__v3d, bad = []; for (const s of v.ALL) { try { v.select(s.sym); if (document.getElementById('sym').textContent !== s.sym) bad.push(s.sym + ': panel shows ' + document.getElementById('sym').textContent); } catch (e) { bad.push(s.sym + ': ' + e.message); } await new Promise(r => setTimeout(r, 350)); } v.select('p'); return bad; })()", True)
                    bad += ["select " + b for b in (r["result"].get("value") or [])]; await asyncio.sleep(1.2)
                r = await ev(CHECK); found = r["result"].get("value")
                if found is None: bad.append(f"{step}: check failed {json.dumps(r)[:200]}")
                else: bad += [f"{step}: {f}" for f in found]
                png = (await send("Page.captureScreenshot", format="png"))["data"]; (QA / f"{name}_{step}.png").write_bytes(base64.b64decode(png))
            bad += [f"console {l}" for l in dict.fromkeys(logs)]
    finally:
        proc.terminate(); time.sleep(0.6)
    return bad


async def main():
    total = 0
    for name in want:
        bad = await run(name); total += len(bad); w, h, dpr, mob = VP[name]
        sys.stdout.buffer.write((f"== {name} {w}x{h}{' touch' if mob else ''}: " + ("no problems found" if not bad else f"{len(bad)} to look at") + "\n" + "".join("   " + b + "\n" for b in bad)).encode("utf-8", "replace"))
    sys.stdout.buffer.write(f"pictures: {QA}\n".encode("utf-8", "replace")); sys.exit(1 if total else 0)

asyncio.run(main())
