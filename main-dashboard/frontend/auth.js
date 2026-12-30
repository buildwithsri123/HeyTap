const loginForm = document.querySelector("#loginPanel");
const registerForm = document.querySelector("#registerPanel");
const loginTab = document.querySelector("#loginTab");
const registerTab = document.querySelector("#registerTab");
let csrfToken = "";

function showForm(name) {
  const isLogin = name === "login";
  loginForm.hidden = !isLogin;
  registerForm.hidden = isLogin;
  loginTab.classList.toggle("active", isLogin);
  registerTab.classList.toggle("active", !isLogin);
  loginTab.setAttribute("aria-selected", String(isLogin));
  registerTab.setAttribute("aria-selected", String(!isLogin));
  document.querySelector(isLogin ? "#authTitle" : "#registerPanel h2").focus?.();
}

async function getCsrf() {
  const response = await fetch("/api/auth/csrf", { credentials: "same-origin", cache: "no-store" });
  const result = await response.json();
  if (!response.ok || !result.success) throw new Error("Unable to start a secure session. Reload the page.");
  csrfToken = result.data.csrf_token;
}

async function submit(form, action, errorSelector) {
  const errorElement = document.querySelector(errorSelector);
  errorElement.textContent = "";
  const button = form.querySelector('button[type="submit"]');
  button.disabled = true;
  try {
    if (!csrfToken) await getCsrf();
    const response = await fetch(`/api/auth/${action}`, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
      body: JSON.stringify(Object.fromEntries(new FormData(form))),
    });
    const result = await response.json();
    if (!response.ok || !result.success) throw new Error(result.error?.message || "Unable to complete account request.");
    window.location.replace("/");
  } catch (error) {
    errorElement.textContent = error.message || "Unable to complete account request.";
  } finally {
    button.disabled = false;
  }
}

loginTab.addEventListener("click", () => showForm("login"));
registerTab.addEventListener("click", () => showForm("register"));
document.querySelector("[data-open-register]").addEventListener("click", () => showForm("register"));
document.querySelector("[data-open-login]").addEventListener("click", () => showForm("login"));
loginForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (loginForm.reportValidity()) submit(loginForm, "login", "#loginError");
});
registerForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (registerForm.reportValidity()) submit(registerForm, "register", "#registerError");
});

getCsrf().catch((error) => {
  document.querySelector("#loginError").textContent = error.message;
});
