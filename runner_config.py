import os

API_TITLE = "Nexus Python Runner API"
API_VERSION = "1.1.0"
HOST = "0.0.0.0"
PORT = int(os.getenv("PORT", "8000"))

ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "*").split(",")
    if o.strip()
]

EXECUTION_TIMEOUT_SEC = float(os.getenv("EXECUTION_TIMEOUT_SEC", "5.0"))
GITHUB_SKILLS_RAW_BASE = os.getenv("GITHUB_SKILLS_RAW_BASE", "").rstrip("/")

RUNNER_PASSWORD = os.getenv("RUNNER_PASSWORD", "")
RUNNER_AUTH_TOKEN = os.getenv("RUNNER_AUTH_TOKEN", "dev-secret-token")

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPO = os.getenv("GITHUB_REPO", "")
GITHUB_BRANCH = os.getenv("GITHUB_BRANCH", "main")
