(() => {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const all = (selector) => [...document.querySelectorAll(selector)];
  const filters = $(".gallery-filters");
  if (filters) {
    const buttons = all("[data-show]");
    buttons.forEach((button) =>
      button.addEventListener("click", () => {
        buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
        all(".project-group").forEach((group) => {
          group.hidden = button.dataset.show !== "all" && group.dataset.group !== button.dataset.show;
        });
      }),
    );
  }
  function load(key, fallback) {
    try {
      return JSON.parse(localStorage.getItem("cb-" + key)) ?? fallback;
    } catch {
      return fallback;
    }
  }
  function save(key, data) {
    try {
      localStorage.setItem("cb-" + key, JSON.stringify(data));
    } catch {
      /* Keep the session usable if storage is unavailable. */
    }
  }

  // Weather requests start only when the visitor opens the demo.
  function condition(code) {
    if (code === 0) return "Clear";
    if (code < 3) return "Partly cloudy";
    if (code === 3) return "Overcast";
    if (code <= 48) return "Fog";
    if (code <= 57) return "Drizzle";
    if (code <= 67) return "Rain";
    if (code <= 77) return "Snow";
    if (code <= 82) return "Showers";
    if (code <= 86) return "Snow showers";
    return "Thunderstorms";
  }
  async function weatherData(url, params) {
    const response = await fetch(url + "?" + new URLSearchParams(params), {
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) throw new Error("Weather service unavailable");
    return response.json();
  }
  const lookup = $("#city-search");
  const weatherStatus = $("#weather-status");
  const conditions = $("#conditions");
  async function forecast() {
    const city = lookup.elements.city.value.trim();
    if (!city) {
      weatherStatus.textContent = "Enter a city.";
      return;
    }
    if (lookup.querySelector("button").disabled) return;
    lookup.querySelector("button").disabled = true;
    conditions.hidden = true;
    weatherStatus.textContent = "Finding " + city + "…";
    try {
      const { results } = await weatherData("https://geocoding-api.open-meteo.com/v1/search", {
        name: city,
        count: 1,
        language: "en",
        format: "json",
      });
      if (!results?.length) {
        weatherStatus.textContent = "No matching city. Try a different spelling.";
        return;
      }
      const place = results[0];
      const { current, daily } = await weatherData("https://api.open-meteo.com/v1/forecast", {
        latitude: place.latitude,
        longitude: place.longitude,
        timezone: "auto",
        forecast_days: 5,
        current: "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
        daily: "temperature_2m_max,temperature_2m_min,weather_code",
      });
      $(".current-weather h3").textContent = [
        ...new Set([place.name, place.admin1, place.country].filter(Boolean)),
      ].join(", ");
      $(".current-weather strong").textContent = Math.round(current.temperature_2m) + "°C";
      $(".current-weather p").textContent =
        condition(current.weather_code) +
        " · Humidity " +
        current.relative_humidity_2m +
        "% · Wind " +
        current.wind_speed_10m +
        " km/h";
      $("#forecast").replaceChildren();
      daily.time.forEach((date, i) => {
        const day = document.createElement("div");
        const weekday = i
          ? new Date(date + "T12:00:00").toLocaleDateString("en", { weekday: "short" })
          : "Today";
        for (const value of [
          weekday,
          condition(daily.weather_code[i]),
          Math.round(daily.temperature_2m_max[i]) + "° / " + Math.round(daily.temperature_2m_min[i]) + "°",
        ]) {
          const span = document.createElement("span");
          span.textContent = value;
          day.append(span);
        }
        $("#forecast").append(day);
      });
      conditions.hidden = false;
      weatherStatus.textContent = "Local forecast time · " + current.time.replace("T", " ");
    } catch {
      weatherStatus.textContent = "Weather data is unavailable. Check your connection and try again.";
    } finally {
      lookup.querySelector("button").disabled = false;
    }
  }
  lookup.addEventListener("submit", (e) => {
    e.preventDefault();
    forecast();
  });
  all('[data-open="weather"]').forEach((button) => button.addEventListener("click", forecast));

  // Persist an end timestamp so throttled browser tabs cannot slow the countdown.
  const rawTimer = load("timer", null);
  const timer = {
    duration: Number.isFinite(rawTimer?.duration) && rawTimer.duration > 0 ? Math.floor(rawTimer.duration) : 1500,
    left: Number.isFinite(rawTimer?.left) && rawTimer.left >= 0 ? Math.floor(rawTimer.left) : 1500,
    end: Number.isFinite(rawTimer?.end) && rawTimer.end >= 0 ? rawTimer.end : 0,
  };
  if (timer.left > timer.duration) timer.left = timer.duration;

  let timerInterval = 0;
  function syncTimerInterval() {
    if (timer.end && !timerInterval) {
      timerInterval = setInterval(drawClock, 300);
    } else if (!timer.end && timerInterval) {
      clearInterval(timerInterval);
      timerInterval = 0;
    }
  }
  function drawClock() {
    if (timer.end) {
      timer.left = Math.max(0, Math.ceil((timer.end - Date.now()) / 1000));
      if (!timer.left) {
        timer.end = 0;
        save("timer", timer);
      }
    }
    syncTimerInterval();
    $(".clock-face").textContent = [Math.floor(timer.left / 60), timer.left % 60]
      .map((v) => String(v).padStart(2, "0"))
      .join(":");
    $("#timer-status").textContent = timer.left ? "" : "Session complete!";
    $("#timer-toggle").textContent = timer.end
      ? "Pause"
      : timer.left === timer.duration
        ? "Start"
        : timer.left
          ? "Resume"
          : "Restart";
    all("[data-min]").forEach((b) =>
      b.setAttribute("aria-pressed", String(Number(b.dataset.min) * 60 === timer.duration)),
    );
  }
  function resetTime(duration) {
    Object.assign(timer, { duration, left: duration, end: 0 });
    save("timer", timer);
    drawClock();
  }
  all("[data-min]").forEach((b) => (b.onclick = () => resetTime(Number(b.dataset.min) * 60)));
  $("#timer-reset").onclick = () => resetTime(timer.duration);
  $("#timer-toggle").onclick = () => {
    drawClock();
    timer.end = timer.end ? 0 : Date.now() + (timer.left || timer.duration) * 1000;
    save("timer", timer);
    drawClock();
  };
  drawClock();

  const rawTasks = load("tasks", []);
  let tasks = Array.isArray(rawTasks)
    ? rawTasks.filter((t) => t && typeof t.text === "string").map((t) => ({ text: t.text, done: Boolean(t.done) }))
    : [];
  function renderTasks() {
    const list = $("#task-list");
    list.replaceChildren();
    tasks.forEach((task, index) => {
      const row = document.createElement("li");
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.checked = task.done;
      input.onchange = () => {
        task.done = input.checked;
        taskStatus();
      };
      const remove = document.createElement("button");
      remove.type = "button";
      remove.setAttribute("aria-label", "Remove " + task.text);
      remove.textContent = "×";
      remove.onclick = () => {
        tasks.splice(index, 1);
        renderTasks();
      };
      label.append(input, document.createTextNode(task.text));
      row.append(label, remove);
      list.append(row);
    });
    taskStatus();
  }
  function taskStatus() {
    const done = tasks.filter((t) => t.done).length;
    $("#task-count").textContent = tasks.length
      ? done + " of " + tasks.length + " completed"
      : "No tasks yet.";
    $("#clear-done").disabled = !done;
    save("tasks", tasks);
  }
  $("#new-task").onsubmit = (e) => {
    e.preventDefault();
    const field = $("#new-task input");
    if (!field.value.trim()) return;
    tasks.push({ text: field.value.trim(), done: false });
    field.value = "";
    field.focus();
    renderTasks();
  };
  $("#clear-done").onclick = () => {
    tasks = tasks.filter((t) => !t.done);
    renderTasks();
  };
  renderTasks();

  const canvas = $("#pixel-canvas"),
    ctx = canvas.getContext("2d"),
    ink = $("#paint");
  let cells = Array(256).fill("#ffffff"),
    pointer = null,
    cursorX = 0,
    cursorY = 0,
    cursorVisible = false,
    pixelsInitialized = false;
  const history = [];
  function drawPixels(grid = true, showCursor = cursorVisible) {
    cells.forEach((colour, i) => {
      ctx.fillStyle = colour;
      ctx.fillRect((i % 16) * 32, Math.floor(i / 16) * 32, 32, 32);
    });
    if (grid) {
      ctx.fillStyle = "#8791a533";
      for (let i = 1; i < 16; i++) {
        ctx.fillRect(i * 32, 0, 1, 512);
        ctx.fillRect(0, i * 32, 512, 1);
      }
    }
    if (showCursor) {
      ctx.strokeStyle = "#ed7033";
      ctx.lineWidth = 3;
      ctx.strokeRect(cursorX * 32 + 2, cursorY * 32 + 2, 28, 28);
    }
  }
  function snapshot() {
    history.push(cells.slice());
    if (history.length > 40) history.shift();
    $("#undo").disabled = false;
  }
  function paintCell(x, y) {
    if (x >= 0 && x < 16 && y >= 0 && y < 16) {
      cells[y * 16 + x] = ink.value;
      drawPixels();
    }
  }
  function paint(event) {
    const box = canvas.getBoundingClientRect();
    const x = Math.floor(((event.clientX - box.left) / box.width) * 16);
    const y = Math.floor(((event.clientY - box.top) / box.height) * 16);
    paintCell(x, y);
  }
  canvas.onpointerdown = (e) => {
    if (pointer !== null) return;
    pointer = e.pointerId;
    canvas.setPointerCapture(pointer);
    snapshot();
    paint(e);
  };
  canvas.onpointermove = (e) => {
    if (pointer === e.pointerId) paint(e);
  };
  canvas.onlostpointercapture = () => {
    pointer = null;
  };
  canvas.onfocus = () => {
    cursorVisible = true;
    drawPixels();
  };
  canvas.onblur = () => {
    cursorVisible = false;
    drawPixels();
  };
  canvas.onkeydown = (e) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (step) {
      e.preventDefault();
      cursorX = Math.max(0, Math.min(15, cursorX + step[0]));
      cursorY = Math.max(0, Math.min(15, cursorY + step[1]));
      cursorVisible = true;
      drawPixels();
    } else if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      snapshot();
      paintCell(cursorX, cursorY);
    }
  };
  for (const [colour, name] of [
    ["#204cff", "Blue"],
    ["#161616", "Black"],
    ["#ffffff", "White"],
    ["#ff6948", "Orange"],
    ["#ffcc40", "Yellow"],
    ["#278661", "Green"],
  ]) {
    const b = document.createElement("button");
    b.type = "button";
    b.style.background = colour;
    b.setAttribute("aria-label", name);
    b.onclick = () => {
      ink.value = colour;
    };
    $("#palette").append(b);
  }
  $("#erase").onclick = () => {
    snapshot();
    cells.fill("#ffffff");
    drawPixels();
  };
  $("#undo").disabled = true;
  $("#undo").onclick = () => {
    if (history.length) cells = history.pop();
    drawPixels();
    $("#undo").disabled = !history.length;
  };
  $("#export").onclick = () => {
    drawPixels(false, false);
    const link = document.createElement("a");
    link.download = "pixel-art.png";
    link.href = canvas.toDataURL("image/png");
    link.click();
    drawPixels();
  };
  all('[data-open="pixels"]').forEach((button) =>
    button.addEventListener("click", () => {
      if (!pixelsInitialized) {
        pixelsInitialized = true;
        drawPixels();
      }
    }),
  );

  const bases = all("[data-radix]");
  function convert(source) {
    const text = source.value.replace(/[\s_]+/g, "");
    const radix = +source.dataset.radix;
    const chars = "0123456789ABCDEF".slice(0, radix);
    const valid = text && [...text.toUpperCase()].every((c) => chars.includes(c));
    $("#base-status").textContent = valid || !text ? "" : "Use only these digits — " + chars;
    source.setAttribute("aria-invalid", String(Boolean(text && !valid)));
    const prefix = { 2: "0b", 8: "0o", 10: "", 16: "0x" }[radix];
    const number = valid ? BigInt(prefix + text) : null;
    for (const target of bases)
      if (target !== source) {
        target.value = valid ? number.toString(+target.dataset.radix).toUpperCase() : "";
        target.removeAttribute("aria-invalid");
      }
  }
  bases.forEach((input) => (input.oninput = () => convert(input)));
  bases[0].value = "255";
  convert(bases[0]);

  function slider(id) {
    const input = $("#" + id),
      val = input.valueAsNumber;
    $('output[for="' + id + '"]').textContent = val + input.dataset.unit;
    return val;
  }
  let samples = [];
  let stationInitialized = false;
  function station() {
    const t = slider("temperature"),
      h = slider("humidity");
    $("#temp-now").textContent = t + "°C";
    $("#rh-now").textContent = h + "%";
    return [t, h];
  }
  function logSample() {
    samples.push(station());
    const recent = samples.slice(-12);
    ["#temp-plot", "#rh-plot"].forEach((id, index) => {
      const points = recent.map(
        (sample, i) =>
          5 +
          (350 * i) / Math.max(1, recent.length - 1) +
          "," +
          (130 - (120 * sample[index]) / (index ? 100 : 50)),
      );
      $(id).setAttribute("points", points.join(" "));
    });
    $("#sample-count").textContent = "Recorded " + samples.length + " samples · Showing " + recent.length;
  }
  function resetStation() {
    samples = [
      [22, 69],
      [24, 64],
      [25, 61],
      [23, 67],
      [24, 64],
      [26, 59],
      [27, 55],
    ];
    $("#temperature").value = 26;
    $("#humidity").value = 58;
    logSample();
  }
  $("#station-reset").onclick = resetStation;
  $("#log-sample").onclick = logSample;
  $("#station").oninput = station;
  all('[data-open="station"]').forEach((button) =>
    button.addEventListener("click", () => {
      if (!stationInitialized) {
        stationInitialized = true;
        resetStation();
      }
    }),
  );

  const bands = all(".bands select");
  const colours = [
    "Black",
    "Brown",
    "Red",
    "Orange",
    "Yellow",
    "Green",
    "Blue",
    "Violet",
    "Grey",
    "White",
    "Gold",
    "Silver",
  ];
  const hex = [
    "#151519",
    "#85462c",
    "#ec3e36",
    "#ff913e",
    "#f9ed25",
    "#3c9d51",
    "#1959c5",
    "#aa5ecb",
    "#888888",
    "#fff",
    "#c19b39",
    "#bbbcc2",
  ];
  const tolerance = { 1: 1, 2: 2, 5: 0.5, 6: 0.25, 7: 0.1, 8: 0.05, 10: 5, 11: 10 };
  const multiplier = [1, 10, 100, 1000, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 0.1, 0.01];
  function ohms(n) {
    const i = Math.max(0, Math.floor(Math.log10(n) / 3));
    return Number((n / 1000 ** i).toPrecision(6)) + " " + ["", "k", "M", "G"][i] + "Ω";
  }
  function resistance() {
    const [a, b, c, d] = bands.map((field, i) => {
      all("#component i")[i].style.background = hex[field.value];
      return +field.value;
    });
    const value = (10 * a + b) * multiplier[c],
      range = tolerance[d];
    $("#ohms").textContent =
      ohms(value) +
      " ±" +
      range +
      "% · " +
      ohms(value * (1 - range / 100)) +
      " to " +
      ohms(value * (1 + range / 100));
  }
  bands.forEach((select, index) => {
    colours.forEach((name, i) => {
      if ((index === 0 && !i) || (index < 2 && i > 9) || (index === 3 && !tolerance[i])) return;
      select.add(new Option(name, i));
    });
    select.value = [1, 0, 2, 10][index];
    select.onchange = resistance;
  });
  resistance();

  const channels = ["red", "green", "blue"];
  function mix() {
    const colour =
      "#" +
      channels
        .map((id) => {
          const n = slider(id);
          $('output[for="' + id + '"]').textContent += " · " + Math.round((n / 255) * 100) + "%";
          return n.toString(16).padStart(2, "0");
        })
        .join("");
    $("#bulb").style.setProperty("--light", colour);
    $("#bulb span").textContent = colour.toUpperCase();
  }
  $("#rgb").oninput = mix;
  $("#random-rgb").onclick = () => {
    channels.forEach((id) => ($("#" + id).value = Math.floor(Math.random() * 256)));
    mix();
  };
  mix();
})();
