import hmac
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from github_uploader import upload_skill_to_github
from runner_config import ALLOWED_ORIGINS, API_TITLE, API_VERSION, RUNNER_AUTH_TOKEN, RUNNER_PASSWORD
from skills_loader import execute_skill, list_skills, save_local_skill_cache

app = FastAPI(title=API_TITLE, version=API_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS else ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    password: str


class RunRequest(BaseModel):
    skill: str
    payload: dict = {}


class UploadSkillRequest(BaseModel):
    filename: str
    content: str


def verify_auth(authorization: str | None) -> None:
    if not RUNNER_PASSWORD:
        return
    expected = f"Bearer {RUNNER_AUTH_TOKEN}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Accès refusé : mot de passe requis.")


@app.post("/auth/login")
def login(req: LoginRequest):
    if not RUNNER_PASSWORD:
        return {"ok": True, "token": RUNNER_AUTH_TOKEN}
    if not hmac.compare_digest(req.password, RUNNER_PASSWORD):
        raise HTTPException(status_code=401, detail="Mot de passe incorrect.")
    return {"ok": True, "token": RUNNER_AUTH_TOKEN}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "password_required": bool(RUNNER_PASSWORD),
        "skills": list_skills(),
    }


@app.post("/run")
async def run_endpoint(req: RunRequest, authorization: str | None = Header(default=None)):
    verify_auth(authorization)
    try:
        result = await execute_skill(req.skill, req.payload)
        return {"ok": True, "skill": req.skill, "result": result}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except TimeoutError:
        raise HTTPException(status_code=408, detail="Temps d'exécution dépassé.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/skills/upload")
def upload_skill_endpoint(req: UploadSkillRequest, authorization: str | None = Header(default=None)):
    verify_auth(authorization)
    try:
        gh_info = upload_skill_to_github(req.filename, req.content)
        skill_name = save_local_skill_cache(req.filename, req.content)
        return {
            "ok": True,
            "skill": skill_name,
            "skills": list_skills(),
            "github": gh_info,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/")
def serve_index():
    return FileResponse("index.html")


app.mount("/", StaticFiles(directory="."), name="static")
