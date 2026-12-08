# -*- coding: utf-8 -*-
"""도구들이 함께 쓰는 자리와 주소.
페이지를 여는 도구는 저장소 폴더를 띄운 로컬 서버가 있어야 한다:  python -m http.server 8131  (저장소 폴더에서)
환경 변수: V3D_URL(페이지 주소, 기본 http://localhost:8131/) · CHROME(크롬 실행 파일의 자리)"""
import os, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # 저장소 폴더
MODELS = ROOT / "assets" / "v3d-blender"            # 페이지가 읽는 모형 파일
OUT = ROOT / "tools" / "out"                        # 도구가 내는 그림(저장소에 올리지 않는다)
CACHE = ROOT / "tools" / ".cache"                   # 도구 전용 크롬 프로필(저장소에 올리지 않는다)
BASE = os.environ.get("V3D_URL", "http://localhost:8131/")
PROFILE = str(CACHE / "profile")                    # 캡처용: 내 브라우저의 진행 기록과 따로 논다
PROFILE_COLD = CACHE / "profile_cold"               # 첫 방문 측정용: 잴 때마다 비운다


def _chrome():
    c = os.environ.get("CHROME")
    if c:
        return c
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if p and os.path.exists(p):
            return p
    for n in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if shutil.which(n):
            return shutil.which(n)
    raise SystemExit("Chrome not found: set the CHROME environment variable to its path")


CHROME = _chrome()
OUT.mkdir(parents=True, exist_ok=True); CACHE.mkdir(parents=True, exist_ok=True)
