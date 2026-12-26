"""Run the local ChemFinder release, using the built web app and an isolated data directory."""
import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "frontend" / "dist"
DATA = Path(os.getenv("CHEMFINDER_DATA_DIR", str(ROOT / "local-data"))).expanduser().resolve()
DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
if not (WEB / "index.html").is_file():
    raise SystemExit("请先运行 npm --prefix frontend run build")
os.chdir(ROOT)
os.environ.update(DATABASE_URL=f"sqlite:///{DATA}/accounts.db", CHEMISTRY_DB_URL=f"sqlite:///{DATA}/library.db")
if not os.environ.get("JWT_SECRET"):
    key = DATA / ".session-key"
    if not key.exists():
        with os.fdopen(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
            file.write(secrets.token_urlsafe(48))
    os.environ["JWT_SECRET"] = key.read_text().strip()

import uvicorn
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import SQLModel
from app.main import app
from app.database import chemistry_engine
from app.chemistry.models import Scheme, Reaction, ReactionCondition, Literature, ExtractionLog, ReactionEquation

SQLModel.metadata.create_all(chemistry_engine, tables=[m.__table__ for m in (
    Scheme, Reaction, ReactionCondition, Literature, ExtractionLog, ReactionEquation)])
app.mount("/assets", StaticFiles(directory=WEB / "assets"))
pages = {"/", "/login", "/route-planning", "/laboratory", "/experiment", "/literature", "/knowledge-graph"}


@app.middleware("http")
async def ui(request, call_next):
    if request.method in ("HEAD", "GET"):
        if request.url.path in pages:
            return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})
        if request.url.path == "/favicon.svg":
            return FileResponse(WEB / "favicon.svg")
    return await call_next(request)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("CHEMFINDER_PORT", "18850")))
