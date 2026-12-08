"""겉 파일(.glb)을 글자로 옮긴 스크립트(.glb.js)를 그 옆에 쓴다.

폴더에서 index.html을 바로 열면(file://) 브라우저가 .glb를 읽지 못하게 막으므로,
쪽 머리의 미리 받기 스크립트가 이 파일을 <script>로 대신 읽는다. 웹 주소(http/https)에서는 쓰이지 않는다.
겉 파일을 새로 구우면(bake_ao.py 뒤) 이 스크립트도 다시 돌린다.

    python tools/glb_to_js.py assets/v3d-blender/host_look26.glb
"""
import base64
import os
import sys

src = sys.argv[1]
name = os.path.basename(src)
with open(src, "rb") as f:
    data = f.read()
out = src + ".js"
with open(out, "w", encoding="ascii", newline="\n") as f:
    f.write("(window.__shellB64=window.__shellB64||{})[%r]='%s';\n" % (name, base64.b64encode(data).decode("ascii")))
print(out, len(data), "->", os.path.getsize(out), "bytes")
