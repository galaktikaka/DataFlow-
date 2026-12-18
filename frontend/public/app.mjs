const status = document.querySelector("#status");
const refresh = document.querySelector("#refresh");

async function checkHealth() {
  refresh.disabled = true;
  status.textContent = "Checking status…";
  try {
    const response = await fetch("/api/health", { signal: AbortSignal.timeout(3000) });
    const body = await response.json();
    status.textContent = response.ok && body.status === "ok" ? "Online" : "Unavailable";
  } catch {
    status.textContent = "Unavailable";
  } finally {
    refresh.disabled = false;
  }
}

refresh.addEventListener("click", checkHealth);
checkHealth();
