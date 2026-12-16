import datetime
import json
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
HIST_PATH = ROOT / "history.json"
OUT = ROOT / "out"
KST = datetime.timezone(datetime.timedelta(hours=9))


def log(msg):
    print(f"[auto-song] {msg}", flush=True)


def load_history():
    if HIST_PATH.exists():
        return json.loads(HIST_PATH.read_text(encoding="utf-8"))
    return []


def save_history(history):
    HIST_PATH.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def write_output(key, value):
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a") as f:
            f.write(f"{key}={value}\n")
