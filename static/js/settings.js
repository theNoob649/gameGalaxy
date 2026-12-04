/* Settings page: tabs, controls bound to settings, account actions,
   local data (usage, clear, export, import). */
(function () {
  "use strict";
  const G = window.Galaxy;
  if (!G) return;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const S = () => G.settings();

  // ---- Tabs (roving tabindex, arrow keys, #hash) ----
  const tabs = $$('[role="tab"]');
  function selectTab(tab, focus) {
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    if (focus) tab.focus();
    history.replaceState(null, "", "#" + tab.id.replace("tab-", ""));
    if (tab.id === "tab-data") usage();
    if (tab.id === "tab-account") sessions();
  }
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => selectTab(t));
    t.addEventListener("keydown", (e) => {
      const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      if (d) { e.preventDefault(); selectTab(tabs[(i + d + tabs.length) % tabs.length], true); }
      if (e.key === "Home") { e.preventDefault(); selectTab(tabs[0], true); }
      if (e.key === "End") { e.preventDefault(); selectTab(tabs[tabs.length - 1], true); }
    });
  });
  const initial = document.getElementById("tab-" + location.hash.slice(1));
  if (initial) selectTab(initial);

  // ---- Controls ----
  function render() {
    const s = S();
    $$("[data-setting]").forEach((el) => {
      const key = el.dataset.setting;
      const val = s[key];
      if (el.matches('input[type="checkbox"]')) el.checked = !!val;
      else if (el.matches('input[type="range"]')) { el.value = val; const o = $("#vol-out"); if (o) o.textContent = val; }
      else {
        el.querySelectorAll("[data-value]").forEach((b) => {
          let on = String(b.dataset.value).toLowerCase() === String(val).toLowerCase();
          if (key === "accent" && b.dataset.value === "custom") on = !el.querySelector(`[data-value="${String(val).toUpperCase()}"]`) && !el.querySelector(`[data-value="${val}"]`);
          b.setAttribute("aria-checked", String(on));
          b.tabIndex = on ? 0 : -1;
        });
      }
    });
    const cp = $("#crt-preview");
    if (cp) cp.classList.toggle("on", !!s.crt);
    const custom = $("#accent-custom");
    if (custom && /^#[0-9a-f]{6}$/i.test(s.accent)) custom.value = s.accent;
  }
  $$("[data-setting]").forEach((el) => {
    const key = el.dataset.setting;
    if (el.matches('input[type="checkbox"]')) {
      el.addEventListener("change", () => { G.setSetting(key, el.checked); G.audio.play(el.checked ? "on" : "off"); });
    } else if (el.matches('input[type="range"]')) {
      el.addEventListener("input", () => { G.setSetting(key, Number(el.value)); $("#vol-out").textContent = el.value; });
      el.addEventListener("change", () => G.audio.play("coin"));
    } else {
      el.addEventListener("click", (e) => {
        const b = e.target.closest("[data-value]");
        if (!b || b.dataset.value === "custom") return;
        let v = b.dataset.value;
        if (key === "autosave") v = Number(v);
        G.setSetting(key, v);
      });
      el.addEventListener("keydown", (e) => {
        const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
        if (!d) return;
        const opts = Array.from(el.querySelectorAll("[data-value]"));
        const cur = opts.findIndex((o) => o.getAttribute("aria-checked") === "true");
        const next = opts[(cur + d + opts.length) % opts.length];
        e.preventDefault();
        if (next.dataset.value !== "custom") next.click();
        next.focus();
      });
    }
  });
  const custom = $("#accent-custom");
  if (custom) custom.addEventListener("input", () => G.setSetting("accent", custom.value.toUpperCase()));
  document.addEventListener("gg:settings", render);
  render();

  $("#sound-test").addEventListener("click", () => { G.audio.unlock(); setTimeout(() => G.audio.play("coin"), 30); });
  $("#reset-tutorials").addEventListener("click", () => {
    G.store.keys().filter((k) => /^tutorial:.*:completed$/.test(k)).forEach((k) => G.store.del(k));
    G.toast({ type: "success", title: "TUTORIALS RESET", msg: "Each game will show its tutorial again.", icon: "book" });
  });

  // ---- Data tab ----
  function ggKeys() { return G.store.keys().filter((k) => k.startsWith("gg:") || k.startsWith("tutorial:")); }
  function usage() {
    let bytes = 0;
    ggKeys().forEach((k) => { bytes += (k.length + (G.store.raw(k) || "").length) * 2; });
    const saves = G.store.keys().filter((k) => k.startsWith("gg:save:")).length;
    const mb = bytes / (1024 * 1024);
    $("#storage-line").textContent = `${mb < 0.1 ? (bytes / 1024).toFixed(1) + " KB" : mb.toFixed(2) + " MB"} of your device · ${saves} game save${saves === 1 ? "" : "s"}. Browsers allow about 5 MB.`;
    $("#storage-bar").style.width = Math.min(100, (mb / 5) * 100).toFixed(1) + "%";
    const cl = $("#cloud-line");
    if (cl && G.LOGGED_IN) {
      G.api("GET", "/api/saves", undefined, { quiet: true }).then((r) => {
        if (!r.ok) { cl.textContent = "Couldn't load cloud saves."; return; }
        const total = r.saves.reduce((a, s) => a + s.size, 0);
        cl.textContent = `${r.saves.length} game${r.saves.length === 1 ? "" : "s"} backed up · ${(total / 1024).toFixed(1)} KB of 50 MB.`;
      });
    }
  }
  usage();
  $("#clear-local").addEventListener("click", async () => {
    const ok = await G.confirm("CLEAR ALL LOCAL SAVES?", "<p>This deletes every game save, stat, achievement and setting stored in this browser. " +
      (G.LOGGED_IN ? "Your cloud saves stay safe and come back next time you open each game." : "This can't be undone. Export first if you want a backup.") + "</p>", { danger: true, ok: "CLEAR EVERYTHING" });
    if (!ok) return;
    ggKeys().forEach((k) => G.store.del(k));
    G.toast({ type: "success", title: "LOCAL DATA CLEARED", icon: "trash" });
    setTimeout(() => location.reload(), 600);
  });
  $("#export-local").addEventListener("click", () => {
    const data = {};
    ggKeys().forEach((k) => { data[k] = G.store.raw(k); });
    const blob = new Blob([JSON.stringify({ app: "game-galaxy", version: 1, exportedAt: new Date().toISOString(), data }, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `game-galaxy-saves-${G.dayKey()}.json`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    G.toast({ type: "success", title: "EXPORTED", msg: "Saved " + Object.keys(data).length + " entries.", icon: "download" });
  });
  $("#import-btn").addEventListener("click", () => $("#import-file").click());
  $("#import-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    let parsed;
    try { parsed = JSON.parse(await file.text()); } catch (err) { G.toast({ type: "danger", title: "IMPORT FAILED", msg: "That file isn't valid JSON." }); return; }
    const data = parsed && parsed.app === "game-galaxy" && parsed.data;
    if (!data || typeof data !== "object") { G.toast({ type: "danger", title: "IMPORT FAILED", msg: "That isn't a Game Galaxy export." }); return; }
    const keys = Object.keys(data).filter((k) => (k.startsWith("gg:") || k.startsWith("tutorial:")) && typeof data[k] === "string");
    const mode = await G.modal({
      title: "IMPORT SAVES",
      html: `<p>Found <strong>${keys.length}</strong> entries from ${G.esc(parsed.exportedAt ? new Date(parsed.exportedAt).toLocaleString() : "an export")}.</p>
        <p><strong>Merge</strong> keeps this device's data and adds anything missing, combining achievements and stats. <strong>Replace</strong> wipes this device first.</p>`,
      actions: [{ label: "CANCEL", variant: "ghost", value: null }, { label: "REPLACE", variant: "danger", value: "replace" }, { label: "MERGE", variant: "primary", value: "merge", autofocus: true }],
    }).result;
    if (!mode) return;
    if (mode === "replace") ggKeys().forEach((k) => G.store.del(k));
    keys.forEach((k) => {
      const cur = G.store.raw(k);
      if (mode === "merge" && cur != null) {
        if (k === "gg:ach:v1") {
          try { const a = JSON.parse(cur), b = JSON.parse(data[k]); Object.keys(b).forEach((id) => { if (!a[id] || b[id] < a[id]) a[id] = b[id]; }); G.store.set(k, a); } catch (err) { /* ignore */ }
        } else if (k === "gg:stats:v1") {
          try {
            const a = JSON.parse(cur), b = JSON.parse(data[k]);
            Object.keys(b.games || {}).forEach((s) => {
              const x = a.games[s] || {}, y = b.games[s];
              a.games[s] = { plays: Math.max(x.plays || 0, y.plays || 0), seconds: Math.max(x.seconds || 0, y.seconds || 0), wins: Math.max(x.wins || 0, y.wins || 0), losses: Math.max(x.losses || 0, y.losses || 0), first: Math.min(x.first || Infinity, y.first || Infinity), last: Math.max(x.last || 0, y.last || 0) };
            });
            a.days = Array.from(new Set([].concat(a.days || [], b.days || []))).sort();
            a.longestSession = Math.max(a.longestSession || 0, b.longestSession || 0);
            a.longestStreak = Math.max(a.longestStreak || 0, b.longestStreak || 0);
            G.store.set(k, a);
          } catch (err) { /* ignore */ }
        }
        return; // keep this device's saves and settings
      }
      G.store.setRaw(k, data[k]);
      if (k.startsWith("gg:save:") && G.LOGGED_IN) G.cloud.markDirty(k.slice(8));
    });
    G.toast({ type: "success", title: "IMPORTED", msg: "Reloading to apply...", icon: "upload" });
    setTimeout(() => location.reload(), 900);
  });

  // ---- Account tab ----
  if (!G.LOGGED_IN) return;
  function form(fields) {
    return fields.map((f) => `<div class="field"><label class="label" for="${f.id}">${G.esc(f.label)}</label>
      <input class="input" id="${f.id}" type="${f.type || "password"}" autocomplete="${f.ac || "off"}" ${f.ph ? `placeholder="${G.esc(f.ph)}"` : ""}>${f.help ? `<div class="help">${G.esc(f.help)}</div>` : ""}</div>`).join("")
      + '<div class="form-alert" hidden role="alert"><span></span></div>';
  }
  function modalError(dlg, msg) {
    const a = dlg.querySelector(".form-alert");
    a.hidden = !msg; a.querySelector("span").textContent = msg || "";
    if (msg) G.audio.play("error");
  }
  $("#change-password").addEventListener("click", () => {
    G.modal({
      title: "CHANGE PASSWORD", small: true,
      html: form([{ id: "cp-cur", label: "Current password", ac: "current-password" }, { id: "cp-new", label: "New password", ac: "new-password", help: "8+ characters, a letter and a number." }, { id: "cp-new2", label: "Confirm new password", ac: "new-password" }]),
      actions: [{ label: "CANCEL", variant: "ghost" }, {
        label: "SAVE", variant: "primary", onClick: async (dlg) => {
          const cur = dlg.querySelector("#cp-cur").value, n1 = dlg.querySelector("#cp-new").value, n2 = dlg.querySelector("#cp-new2").value;
          if (n1 !== n2) { modalError(dlg, "The new passwords don't match."); return false; }
          const r = await G.api("POST", "/api/auth/change-password", { currentPassword: cur, newPassword: n1 });
          if (!r.ok) { modalError(dlg, r.error); return false; }
          G.toast({ type: "success", title: "PASSWORD CHANGED", msg: "Other devices were signed out.", icon: "lock" });
          sessions();
        },
      }],
    });
  });
  $("#change-email").addEventListener("click", () => {
    G.modal({
      title: "EMAIL", small: true,
      html: "<p>Only used to send a password-reset link. Leave it empty to remove it.</p>" + form([{ id: "ce-email", label: "Email", type: "email", ac: "email", ph: "optional@example.com" }, { id: "ce-cur", label: "Current password", ac: "current-password" }]),
      actions: [{ label: "CANCEL", variant: "ghost" }, {
        label: "SAVE", variant: "primary", onClick: async (dlg) => {
          const r = await G.api("POST", "/api/auth/change-email", { newEmail: dlg.querySelector("#ce-email").value.trim(), currentPassword: dlg.querySelector("#ce-cur").value });
          if (!r.ok) { modalError(dlg, r.error); return false; }
          $("#email-line").textContent = (r.email || "None on file.") + " Only used for password recovery.";
          $("#change-email").textContent = r.email ? "CHANGE EMAIL" : "ADD EMAIL";
          G.toast({ type: "success", title: "EMAIL SAVED", icon: "check" });
        },
      }],
    });
  });
  $("#profile-public").addEventListener("change", async (e) => {
    const r = await G.api("POST", "/api/profile/update", { profile_public: e.target.checked });
    if (r.ok) G.toast({ type: "success", title: e.target.checked ? "PROFILE IS PUBLIC" : "PROFILE IS PRIVATE", icon: e.target.checked ? "eye" : "eye-off" });
  });
  document.querySelectorAll("[data-avatar]").forEach((b) => b.addEventListener("click", async () => {
    const r = await G.api("POST", "/api/profile/update", { avatar: b.dataset.avatar });
    if (!r.ok) return;
    document.querySelectorAll("[data-avatar]").forEach((x) => {
      const on = x === b;
      x.setAttribute("aria-checked", String(on));
      x.style.borderColor = on ? "var(--color-accent)" : "";
      x.style.boxShadow = on ? "0 0 0 3px var(--color-accent-glow)" : "";
    });
    const pill = document.querySelector(".user-pill .avatar");
    if (pill) pill.innerHTML = G.icon(b.dataset.avatar);
  }));
  async function sessions() {
    const list = $("#session-list");
    if (!list) return;
    const r = await G.api("GET", "/api/account/sessions", undefined, { quiet: true });
    if (!r.ok) { list.innerHTML = '<li class="muted">Couldn\'t load sessions.</li>'; return; }
    list.innerHTML = r.sessions.map((s) => {
      const ua = s.user_agent || "";
      const browser = /Edg\//.test(ua) ? "Edge" : /Chrome\//.test(ua) ? "Chrome" : /Firefox\//.test(ua) ? "Firefox" : /Safari\//.test(ua) ? "Safari" : "Browser";
      const os = /Windows/.test(ua) ? "Windows" : /iPhone|iPad/.test(ua) ? "iOS" : /Android/.test(ua) ? "Android" : /Mac OS/.test(ua) ? "macOS" : /Linux/.test(ua) ? "Linux" : "";
      return `<li><span>${G.esc(browser)}${os ? " on " + G.esc(os) : ""}${s.ip_country ? " · " + G.esc(s.ip_country) : ""}${s.current ? ' <span class="badge ok">THIS DEVICE</span>' : ""}</span><span class="mono faint">${G.esc(G.timeAgo(s.last_used_at * 1000))}</span></li>`;
    }).join("");
  }
  $("#signout-others").addEventListener("click", async () => {
    const r = await G.api("POST", "/api/auth/logout-all", { keep_current: true });
    if (r.ok) { G.toast({ type: "success", title: "SIGNED OUT", msg: `${r.signed_out} other session${r.signed_out === 1 ? "" : "s"} ended.`, icon: "door" }); sessions(); }
  });
  $("#logout").addEventListener("click", async () => {
    await G.api("POST", "/api/auth/logout", {});
    location.href = "/";
  });
  $("#delete-account").addEventListener("click", () => {
    const name = G.PAGE.user.username;
    G.modal({
      title: "DELETE ACCOUNT", danger: true, small: true,
      html: `<p>This permanently deletes your account, all cloud saves, and all achievements. Saves on this device stay. Type your username to confirm.</p>` +
        form([{ id: "da-name", label: `Type ${name}`, type: "text", ac: "off" }, { id: "da-pw", label: "Password", ac: "current-password" }]),
      actions: [{ label: "CANCEL", variant: "ghost" }, {
        label: "DELETE FOREVER", variant: "danger", onClick: async (dlg) => {
          if (dlg.querySelector("#da-name").value.trim().toLowerCase() !== name.toLowerCase()) { modalError(dlg, "Type your username exactly."); return false; }
          const r = await G.api("DELETE", "/api/profile", { username: dlg.querySelector("#da-name").value.trim(), password: dlg.querySelector("#da-pw").value });
          if (!r.ok) { modalError(dlg, r.error); return false; }
          G.store.keys().filter((k) => k.startsWith("gg:savemeta:")).forEach((k) => G.store.del(k));
          location.href = "/";
        },
      }],
    });
  });
  if ($("#panel-account") && !$("#panel-account").hidden) sessions();
})();
