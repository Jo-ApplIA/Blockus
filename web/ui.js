(() => {
  const VERSION_INTERNAL = "2.38.1";
  const VERSION_PUBLIC = "v2.3";

  const q = (s, r=document) => r.querySelector(s);
  const qa = (s, r=document) => [...r.querySelectorAll(s)];

  function markActiveNav(){
    const path = location.pathname.replace(/\\/+$/,"") || "/";
    qa(".nav-links a").forEach(a => {
      const href = new URL(a.href, location.href).pathname.replace(/\\/+$/,"") || "/";
      a.classList.toggle("active", href === path || (href !== "/" && path.startsWith(href)));
    });
  }

  function reveal(){
    const items = qa(".reveal");
    if (!("IntersectionObserver" in window)) { items.forEach(x => x.classList.add("visible")); return; }
    const io = new IntersectionObserver(entries => entries.forEach(e => {
      if(e.isIntersecting){ e.target.classList.add("visible"); io.unobserve(e.target); }
    }), {threshold:.08, rootMargin:"0px 0px -30px"});
    items.forEach(x => io.observe(x));
  }

  function version(){
    qa("[data-version]").forEach(el => el.textContent = el.dataset.version === "internal" ? VERSION_INTERNAL : VERSION_PUBLIC);
  }

  function newsletter(){
    const form = q("#newsletter-form");
    if(!form) return;
    const state = q("#newsletter-state");
    form.addEventListener("submit", e => {
      e.preventDefault();
      const email = q("input[type=email]", form)?.value.trim().toLowerCase();
      if(!email) return;
      const list = JSON.parse(localStorage.getItem("blockus_newsletter") || "[]");
      if(!list.includes(email)) list.push(email);
      localStorage.setItem("blockus_newsletter", JSON.stringify(list));
      if(state) state.textContent = "Merci ! Ton inscription est enregistrée dans cette préversion.";
      form.reset();
    });
  }

  function footerYear(){ qa("[data-year]").forEach(x=>x.textContent = new Date().getFullYear()); }

  document.addEventListener("DOMContentLoaded", () => {
    markActiveNav(); reveal(); version(); newsletter(); footerYear();
  });
})();
