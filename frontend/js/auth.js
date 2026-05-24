import { apiFetch, clearSession, navigate, setSession, state, toast } from "./api.js";

export function renderAuth(mode) {
  const isRegister = mode === "register";
  const signedOut = new URLSearchParams(location.search).get("signed_out") === "1";
  document.querySelector("#app").innerHTML = `
    <div class="auth-wrap">
      <section class="auth-hero">
        <div class="auth-copy">
          <p class="eyebrow">Sampark means connection</p>
          <h1>Conversations that feel closer.</h1>
          <p class="auth-lead">Build your circle, share everyday moments, and keep every reply, like, follow, and profile update in one calm social space.</p>
          <div class="connection-map" aria-hidden="true">
            <span class="node main">1-1</span>
            <span class="node n1"></span>
            <span class="node n2"></span>
            <span class="node n3"></span>
            <span class="node n4"></span>
          </div>
          <div class="auth-points">
            <span>Follow people you care about</span>
            <span>Post updates with images and hashtags</span>
            <span>Never miss likes, comments, or new followers</span>
          </div>
        </div>
        <form class="auth-card stack" id="${isRegister ? "registerForm" : "loginForm"}">
        ${signedOut ? `
          <div class="auth-notice">
            <strong>You are logged out.</strong>
            <span>Login again or create a new account to continue.</span>
          </div>
        ` : ""}
        <div class="auth-tabs">
          <a class="${!isRegister ? "active" : ""}" href="/login">Login</a>
          <a class="${isRegister ? "active" : ""}" href="/register">Register</a>
        </div>
        <div>
          <h2>${isRegister ? "Create your account" : "Login to Sampark 1-1"}</h2>
          <p class="muted">${isRegister ? "Set up your profile and start connecting one-to-one." : "Pick up where your conversations left off."}</p>
        </div>
        ${isRegister ? `
          <input class="field" name="username" placeholder="Username" required maxlength="40">
          <input class="field" name="email" type="email" placeholder="Email" required>
          <input class="field" name="display_name" placeholder="Display name" maxlength="80">
        ` : `<input class="field" name="identifier" placeholder="Username or email" required>`}
        <div class="password-field">
          <input class="field" name="password" type="password" placeholder="Password" required>
          <button class="ghost-btn" type="button" data-toggle-password>Show</button>
        </div>
        ${isRegister ? `
          <div class="password-rules" id="passwordRules">
            <span data-rule="length">8+ chars</span>
            <span data-rule="upper">Uppercase</span>
            <span data-rule="lower">Lowercase</span>
            <span data-rule="number">Number</span>
            <span data-rule="symbol">Symbol</span>
          </div>
        ` : `
          <button class="ghost-btn" type="button" data-demo-login>Use demo account</button>
        `}
        <button class="primary-btn" type="submit">${isRegister ? "Create profile" : "Login"}</button>
        <p class="muted">${isRegister ? "Already registered?" : "New here?"}
          <a class="hashtag" href="${isRegister ? "/login" : "/register"}">${isRegister ? "Login" : "Create an account"}</a>
        </p>
      </form>
      </section>
    </div>`;
}

export function togglePassword(button) {
  const input = button.closest(".password-field").querySelector("input");
  const showing = input.type === "text";
  input.type = showing ? "password" : "text";
  button.textContent = showing ? "Show" : "Hide";
}

export function fillDemoLogin(button) {
  const form = button.closest("form");
  form.identifier.value = "aarav";
  form.password.value = "DemoPass!123";
}

export function updatePasswordRules(input) {
  const root = document.querySelector("#passwordRules");
  if (!root) return;
  const value = input.value;
  const rules = {
    length: value.length >= 8,
    upper: /[A-Z]/.test(value),
    lower: /[a-z]/.test(value),
    number: /\d/.test(value),
    symbol: /[^A-Za-z0-9]/.test(value),
  };
  Object.entries(rules).forEach(([key, pass]) => {
    root.querySelector(`[data-rule="${key}"]`)?.classList.toggle("pass", pass);
  });
}

export async function handleAuthSubmit(form) {
  const data = Object.fromEntries(new FormData(form).entries());
  const endpoint = form.id === "registerForm" ? "/api/auth/register" : "/api/auth/login";
  const payload = await apiFetch(endpoint, { method: "POST", body: JSON.stringify(data) });
  setSession(payload);
  toast(form.id === "registerForm" ? "Account created" : "Logged in");
  navigate("/feed");
}

export async function logout() {
  try {
    if (state.refresh) await apiFetch("/api/auth/logout", { method: "POST", body: JSON.stringify({ refresh: state.refresh }) }, false);
  } finally {
    clearSession();
    toast("Logged out");
    navigate("/login?signed_out=1");
  }
}
