"""2단계 (사진이 올라오면): 노래 + 내가 고른 사진 → 영상 → out/meta.json

사용: python src/publish_video.py <노래 폴더(song.mp3, plan.json)> <사진 파일>
"""
import json
import os
import pathlib
import re
import subprocess
import sys

from common import CFG, OUT, log

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]


def audio_seconds(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    )
    return float(out.strip())


def make_video(image, audio, title, out_path):
    dur = min(audio_seconds(audio), CFG["max_video_seconds"])
    fps = 30
    frames = int(dur * fps) + fps
    font = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)
    title_file = OUT / "title.txt"
    title_file.write_text(title, encoding="utf-8")

    # 세로 사진도 들어가도록 가로 화면에 맞춰 자르고, 천천히 확대 + 하단 제목 + 페이드
    vf = (
        "scale=2880:1620:force_original_aspect_ratio=increase,crop=2880:1620,"
        f"zoompan=z='min(1+0.10*on/{frames},1.10)':d={frames}"
        ":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,"
        "drawbox=x=0:y=ih-150:w=iw:h=150:color=black@0.45:t=fill"
    )
    if font:
        vf += (
            f",drawtext=fontfile='{font}':textfile='{title_file}':fontsize=56:fontcolor=white"
            ":x=(w-text_w)/2:y=h-150+(150-text_h)/2"
        )
    vf += f",fade=t=in:st=0:d=1,fade=t=out:st={dur-2:.2f}:d=2,format=yuv420p"
    af = f"afade=t=out:st={max(dur-3, 0):.2f}:d=3"

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(image), "-i", str(audio),
        "-filter_complex", f"[0:v]{vf}[v];[1:a]{af}[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)

    # Make 무료 플랜 파일 한도(5MB) 대비: 넘으면 비트레이트를 계산해 다시 인코딩
    limit = CFG.get("max_file_mb", 4.5) * 1024 * 1024
    if out_path.stat().st_size > limit:
        audio_kbps = 128
        video_kbps = int(limit * 8 / 1000 / dur * 0.92) - audio_kbps
        log(f"파일이 커서 재인코딩 (영상 {video_kbps}kbps)")
        i = cmd.index("-crf")
        cmd[i:i + 2] = ["-b:v", f"{video_kbps}k", "-maxrate", f"{video_kbps}k", "-bufsize", f"{video_kbps * 2}k"]
        cmd[cmd.index("192k")] = f"{audio_kbps}k"
        subprocess.run(cmd, check=True)
    log(f"영상 완성: {out_path} ({dur:.1f}초, {out_path.stat().st_size//1024} KB)")
    return dur


def build_description(plan):
    tags = " ".join("#" + t.replace(" ", "") for t in plan["tags"][:5])
    lyrics = re.sub(r"\[(.*?)\]", "", plan["lyrics"]).strip()
    return (
        f"{plan['description']}\n\n"
        f"🎵 가사\n{lyrics}\n\n"
        "※ 이 노래는 AI(Google Lyria)로 작곡·가창되었고, 가사는 AI와 함께 썼습니다.\n"
        f"📷 {CFG['photo_credit']}\n\n{tags}"
    )[:4900]


def main(song_dir, image):
    OUT.mkdir(exist_ok=True)
    song_dir = pathlib.Path(song_dir)
    plan = json.loads((song_dir / "plan.json").read_text(encoding="utf-8"))
    make_video(image, song_dir / "song.mp3", plan["title"], OUT / "video.mp4")
    meta = {
        "title": plan["title"][:95],
        "description": build_description(plan),
        "tags": plan["tags"][:15],
        "privacy": CFG["privacy"],
        "made_for_kids": CFG["made_for_kids"],
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main(sys.argv[1], sys.argv[2])
    except Exception as e:
        log(f"실패: {e}")
        sys.exit(1)
