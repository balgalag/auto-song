"""완성된 영상 정보를 Make.com 웹훅으로 보내 유튜브 업로드를 시작한다."""
import json
import os
import pathlib
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
meta = json.loads((ROOT / "out" / "meta.json").read_text(encoding="utf-8"))
repo = os.environ["GITHUB_REPOSITORY"]
tag = sys.argv[1]

payload = {
    **meta,
    "tags_csv": ",".join(meta["tags"]),
    "video_url": f"https://github.com/{repo}/releases/download/{tag}/video.mp4",
}
r = requests.post(os.environ["MAKE_WEBHOOK_URL"], json=payload, timeout=60)
print(f"Make 응답 {r.status_code}: {r.text[:200]}")
r.raise_for_status()
