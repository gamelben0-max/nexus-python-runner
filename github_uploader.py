import base64
import json
import urllib.error
import urllib.request
from runner_config import GITHUB_BRANCH, GITHUB_REPO, GITHUB_TOKEN

PROTECTED_FILES = {"main.py", "skills_loader.py", "github_uploader.py", "runner_config.py"}


def upload_skill_to_github(filename: str, content: str) -> dict:
    if not GITHUB_TOKEN or not GITHUB_REPO:
        raise RuntimeError("GITHUB_TOKEN ou GITHUB_REPO non configuré sur le serveur.")

    clean_name = filename.strip().split("/")[-1]
    if not clean_name.endswith(".py") or not clean_name.replace(".py", "").replace("_", "").isalnum():
        raise ValueError("Nom de fichier invalide. Utilise un nom comme ma_skill.py")
    if clean_name in PROTECTED_FILES:
        raise ValueError("Impossible d'écraser un fichier système du runner.")

    path_in_repo = clean_name
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path_in_repo}"

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "Nexus-Python-Runner",
    }

    sha = None
    try:
        get_req = urllib.request.Request(f"{url}?ref={GITHUB_BRANCH}", headers=headers, method="GET")
        with urllib.request.urlopen(get_req, timeout=10) as resp:
            existing = json.loads(resp.read().decode("utf-8"))
            sha = existing.get("sha")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise RuntimeError(f"Erreur GitHub lors de la vérification ({e.code})")

    body = {
        "message": f"Ajout/mise à jour de {clean_name}",
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        "branch": GITHUB_BRANCH,
    }
    if sha:
        body["sha"] = sha

    put_req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="PUT",
    )

    try:
        with urllib.request.urlopen(put_req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {
                "path": path_in_repo,
                "commit_url": data.get("commit", {}).get("html_url", ""),
            }
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Échec de l'envoi vers GitHub ({e.code}) : {detail}")
