(() => {
  "use strict";
  const controls = document.querySelector(".tool-controls");
  if (!controls) return;
  const filters = [...controls.querySelectorAll("[data-filter]")];
  const search = controls.querySelector("input");
  const toolGroups = [...document.querySelectorAll(".tool-section")].map((section) => ({
    section,
    entries: [...section.querySelectorAll(".tool-entry")].map((card) => ({
      card,
      text: normalize(card.textContent),
    })),
  }));
  const empty = document.querySelector("#empty");
  const statusLine = document.querySelector(".result-count");
  let selected = "all";

  function normalize(value) {
    // Match part numbers such as "MPU-6050" without joining unrelated words.
    return value.toLowerCase().trim().replace(/-/g, "").replace(/\s+/g, " ").replace(/([a-z]) (\d)/g, "$1$2");
  }

  function filterTools() {
    const term = normalize(search.value);
    let total = 0;
    for (const button of filters) button.setAttribute("aria-pressed", String(button.dataset.filter === selected));
    for (const { section, entries } of toolGroups) {
      const inGroup = selected === "all" || section.dataset.category === selected;
      let visible = 0;
      for (const { card, text } of entries) {
        card.hidden = !inGroup || !text.includes(term);
        if (!card.hidden) visible++;
      }
      total += visible;
      section.hidden = visible === 0;
    }
    empty.hidden = total > 0;
    statusLine.textContent = total + (total === 1 ? " entry" : " entries");
  }
  for (const button of filters)
    button.addEventListener("click", () => {
      selected = button.dataset.filter;
      filterTools();
    });
  search.addEventListener("input", filterTools);
  empty.querySelector("button").addEventListener("click", () => {
    selected = "all";
    search.value = "";
    filterTools();
    search.focus();
  });
  window.addEventListener("pageshow", filterTools);
  filterTools();
})();
