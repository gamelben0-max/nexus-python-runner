import { RUNNER_API } from "./config.js";

const statusEl = document.getElementById("api-status");
const loginCard = document.getElementById("login-card");
const workspaceEl = document.getElementById("workspace");
const passwordInput = document.getElementById("password-input");
const loginBtn = document.getElementById("login-btn");

const selectEl = document.getElementById("skill-select");
const payloadEl = document.getElementById("payload-input");
const refreshBtn = document.getElementById("refresh-btn");
const runBtn = document.getElementById("run-btn");

const fileInput = document.getElementById("skill-file-input");
const uploadBtn = document.getElementById("upload-skill-btn");
const outputEl = document.getElementById("output-box");

let authToken = sessionStorage.getItem("runner_token") || "";

function authHeaders() {
  const headers = { "Content-Type": "application/json" };
  if (authToken) {
    headers.Authorization = `Bearer ${authToken}`;
  }
  return headers;
}

function setUnlocked(unlocked) {
  if (unlocked) {
    loginCard.classList.add("hidden");
    workspaceEl.classList.remove("hidden");
  } else {
    loginCard.classList.remove("hidden");
    workspaceEl.classList.add("hidden");
  }
}

function populateSkills(skills) {
  if (!Array.isArray(skills) || !skills.length) return;
  const current = selectEl.value;
  selectEl.innerHTML = "";
  skills.forEach((name) => {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = name;
    selectEl.appendChild(opt);
  });
  if (skills.includes(current)) {
    selectEl.value = current;
  }
}

async function checkHealth() {
  try {
    const res = await fetch(`${RUNNER_API.baseUrl}${RUNNER_API.healthPath}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "API indisponible");

    statusEl.textContent = "API en ligne";
    populateSkills(data.skills);

    if (!data.password_required || authToken) {
      setUnlocked(true);
    } else {
      setUnlocked(false);
    }
  } catch (err) {
    statusEl.textContent = "Hors ligne";
    outputEl.textContent = "Erreur connexion API : " + err.message;
  }
}

async function handleLogin() {
  const password = passwordInput.value;
  if (!password) {
    outputEl.textContent = "Entre le mot de passe.";
    return;
  }
  try {
    const res = await fetch(`${RUNNER_API.baseUrl}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Mot de passe invalide");

    authToken = data.token;
    sessionStorage.setItem("runner_token", authToken);
    passwordInput.value = "";
    setUnlocked(true);
    outputEl.textContent = "Accès déverrouillé.";
    await checkHealth();
  } catch (err) {
    outputEl.textContent = "Connexion refusée : " + err.message;
  }
}

async function runSkill() {
  let payload = {};
  try {
    payload = payloadEl.value.trim() ? JSON.parse(payloadEl.value) : {};
  } catch {
    outputEl.textContent = "JSON invalide dans les paramètres.";
    return;
  }

  outputEl.textContent = "Exécution en cours...";
  try {
    const res = await fetch(`${RUNNER_API.baseUrl}${RUNNER_API.runPath}`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({
        skill: selectEl.value,
        payload
      })
    });
    const data = await res.json();
    outputEl.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    outputEl.textContent = "Erreur d'exécution : " + err.message;
  }
}

async function uploadSkillFile() {
  const file = fileInput.files?.[0];
  if (!file) {
    outputEl.textContent = "Choisis d'abord un fichier .py à téléverser.";
    return;
  }

  outputEl.textContent = "Téléversement vers GitHub en cours...";
  try {
    const content = await file.text();
    const res = await fetch(`${RUNNER_API.baseUrl}/skills/upload`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({
        filename: file.name,
        content
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Échec de l'envoi");

    populateSkills(data.skills);
    if (data.skill) {
      selectEl.value = data.skill;
    }
    outputEl.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    outputEl.textContent = "Erreur téléversement : " + err.message;
  }
}

loginBtn.addEventListener("click", handleLogin);
refreshBtn.addEventListener("click", checkHealth);
runBtn.addEventListener("click", runSkill);
uploadBtn.addEventListener("click", uploadSkillFile);

checkHealth();
