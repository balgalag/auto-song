"""댓글에서 첫 번째 첨부 사진 주소와 노래 태그를 찾아 사진을 내려받는다.

환경변수: COMMENT_BODY, ISSUE_BODY, GH_TOKEN
결과: out/photo.(확장자), GITHUB_OUTPUT에 tag, photo
"""
import os
import re
import sys

import requests

from common import OUT, log, write_output


def main():
    tag = re.search(r"song-tag:\s*(\S+)", os.environ.get("ISSUE_BODY", ""))
    if not tag:
        raise RuntimeError("이 글에서 노래 정보를 찾지 못함")
    body = os.environ.get("COMMENT_BODY", "")
    urls = re.findall(r"!\[[^\]]*\]\((https://[^)\s]+)\)", body) + re.findall(r'<img[^>]+src="(https://[^"]+)"', body)
    if not urls:
        raise RuntimeError("댓글에 사진이 없음 (사진을 첨부해서 다시 댓글을 달아주세요)")

    url = urls[0]
    r = requests.get(url, timeout=120)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
        r = requests.get(url, headers={"Authorization": f"token {os.environ['GH_TOKEN']}"}, timeout=120)
    r.raise_for_status()
    ext = {"image/png": ".png", "image/webp": ".webp"}.get(r.headers.get("content-type", ""), ".jpg")
    OUT.mkdir(exist_ok=True)
    path = OUT / f"photo{ext}"
    path.write_bytes(r.content)
    log(f"사진 받음: {path} ({len(r.content)//1024} KB)")
    write_output("tag", tag.group(1))
    write_output("photo", str(path))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"실패: {e}")
        sys.exit(1)
