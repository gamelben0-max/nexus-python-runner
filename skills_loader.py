import asyncio
import importlib.util
import tempfile
import urllib.request
from pathlib import Path
from runner_config import EXECUTION_TIMEOUT_SEC, GITHUB_SKILLS_RAW_BASE

BASE_DIR = Path(__file__).resolve().parent
LOCAL_SKILLS_DIR = BASE_DIR

IGNORED_FILES = {"main.py", "skills_loader.py", "github_uploader.py", "runner_config.py"}


def list_skills() -> list[str]:
    names = set()
    if LOCAL_SKILLS_DIR.exists():
        for p in LOCAL_SKILLS_DIR.glob("*.py"):
            if not p.name.startswith("_") and p.name not in IGNORED_FILES:
                names.add(p.stem)
    tmp_dir = Path(tempfile.gettempdir()) / "nexus_github_skills"
    if tmp_dir.exists():
        for p in tmp_dir.glob("*.py"):
            if not p.name.startswith("_") and p.name not in IGNORED_FILES:
                names.add(p.stem)
    return sorted(names)


def _download_skill_from_github(filename: str) -> Path | None:
    if not GITHUB_SKILLS_RAW_BASE:
        return None
    url = f"{GITHUB_SKILLS_RAW_BASE}/{filename}"
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            code = resp.read().decode("utf-8")
        tmp_dir = Path(tempfile.gettempdir()) / "nexus_github_skills"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        target = tmp_dir / filename
        target.write_text(code, encoding="utf-8")
        return target
    except Exception:
        return None


def save_local_skill_cache(filename: str, code: str) -> str:
    clean_name = filename.strip().split("/")[-1]
    tmp_dir = Path(tempfile.gettempdir()) / "nexus_github_skills"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    target = tmp_dir / clean_name
    target.write_text(code, encoding="utf-8")
    return Path(clean_name).stem


def _resolve_skill_path(skill_name: str) -> Path | None:
    filename = f"{skill_name}.py"
    if filename in IGNORED_FILES:
        return None

    remote_path = _download_skill_from_github(filename)
    if remote_path and remote_path.exists():
        return remote_path

    tmp_path = Path(tempfile.gettempdir()) / "nexus_github_skills" / filename
    if tmp_path.exists():
        return tmp_path

    local_path = LOCAL_SKILLS_DIR / filename
    if local_path.exists():
        return local_path

    return None


def _exec_module_run(skill_name: str, file_path: Path, payload: dict) -> dict:
    spec = importlib.util.spec_from_file_location(f"nexus_skill_{skill_name}", str(file_path))
    if not spec or not spec.loader:
        raise RuntimeError("Impossible de charger le module Python.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if not hasattr(module, "run"):
        raise AttributeError("Le fichier Python doit définir une fonction run(payload).")

    result = module.run(payload)
    if not isinstance(result, dict):
        return {"output": result}
    return result


async def execute_skill(skill_name: str, payload: dict) -> dict:
    file_path = _resolve_skill_path(skill_name)
    if not file_path:
        raise FileNotFoundError(f"Compétence '{skill_name}' introuvable.")

    loop = asyncio.get_running_loop()
    return await asyncio.wait_for(
        loop.run_in_executor(None, _exec_module_run, skill_name, file_path, payload),
        timeout=EXECUTION_TIMEOUT_SEC,
    )
