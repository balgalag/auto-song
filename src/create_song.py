"""1단계 (3일마다 자동): 주제 → 가사 → 노래 생성.

결과물: out/song.mp3, out/plan.json, out/issue.md (사진 요청 알림 내용), history.json 갱신
"""
import base64
import datetime
import json
import os
import random
import re
import sys

import requests

from common import CFG, KST, OUT, load_history, log, save_history, write_output


def is_due(history):
    if os.environ.get("FORCE_RUN") == "true" or not history:
        return True
    last = datetime.date.fromisoformat(history[-1]["date"])
    return (datetime.datetime.now(KST).date() - last).days >= CFG["interval_days"]


def ask_gemini_text(prompt):
    key = os.environ.get("GEMINI_TEXT_API_KEY") or os.environ["GEMINI_API_KEY"]
    last = None
    for model in CFG["gemini_text_models"]:
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=300,
        )
        if r.status_code == 200:
            parts = r.json()["candidates"][0]["content"]["parts"]
            log(f"가사 모델: {model}")
            return "".join(p.get("text", "") for p in parts)
        last = f"{model} → {r.status_code}: {r.text[:200]}"
        log(f"가사 모델 실패, 다음 모델 시도: {last}")
    raise RuntimeError(f"Gemini 가사 생성 실패: {last}")


def ask_claude(prompt):
    from anthropic import Anthropic

    msg = Anthropic().messages.create(
        model=CFG["claude_model"], max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in msg.content if b.type == "text")


def ask_lyricist(prompt):
    if CFG.get("lyrics_provider", "gemini") == "claude":
        return ask_claude(prompt)
    return ask_gemini_text(prompt)


def requested_topic():
    """새 글 제목 '노래 - 첫눈 오는 공방' → '첫눈 오는 공방'"""
    title = os.environ.get("REQUEST_TITLE", "").strip()
    if not title:
        return ""
    return re.sub(r"^.*?노래\s*(만들어\s*줘|만들기|요청)?\s*[-:·,~]*\s*", "", title, count=1).strip()


def plan_song(history):
    recent = [h["topic"] for h in history[-30:]]
    theme = random.choice(CFG["theme_pool"])
    wish = requested_topic()
    if wish:
        theme = f"{wish} (사용자가 직접 요청한 주제 — 반드시 이 주제로 쓸 것)"
    today = datetime.datetime.now(KST).strftime("%Y년 %m월 %d일")
    prompt = f"""너는 유튜브 노래 채널의 작사가이자 기획자다.
채널 콘셉트: {CFG['channel_concept']}
오늘 날짜: {today} (계절감을 반영해도 좋다)
이번 곡의 큰 테마: {theme}
최근에 이미 쓴 주제(겹치지 말 것): {recent}

규칙:
- 완전히 새로 쓴 한국어 가사. 기존 노래 가사·제목·실존 가수 이름을 쓰거나 흉내 내지 말 것.
- 약 {CFG['song_seconds']}초 분량: [Verse] 4줄 + [Chorus] 4줄 + [Outro] 2줄 정도. 한 줄은 짧고 부르기 쉽게.
- 후렴에 한 번 들으면 기억나는 반복 구절 하나.
- music_style은 영어로, 장르·악기·템포·보컬 성별/톤을 구체적으로 (가수 이름 금지).
- photo_ideas: 이 노래 영상 배경으로 어울릴 사진 아이디어 3개 (한국어, 구체적인 장면 묘사. 예: "창밖으로 눈이 내리는 작은 작업실").

아래 JSON만 출력:
{{"topic": "주제 한 줄", "title": "유튜브 제목(40자 이내, 호기심 유발)",
 "music_style": "...", "lyrics": "[Verse]\\n...\\n[Chorus]\\n...\\n[Outro]\\n...",
 "photo_ideas": ["...", "...", "..."], "description": "영상 설명 2~3문장", "tags": ["태그", "..."]}}"""

    text = ask_lyricist(prompt)
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise RuntimeError(f"Claude 응답에서 JSON을 찾지 못함: {text[:300]}")
    plan = json.loads(m.group(0))
    plan["theme"] = theme
    log(f"주제: {plan['topic']} / 제목: {plan['title']}")
    return plan


def make_song(plan, path):
    prompt = (
        f"Create a {CFG['song_seconds']}-second complete song with a clear intro, "
        f"verse, chorus and a gentle ending. Style: {plan['music_style']}. "
        f"Sung in Korean with clear pronunciation. Use exactly these lyrics:\n{plan['lyrics']}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{CFG['lyria_model']}:generateContent"
    r = requests.post(
        url,
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=900,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Lyria 오류 {r.status_code}: {r.text[:500]}")
    audio = None
    for p in r.json()["candidates"][0]["content"]["parts"]:
        inline = p.get("inlineData") or p.get("inline_data")
        if inline and inline.get("data"):
            audio = base64.b64decode(inline["data"])
    if not audio:
        raise RuntimeError("Lyria 응답에 오디오가 없음 (프롬프트가 차단됐을 수 있음)")
    path.write_bytes(audio)
    log(f"노래 저장: {path} ({len(audio)//1024} KB)")


def issue_body(plan, tag, repo):
    ideas = "\n".join(f"- {i}" for i in plan.get("photo_ideas", []))
    song_url = f"https://github.com/{repo}/releases/download/{tag}/song.mp3"
    return f"""## 🎵 {plan['title']}
**주제:** {plan['topic']}

▶️ **노래 듣기:** {song_url}

### 📷 이 노래에 어울릴 사진 아이디어
{ideas}

### 가사
```
{plan['lyrics']}
```

---
**사진을 이 글에 댓글로 첨부하면** 영상이 만들어져 유튜브에 올라갑니다.
(휴대폰 GitHub 앱에서도 댓글에 사진 첨부 가능 · 가로 사진 권장)

<!-- song-tag: {tag} -->
"""


def main():
    history = load_history()
    if not is_due(history):
        log("아직 노래 만들 주기가 아님 → 종료")
        write_output("skip", "true")
        return
    OUT.mkdir(exist_ok=True)
    today = datetime.datetime.now(KST).date().isoformat()
    tag = f"song-{today}-{os.environ.get('GITHUB_RUN_NUMBER', '0')}"

    plan = plan_song(history)
    make_song(plan, OUT / "song.mp3")
    (OUT / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "issue.md").write_text(issue_body(plan, tag, os.environ.get("GITHUB_REPOSITORY", "me/auto-song")),
                                  encoding="utf-8")

    history.append({"date": today, "tag": tag, "topic": plan["topic"], "title": plan["title"],
                    "theme": plan["theme"]})
    save_history(history)
    write_output("skip", "false")
    write_output("tag", tag)
    write_output("title", plan["title"].replace("\n", " "))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # 실패하면 GitHub가 메일로 알려줌
        log(f"실패: {e}")
        sys.exit(1)
