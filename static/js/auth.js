/* Login, signup, forgot-password and reset-password forms. */
(function () {
  "use strict";
  const G = window.Galaxy;
  if (!G) return;
  const $ = (s) => document.querySelector(s);

  function alertBox(msg, ok) {
    const a = $("#form-alert");
    if (!a) return;
    a.hidden = !msg;
    a.classList.toggle("ok", !!ok);
    a.querySelector(".px-icon use").setAttribute("href", `${window.GG_SPRITE}#i-${ok ? "check" : "warning"}`);
    a.querySelector("span").textContent = msg || "";
    if (msg) G.audio.play(ok ? "on" : "error");
  }
  function busy(form, on) {
    const b = form.querySelector('button[type="submit"]');
    b.disabled = on;
    if (on) { b.dataset.label = b.innerHTML; b.textContent = "PLEASE WAIT..."; } else if (b.dataset.label) b.innerHTML = b.dataset.label;
  }
  document.querySelectorAll("[data-reveal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const inp = document.getElementById(btn.dataset.reveal);
      const show = inp.type === "password";
      inp.type = show ? "text" : "password";
      btn.setAttribute("aria-pressed", String(show));
      btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
      btn.innerHTML = G.icon(show ? "eye-off" : "eye");
    });
  });
  function strength(pw) {
    if (!pw) return [0, "8+ characters, a letter and a number"];
    const okBasic = pw.length >= 8 && /[a-z]/i.test(pw) && /\d/.test(pw);
    if (!okBasic) return [1, "Weak: needs 8+ characters, a letter and a number"];
    let s = 2;
    if (pw.length >= 12 && (/[^a-z0-9]/i.test(pw) || (/[a-z]/.test(pw) && /[A-Z]/.test(pw)))) s = 3;
    return [s, s === 3 ? "Strong" : "Okay"];
  }
  const pwIn = $("#password"), meter = $("#strength");
  if (pwIn && meter) {
    pwIn.addEventListener("input", () => {
      const [lvl, label] = strength(pwIn.value);
      meter.dataset.level = lvl;
      $("#strength-label").textContent = label;
    });
  }
  function done(next) {
    G.store.set("gg:justLoggedIn", true);
    location.href = next || "/profile";
  }

  // ---- Login ----
  const login = $("#login-form");
  if (login) {
    login.addEventListener("submit", async (e) => {
      e.preventDefault();
      alertBox("");
      const username = $("#username").value.trim(), password = $("#password").value;
      if (!username || !password) { alertBox("Enter your username and password."); return; }
      busy(login, true);
      const r = await G.api("POST", "/api/auth/login", { username, password });
      busy(login, false);
      if (r.ok) done(login.dataset.next);
      else alertBox(r.error || "Invalid username or password.");
    });
  }

  // ---- Signup ----
  const signup = $("#signup-form");
  if (signup) {
    const u = $("#username"), status = $("#username-status");
    let lastChecked = "";
    const check = G.debounce(async () => {
      const name = u.value.trim();
      if (name === lastChecked) return;
      lastChecked = name;
      if (!name) { status.className = "help"; status.textContent = "3-20 letters, numbers, _ or -. Shown on your public profile. Can't be changed later."; return; }
      if (!/^[A-Za-z0-9_-]{3,20}$/.test(name)) { status.className = "field-error"; status.innerHTML = G.icon("x") + "Use 3-20 letters, numbers, _ or -."; u.classList.add("invalid"); return; }
      const r = await G.api("GET", "/api/auth/username-available?u=" + encodeURIComponent(name), undefined, { quiet: true });
      if (u.value.trim() !== name) return;
      if (r.ok && r.available) { status.className = "field-ok"; status.innerHTML = G.icon("check") + "Available"; u.classList.remove("invalid"); }
      else { status.className = "field-error"; status.innerHTML = G.icon("x") + G.esc(r.reason || "Taken"); u.classList.add("invalid"); }
    }, 350);
    u.addEventListener("input", check);
    signup.addEventListener("submit", async (e) => {
      e.preventDefault();
      alertBox("");
      const username = u.value.trim(), password = $("#password").value, email = $("#email").value.trim();
      if (!/^[A-Za-z0-9_-]{3,20}$/.test(username)) { alertBox("Pick a username: 3-20 letters, numbers, _ or -."); u.focus(); return; }
      if (strength(password)[0] < 2) { alertBox("Password needs at least 8 characters, with a letter and a number."); $("#password").focus(); return; }
      if (email && !/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) { alertBox("That email doesn't look right. It's optional, so you can leave it empty."); $("#email").focus(); return; }
      if (!$("#agree").checked) { alertBox("Please accept the Terms and Privacy Policy."); $("#agree").focus(); return; }
      busy(signup, true);
      const r = await G.api("POST", "/api/auth/signup", { username, password, email, agree: true, settings: G.settings() });
      busy(signup, false);
      if (r.ok) { G.store.set("gg:welcome", true); done("/profile"); }
      else alertBox(r.error || "Couldn't create the account.");
    });
  }

  // ---- Forgot ----
  const forgot = $("#forgot-form");
  if (forgot) {
    forgot.addEventListener("submit", async (e) => {
      e.preventDefault();
      const username = $("#username").value.trim();
      if (!username) { alertBox("Enter your username."); return; }
      busy(forgot, true);
      const r = await G.api("POST", "/api/auth/forgot-password", { username });
      busy(forgot, false);
      if (r.ok) { alertBox(r.message, true); forgot.querySelector('button[type="submit"]').disabled = true; }
      else alertBox(r.error || "Something went wrong.");
    });
  }

  // ---- Reset ----
  const reset = $("#reset-form");
  if (reset) {
    const token = reset.dataset.token;
    (async () => {
      const r = token ? await G.api("GET", "/api/auth/reset-check?token=" + encodeURIComponent(token)) : { ok: false };
      $("#reset-checking").hidden = true;
      if (r.ok && r.valid) { reset.hidden = false; $("#password").focus(); } else $("#reset-bad").hidden = false;
    })();
    reset.addEventListener("submit", async (e) => {
      e.preventDefault();
      alertBox("");
      const p1 = $("#password").value, p2 = $("#password2").value;
      if (strength(p1)[0] < 2) { alertBox("Password needs at least 8 characters, with a letter and a number."); return; }
      if (p1 !== p2) { alertBox("The passwords don't match."); return; }
      busy(reset, true);
      const r = await G.api("POST", "/api/auth/reset-password", { token, newPassword: p1 });
      busy(reset, false);
      if (r.ok) done("/profile");
      else alertBox(r.error || "Couldn't reset the password.");
    });
  }
})();
