(() => {
  "use strict";
  const header = document.querySelector("header");
  const nav = document.querySelector("nav");
  const links = [...nav.querySelectorAll("a")];
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");

  const homeLinks = links.filter((link) => link.hash);
  const sections = homeLinks.map((link) => document.querySelector(link.hash)).filter(Boolean);
  const strip = document.querySelector(".strip-line");
  if (strip && strip.firstElementChild) {
    const extra = strip.firstElementChild.cloneNode(true);
    extra.setAttribute("aria-hidden", "true");
    strip.append(extra);
  }

  let pendingFrame = false;
  function refresh() {
    const marker = header.offsetHeight + innerHeight * 0.26;
    const index = sections.findLastIndex((section) => section.getBoundingClientRect().top <= marker);
    const bottom = scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
    homeLinks.forEach((link, i) => {
      if (i === index && !bottom) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
    if (strip) {
      strip.style.transform = reduceMotion.matches
        ? "none"
        : "translateX(-" + Math.min(scrollY * 0.3, 400) + "px)";
    }
    pendingFrame = false;
  }
  function requestRefresh() {
    if (!pendingFrame) {
      pendingFrame = true;
      requestAnimationFrame(refresh);
    }
  }
  window.addEventListener("scroll", requestRefresh, { passive: true });
  window.addEventListener("resize", requestRefresh);
  reduceMotion.addEventListener("change", requestRefresh);
  requestRefresh();

  const form = document.querySelector("#signals");
  const wave = document.querySelector("#wave");
  function drawSignal() {
    if (!form || !wave) return;
    const hz = form.elements.frequency.valueAsNumber;
    const amplitude = form.elements.amplitude.valueAsNumber;
    const shape = form.elements.shape.value;
    document.querySelector("#hz").value = hz + " Hz";
    document.querySelector("#volts").value = amplitude.toFixed(1) + " V";
    const points = [];
    // Draw a full second, with 60 SVG units per volt and zero at y=130.
    function point(time, value) {
      points.push((time * 600).toFixed(2) + "," + (130 - 60 * amplitude * value).toFixed(2));
    }
    if (shape === "square") {
      for (let half = 0; half < hz * 2; half++) {
        const level = half % 2 ? -1 : 1;
        point(half / (2 * hz), level);
        point((half + 1) / (2 * hz), level);
      }
    } else {
      const samples = hz * 120;
      for (let i = 0; i <= samples; i++) {
        const t = i / samples;
        const sin = Math.sin(2 * Math.PI * hz * t);
        point(t, shape === "sine" ? sin : (2 * Math.asin(sin)) / Math.PI);
      }
    }
    wave.setAttribute("d", "M" + points.join(" L"));
    wave
      .closest("svg")
      .setAttribute(
        "aria-label",
        shape + " wave, " + hz + " hertz, " + amplitude + " volts peak, over one second",
      );
  }
  if (form) {
    form.addEventListener("input", drawSignal);
    form.addEventListener("reset", () => requestAnimationFrame(drawSignal));
    window.addEventListener("pageshow", drawSignal);
  }
  const yearEl = document.querySelector("#year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  document.querySelectorAll("[data-open]").forEach((button) => {
    button.addEventListener("click", () => {
      if (button.dataset.open === "signal") drawSignal();
      document.getElementById(button.dataset.open)?.showModal();
    });
  });
  document.querySelectorAll("dialog").forEach((dialog) => {
    dialog.querySelector(".close")?.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (event) => {
      if (event.target !== dialog) return;
      const bounds = dialog.getBoundingClientRect();
      if (
        event.clientX < bounds.left ||
        event.clientX > bounds.right ||
        event.clientY < bounds.top ||
        event.clientY > bounds.bottom
      )
        dialog.close();
    });
  });

  const gate = document.querySelector("#gate");
  const bits = [...document.querySelectorAll(".binary button")];
  const gates = {
    AND: (a, b) => a & b,
    OR: (a, b) => a | b,
    XOR: (a, b) => a ^ b,
    NAND: (a, b) => 1 - (a & b),
    NOR: (a, b) => 1 - (a | b),
    XNOR: (a, b) => 1 - (a ^ b),
  };
  function updateLogic() {
    if (!gate) return;
    const [a, b] = bits.map((button) => Number(button.getAttribute("aria-pressed") === "true"));
    const compute = gates[gate.value];
    document.querySelector("#answer").textContent = a + " " + gate.value + " " + b + " = " + compute(a, b);
    const table = document.querySelector("#logic tbody");
    table.replaceChildren();
    for (const x of [0, 1]) {
      for (const y of [0, 1]) {
        const row = table.insertRow();
        if (x === a && y === b) row.setAttribute("aria-current", "true");
        for (const value of [x, y, compute(x, y)]) row.insertCell().textContent = value;
      }
    }
  }
  bits.forEach((button) =>
    button.addEventListener("click", () => {
      const active = button.getAttribute("aria-pressed") !== "true";
      button.setAttribute("aria-pressed", String(active));
      button.querySelector("b").textContent = Number(active);
      updateLogic();
    }),
  );
  if (gate) {
    gate.addEventListener("change", updateLogic);
    updateLogic();
  }

  const contact = document.querySelector("#message-form");
  const feedback = document.querySelector("#feedback");
  if (contact && feedback) {
    const send = contact.querySelector("button[type='submit'], button");
    const fields = [...contact.querySelectorAll(".field input, textarea")];
    for (const field of fields) field.setAttribute("aria-describedby", "error-" + field.name);
    contact.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (send.disabled) return;
      send.disabled = true;
      feedback.textContent = "Sending…";
      feedback.classList.remove("error");
      for (const field of fields) {
        document.getElementById("error-" + field.name).textContent = "";
        field.removeAttribute("aria-invalid");
      }
      try {
        const response = await fetch(contact.action, {
          method: "POST",
          body: new FormData(contact),
          headers: { Accept: "application/json" },
          signal: AbortSignal.timeout(15000),
        });
        if (response.status === 403) throw new Error("Refresh this page and try again.");
        if (!response.headers.get("content-type")?.includes("application/json")) throw new Error();
        const data = await response.json();
        if (response.ok && data.confirmation) {
          contact.reset();
          feedback.textContent = data.confirmation;
        } else {
          for (const field of fields) {
            if (!data.errors?.[field.name]) continue;
            field.setAttribute("aria-invalid", "true");
            document.getElementById("error-" + field.name).textContent = data.errors[field.name].join(" ");
          }
          contact.querySelector("[aria-invalid]")?.focus();
          feedback.classList.add("error");
          feedback.textContent = data.errors?.__all__?.[0] || "Please check the highlighted fields.";
        }
      } catch (error) {
        feedback.classList.add("error");
        feedback.textContent = error.message.startsWith("Refresh")
          ? error.message
          : "Couldn’t confirm delivery. Check your connection or reach me on LinkedIn.";
      } finally {
        send.disabled = false;
      }
    });
  }
})();
