(() => {
  const $ = (id) => document.getElementById(id);
  const authView = $("auth-view");
  const profileView = $("profile-view");
  const message = $("account-message");
  let currentUser = null;

  function showMessage(text, isError = false) {
    message.textContent = text;
    message.hidden = !text;
    message.style.borderLeftColor = isError ? "var(--danger)" : "var(--accent)";
  }

  async function request(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: { "content-type": "application/json", ...(options.headers || {}) }
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error?.message || "La requête a échoué.");
    return data;
  }

  function showAwarded(awarded = []) {
    if (!awarded.length) return;
    showMessage(`Badge${awarded.length > 1 ? "s" : ""} gagné${awarded.length > 1 ? "s" : ""} : ${awarded.map((badge) => badge.name).join(", ")}`);
  }

  function showAuth() {
    currentUser = null;
    authView.hidden = false;
    profileView.hidden = true;
  }

  function showProfile(user) {
    currentUser = user;
    authView.hidden = true;
    profileView.hidden = false;
    const form = $("profile-form");
    form.elements.displayName.value = user.displayName || "";
    form.elements.language.value = user.language;
    form.elements.memoryEnabled.checked = user.memoryEnabled;
    form.elements.styleEnabled.checked = user.styleEnabled;
  }

  async function loadBadges() {
    const data = await request("/api/badges");
    $("badge-progress").textContent = `${data.earned} / ${data.total} badges gagnés`;
    const grid = $("badge-grid");
    grid.replaceChildren();
    for (const badge of data.badges) {
      const card = document.createElement("article");
      card.className = `badge-card${badge.earnedAt ? "" : " locked"}`;
      const icon = document.createElement("div");
      icon.className = "badge-icon";
      icon.textContent = badge.icon;
      const title = document.createElement("h3");
      title.textContent = badge.name;
      const description = document.createElement("p");
      description.textContent = badge.description;
      const state = document.createElement("span");
      state.className = "badge-state";
      state.textContent = badge.earnedAt ? `Gagné le ${new Date(badge.earnedAt).toLocaleDateString("fr-FR")}` : "À débloquer";
      card.append(icon, title, description, state);
      grid.append(card);
    }
  }

  async function load() {
    try {
      const data = await request("/api/account");
      showProfile(data.user);
      showAwarded(data.awarded);
      await loadBadges();
    } catch {
      showAuth();
    }
  }

  async function authenticate(form, url) {
    const values = Object.fromEntries(new FormData(form).entries());
    try {
      const data = await request(url, { method: "POST", body: JSON.stringify(values) });
      showProfile(data.user);
      showAwarded(data.awarded);
      form.reset();
      await loadBadges();
    } catch (error) {
      showMessage(error.message, true);
    }
  }

  $("register-form").addEventListener("submit", (event) => {
    event.preventDefault();
    authenticate(event.currentTarget, "/api/auth/register");
  });
  $("login-form").addEventListener("submit", (event) => {
    event.preventDefault();
    authenticate(event.currentTarget, "/api/auth/login");
  });
  $("profile-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form).entries());
    const body = {
      displayName: values.displayName,
      language: values.language,
      memoryEnabled: form.elements.memoryEnabled.checked,
      styleEnabled: form.elements.styleEnabled.checked
    };
    try {
      const data = await request("/api/account", { method: "PATCH", body: JSON.stringify(body) });
      showProfile(data.user);
      showAwarded(data.awarded);
      await loadBadges();
    } catch (error) {
      showMessage(error.message, true);
    }
  });
  $("logout-button").addEventListener("click", async () => {
    try {
      await request("/api/auth/logout", { method: "POST", body: "{}" });
      showAuth();
      showMessage("Tu es déconnecté.");
    } catch (error) {
      showMessage(error.message, true);
    }
  });
  $("tutorial-complete").addEventListener("click", async () => {
    try {
      const data = await request("/api/badge-events", { method: "POST", body: JSON.stringify({ type: "tutorial.completed" }) });
      showAwarded(data.awarded);
      await loadBadges();
    } catch (error) {
      showMessage(error.message, true);
    }
  });
  $("share-blockus").addEventListener("click", async () => {
    const url = `${location.origin}/`;
    try {
      if (navigator.share) await navigator.share({ title: "Blockus", text: "Découvre Blockus", url });
      else await navigator.clipboard.writeText(url);
      const data = await request("/api/badge-events", { method: "POST", body: JSON.stringify({ type: "share.completed" }) });
      showAwarded(data.awarded);
      await loadBadges();
    } catch (error) {
      if (error.name !== "AbortError") showMessage("Le partage n’a pas pu être confirmé.", true);
    }
  });

  load();
})();
