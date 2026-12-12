(() => {
  "use strict";
  const menu = document.querySelector("#menu");
  const nav = document.querySelector("nav");
  const header = document.querySelector("header");
  const links = [...nav.querySelectorAll("a")];
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");

  function toggleMenu(open) {
    nav.classList.toggle("open", open);
    menu.setAttribute("aria-expanded", String(open));
  }
  menu.addEventListener("click", (event) => {
    const open = !nav.classList.contains("open");
    toggleMenu(open);
    if (open && event.detail === 0 && links.length) links[0].focus();
  });
  document.addEventListener("click", (e) => {
    if (!menu.contains(e.target) && !nav.contains(e.target)) toggleMenu(false);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && nav.classList.contains("open")) {
      toggleMenu(false);
      menu.focus();
    }
  });
  document.addEventListener("focusin", (e) => {
    if (!header.contains(e.target)) toggleMenu(false);
  });
  matchMedia("(max-width:900px)").addEventListener("change", () => toggleMenu(false));

  const themeButton = document.querySelector("#theme");
  const scheme = matchMedia("(prefers-color-scheme: dark)");
  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    const dark = theme === "dark";
    const label = dark ? "Switch to light mode" : "Switch to dark mode";
    themeButton.setAttribute("aria-label", label);
    themeButton.title = label;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = dark ? "#101116" : "#f8f7f2";
  }

  setTheme(document.documentElement.dataset.theme);
  themeButton.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    setTheme(next);
    try {
      localStorage.setItem("portfolio-theme", next);
    } catch {}
  });

  function syncTheme() {
    let saved;
    try {
      saved = localStorage.getItem("portfolio-theme");
    } catch {}
    setTheme(saved || (scheme.matches ? "dark" : "light"));
  }
  scheme.addEventListener("change", syncTheme);
  window.addEventListener("pageshow", syncTheme);
  window.addEventListener("storage", (event) => {
    if (event.key === "portfolio-theme") syncTheme();
  });

  let wasScrolled = null;
  let scrollFrame = 0;
  function updateHeader() {
    scrollFrame = 0;
    const isScrolled = scrollY > 5;
    if (isScrolled !== wasScrolled) {
      wasScrolled = isScrolled;
      header.classList.toggle("scrolled", isScrolled);
    }
  }
  window.addEventListener(
    "scroll",
    () => {
      if (!scrollFrame) scrollFrame = requestAnimationFrame(updateHeader);
    },
    { passive: true },
  );
  requestAnimationFrame(updateHeader);

  function floatArtwork(art) {
    let frame = 0;
    let x = 0;
    let y = 0;
    art.addEventListener("pointermove", (event) => {
      if (reduceMotion.matches || event.pointerType !== "mouse") return;
      x = event.clientX;
      y = event.clientY;
      if (frame) return;
      frame = requestAnimationFrame(() => {
        const rect = art.getBoundingClientRect();
        art.style.setProperty("--x", ((x - rect.left) / rect.width - 0.5) * 24 + "px");
        art.style.setProperty("--y", ((y - rect.top) / rect.height - 0.5) * 24 + "px");
        frame = 0;
      });
    });
    function reset() {
      cancelAnimationFrame(frame);
      frame = 0;
      art.style.removeProperty("--x");
      art.style.removeProperty("--y");
    }
    art.addEventListener("pointerleave", reset);
    reduceMotion.addEventListener("change", reset);
  }
  document.querySelectorAll(".art, .chip-art").forEach(floatArtwork);
})();
