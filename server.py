import ast
import subprocess
import sys
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="PyBotHost 24/7 Runner")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path("hosted_bots")
BASE_DIR.mkdir(exist_ok=True)
RUNNING_BOTS: dict[str, subprocess.Popen] = {}

PKG_MAP = {
    "telebot": "pyTelegramBotAPI",
    "telegram": "python-telegram-bot",
    "aiogram": "aiogram",
    "pyrogram": "pyrogram",
    "telethon": "telethon",
    "dotenv": "python-dotenv",
    "bs4": "beautifulsoup4",
    "PIL": "Pillow",
    "cv2": "opencv-python-headless",
    "yaml": "PyYAML",
    "requests": "requests",
    "aiohttp": "aiohttp",
    "flask": "flask",
    "fastapi": "fastapi",
    "pymongo": "pymongo",
    "psutil": "psutil",
    "httpx": "httpx",
}


def detect_requirements(code: str) -> list[str]:
    tree = ast.parse(code)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imports.add(node.module.split(".")[0])

    stdlib = getattr(sys, "stdlib_module_names", set())
    return [PKG_MAP.get(mod, mod) for mod in sorted(imports) if mod not in stdlib]


@app.get("/health")
def health():
    return {"status": "ok", "running_bots": len(RUNNING_BOTS)}


@app.post("/upload")
async def upload_bot(bot_id: str = Form(...), file: UploadFile = File(...)):
    safe_id = "".join(c for c in bot_id if c.isalnum() or c in ("_", "-"))
    if not safe_id:
        raise HTTPException(400, "Invalid bot_id")

    bot_dir = BASE_DIR / safe_id
    bot_dir.mkdir(exist_ok=True)

    code = (await file.read()).decode("utf-8")
    (bot_dir / "bot.py").write_text(code, encoding="utf-8")

    try:
        reqs = detect_requirements(code)
    except SyntaxError as e:
        raise HTTPException(400, f"Python Syntax Error: {e}")

    req_file = bot_dir / "requirements.txt"
    req_file.write_text("\n".join(reqs), encoding="utf-8")

    if reqs:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(req_file)], check=False)

    return {"bot_id": safe_id, "requirements": reqs, "status": "uploaded"}


@app.post("/start/{bot_id}")
def start_bot(bot_id: str):
    safe_id = "".join(c for c in bot_id if c.isalnum() or c in ("_", "-"))
    bot_dir = BASE_DIR / safe_id
    script = bot_dir / "bot.py"
    if not script.exists():
        raise HTTPException(404, "bot.py not found")

    if safe_id in RUNNING_BOTS and RUNNING_BOTS[safe_id].poll() is None:
        return {"bot_id": safe_id, "pid": RUNNING_BOTS[safe_id].pid, "status": "already_running"}

    log_fp = open(bot_dir / "bot.log", "a", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-u", "bot.py"],
        cwd=str(bot_dir),
        stdout=log_fp,
        stderr=subprocess.STDOUT,
    )
    RUNNING_BOTS[safe_id] = proc
    return {"bot_id": safe_id, "pid": proc.pid, "status": "running"}


@app.post("/stop/{bot_id}")
def stop_bot(bot_id: str):
    safe_id = "".join(c for c in bot_id if c.isalnum() or c in ("_", "-"))
    proc = RUNNING_BOTS.get(safe_id)
    if proc and proc.poll() is None:
        proc.terminate()
        proc.wait(timeout=5)
    return {"bot_id": safe_id, "status": "stopped"}


@app.get("/logs/{bot_id}")
def get_logs(bot_id: str):
    safe_id = "".join(c for c in bot_id if c.isalnum() or c in ("_", "-"))
    log_file = BASE_DIR / safe_id / "bot.log"
    if not log_file.exists():
        return {"logs": ""}
    lines = log_file.read_text(encoding="utf-8", errors="ignore").splitlines()
    return {"logs": "\n".join(lines[-120:])}
