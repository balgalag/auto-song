# auto-song: 3일마다 1분 노래 → 내가 고른 사진 → 유튜브 자동 업로드

```
[1단계 · 3일마다 자동]  1-노래 만들기
  Gemini(무료 등급): 주제·가사·제목·설명·태그 + 어울릴 사진 아이디어 3개
  Lyria 3.5: 한국어 보컬 노래 (약 60초)
  → GitHub 이슈 "🎵 사진 필요: 제목" 생성 → 메일/앱 알림

[나] 노래를 들어보고 어울리는 사진을 찾아서 그 이슈에 댓글로 첨부

[2단계 · 댓글 달면 자동]  2-사진 받으면 영상 만들어 업로드
  ffmpeg: 사진 천천히 확대 + 하단 제목 + 페이드 → 1080p MP4 (4.5MB 이하)
  Make.com → 유튜브 업로드 → 이슈에 "완료" 댓글 달고 닫기
```

- 사진을 안 올리면 그 노래는 기다리기만 하고, 3일 뒤 다음 노래는 그대로 만들어집니다. 밀린 노래는 열린 이슈 목록에 쌓입니다.
- 비용: 한 곡에 약 110원 (Lyria $0.08, 가사는 무료). GitHub·Make 무료 플랜으로 충분합니다.

## 세팅 순서
1. **Gemini API 키 2개** (aistudio.google.com): 노래용(결제 등록한 프로젝트), 가사용(결제 등록 안 한 프로젝트)
2. **GitHub 저장소** `auto-song` (Public) 만들고 파일 올리기. `.github/workflows/` 안의 `song.yml`, `publish.yml` 두 개는 **Add file → Create new file**에서 이름을 `.github/workflows/song.yml`처럼 입력하고 내용을 붙여넣기 (숨김 폴더라 끌어다 놓을 때 빠지기 쉬움)
3. **Secrets** (Settings → Secrets and variables → Actions): `GEMINI_API_KEY`(노래용 유료 키), `GEMINI_TEXT_API_KEY`(가사용 무료 키), `MAKE_WEBHOOK_URL`
4. **Make.com 시나리오**: Custom webhook → HTTP Get a file(`video_url`) → YouTube Upload a video(title / description / tags_csv / privacy, Made for kids: No)
5. **GitHub 모바일 앱** 설치 → 알림 켜기 (새 노래 알림을 휴대폰으로 받고, 사진도 앱에서 첨부)
6. 테스트: `config.json`의 privacy를 `private`로 → Actions → **1-노래 만들기 → Run workflow** → Issues 탭에 생긴 글에 사진 댓글 → 유튜브 스튜디오에서 비공개 영상 확인 → privacy를 `public`으로

## 휴대폰에서 바로 노래 만들기
GitHub 앱 → auto-song 저장소 → Issues → **+ (New issue)** → 제목에 **`노래`** 입력 → 등록
- 주제를 정하고 싶으면: `노래 - 첫눈 오는 공방`처럼 뒤에 적기
- 3~5분 뒤 "🎵 사진 필요" 글이 새로 올라오면, 그 글에 사진 댓글

## 사진 고를 때
- **가로 사진**이 가장 좋습니다. 세로 사진은 가운데 부분만 잘려서 쓰입니다.
- 직접 찍은 사진이나 무료 사이트(Pexels, Unsplash 등) 사진을 쓰세요. 남의 사진을 쓰면 저작권 신고로 채널이 위험해집니다.
- 영상 설명의 사진 출처는 `config.json`의 `photo_credit`에서 바꿉니다.
- 사진이 마음에 안 들게 나왔으면, 유튜브 스튜디오에서 그 영상을 지우세요. 그다음 Issues 탭 → Closed에서 그 노래의 이슈를 다시 열고(Reopen) 새 사진으로 댓글을 달면 됩니다.

## 자주 바꿀 설정 (`config.json`)
- `interval_days`: 노래 만드는 주기 (3)
- `channel_concept`, `theme_pool`: 채널 성격과 주제 후보
- `privacy`: `public` / `unlisted` / `private`
- `photo_credit`: 영상 설명에 들어갈 사진 출처

## 문제가 생기면
- 1단계 실패 → GitHub가 메일로 알려줌. Actions 로그 맨 아래 `[auto-song] 실패:` 확인
- 2단계 실패 → 해당 이슈에 ⚠️ 댓글이 달림. 사진을 다시 첨부해서 댓글을 달면 재시도
- 저장소 주인이 단 댓글만 처리합니다 (다른 사람 댓글은 무시)
