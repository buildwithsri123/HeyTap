let csrfToken = "";

async function loadAccount() {
  const response = await fetch("/api/auth/me", { credentials: "same-origin", cache: "no-store" });
  const result = await response.json();
  if (!response.ok || !result.success) {
    window.location.replace("/");
    return false;
  }
  document.querySelector("#username").textContent = result.data.user.name;
  return true;
}

async function signOut() {
  const button = document.querySelector("#signOut");
  button.disabled = true;
  try {
    const tokenResponse = await fetch("/api/auth/csrf", { credentials: "same-origin", cache: "no-store" });
    const tokenResult = await tokenResponse.json();
    if (!tokenResponse.ok || !tokenResult.success) throw new Error("Unable to sign out. Reload and try again.");
    csrfToken = tokenResult.data.csrf_token;
    const response = await fetch("/api/auth/logout", {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRF-Token": csrfToken },
    });
    if (!response.ok) throw new Error("Unable to sign out. Reload and try again.");
    window.location.replace("/");
  } catch (error) {
    button.disabled = false;
    button.textContent = error.message;
  }
}

document.querySelector("#signOut").addEventListener("click", signOut);
loadAccount();
