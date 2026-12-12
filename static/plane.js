(() => {
  "use strict";
  const panel = document.getElementById("plane");
  const canvas = panel.querySelector("canvas");
  const ctx = canvas.getContext("2d");
  const pitch = panel.querySelector("#pitch"),
    roll = panel.querySelector("#roll");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let angle = 8,
    bank = 20,
    frame = 0,
    lastTime = 0,
    distance = 0;

  // Model coordinates are right, up, forward. Mesh faces are projected from a chase camera.
  const faces = [];
  const face = (colour, ...vertices) => faces.push({ colour, vertices });
  const white = "#f5f8ff",
    shade = "#bacce3",
    blue = "#2555d9",
    navy = "#193d85",
    orange = "#ff773a";
  const body = [
    [-4, 0.2],
    [-1, 0.54],
    [1.5, 0.68],
    [3, 0.5],
    [4, 0.04],
  ];
  function ring([z, r], i) {
    const a = (i * Math.PI) / 4;
    return [r * Math.cos(a), r * Math.sin(a), z];
  }
  for (let j = 0; j < body.length - 1; j++)
    for (let i = 0; i < 8; i++) {
      const colour = j === 3 ? orange : [white, white, white, white, shade, navy, navy, shade][i];
      face(colour, ring(body[j], i), ring(body[j], i + 1), ring(body[j + 1], i + 1), ring(body[j + 1], i));
    }
  for (const side of [-1, 1]) {
    const vertex = (x, y, z) => [x * side, y, z];
    face(
      white,
      vertex(0.15, 0, 1.7),
      vertex(5.7, 0.35, -0.35),
      vertex(5.7, 0.35, -1.18),
      vertex(0.15, 0, -0.7),
    );
    face(
      blue,
      vertex(5.7, 0.35, -0.35),
      vertex(6.45, 0.43, -0.68),
      vertex(6.45, 0.43, -1.21),
      vertex(5.7, 0.35, -1.18),
    );
    face(
      orange,
      vertex(6.45, 0.43, -0.68),
      vertex(6.52, 0.82, -0.8),
      vertex(6.52, 0.82, -1.16),
      vertex(6.45, 0.43, -1.21),
    );
    face(
      shade,
      vertex(0.2, 0, -0.7),
      vertex(5.7, 0.35, -1.18),
      vertex(5.7, 0.27, -1.18),
      vertex(0.2, -0.12, -0.7),
    );
    face(
      blue,
      vertex(0, 0.08, -2.4),
      vertex(2.2, 0.22, -3.55),
      vertex(2.2, 0.2, -4.08),
      vertex(0, 0.1, -3.95),
    );
    face(
      navy,
      vertex(0.08, 0.53, 0.4),
      vertex(0.46, 0.45, 1.58),
      vertex(0.25, 0.52, 2.1),
      vertex(0, 0.91, 1.45),
    );
    face(
      blue,
      vertex(0.08, 0.13, -2.3),
      vertex(0, 1.88, -3.5),
      vertex(0.02, 1.88, -3.95),
      vertex(0.08, 0.09, -4),
    );
  }
  function sky() {
    const gradient = ctx.createLinearGradient(0, 0, 0, 360);
    gradient.addColorStop(0, "#3264d4");
    gradient.addColorStop(1, "#bce6ff");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 900, 600);
    ctx.fillStyle = "#fff6cc";
    ctx.beginPath();
    ctx.arc(707, 87, 39, 0, 2 * Math.PI);
    ctx.fill();
    for (const [x, y] of [
      [120, 132],
      [380, 76],
      [768, 201],
    ]) {
      ctx.fillStyle = "#ffffffac";
      for (const [dx, r] of [
        [-29, 24],
        [0, 36],
        [35, 19],
      ]) {
        ctx.beginPath();
        ctx.arc(x + dx, y - r * 0.5, r, 0, 2 * Math.PI);
        ctx.fill();
      }
    }
    for (let layer = 0; layer < 2; layer++) {
      ctx.fillStyle = layer ? "#51769e" : "#739bca";
      ctx.beginPath();
      ctx.moveTo(0, 400);
      for (let x = 0; x <= 900; x += 30)
        ctx.lineTo(x, 282 + layer * 40 + 32 * Math.cos(x / 75 + layer) + 12 * Math.cos(x / 14));
      ctx.lineTo(900, 400);
      ctx.fill();
    }
    ctx.fillStyle = "#5b9e84";
    ctx.fillRect(0, 364, 900, 236);
    ctx.fillStyle = "#44556e";
    ctx.beginPath();
    ctx.moveTo(441, 365);
    ctx.lineTo(459, 365);
    ctx.lineTo(720, 600);
    ctx.lineTo(180, 600);
    ctx.fill();
    ctx.fillStyle = "#e5edf1";
    for (let i = 0; i < 9; i++) {
      const t = ((i + distance) % 9) / 9;
      ctx.fillRect(450 - 6 * t, 366 + 233 * t * t, 12 * t, 35 * t);
      for (const sign of [-1, 1])
        ctx.fillRect(450 + sign * (21 + 270 * t * t), 366 + 233 * t * t, 8 * t, 8 * t);
    }
  }
  function draw() {
    sky();
    const a = (angle * Math.PI) / 180,
      b = (bank * Math.PI) / 180;
    function project([x, y, z]) {
      const right = x * Math.cos(b) + y * Math.sin(b),
        up = y * Math.cos(b) - x * Math.sin(b);
      const height = up * Math.cos(a) + z * Math.sin(a),
        forward = z * Math.cos(a) - up * Math.sin(a);
      const depth = 18 + forward * 0.94 - height * 0.34;
      const scale = 890 / depth;
      return [450 + right * scale, 295 - (height * 0.94 + forward * 0.34) * scale, depth];
    }
    const projected = faces.map(({ colour, vertices }) => {
      const points = vertices.map(project);
      return { colour, points, depth: points.reduce((sum, p) => sum + p[2], 0) / points.length };
    });
    projected.sort((a, b) => b.depth - a.depth);
    for (const { colour, points } of projected) {
      ctx.beginPath();
      points.forEach(([x, y]) => ctx.lineTo(x, y));
      ctx.closePath();
      ctx.strokeStyle = "#152953";
      ctx.lineWidth = 1.6;
      ctx.fillStyle = colour;
      ctx.fill();
      ctx.stroke();
    }
    const tail = project([0, 0, -4]);
    ctx.beginPath();
    ctx.arc(tail[0], tail[1], 9, 0, Math.PI * 2);
    ctx.fillStyle = orange;
    ctx.fill();
  }
  function animate(now) {
    const dt = Math.min(0.06, (now - lastTime) / 1000);
    lastTime = now;
    const ease = 1 - Math.exp(-10 * dt);
    angle += (pitch.valueAsNumber - angle) * ease;
    bank += (roll.valueAsNumber - bank) * ease;
    distance = (distance + dt * 2) % 9;
    draw();
    frame = panel.open && !reduced.matches ? requestAnimationFrame(animate) : 0;
  }
  function update() {
    for (const input of [pitch, roll])
      panel.querySelector('output[for="' + input.id + '"]').textContent = input.value + "°";
    if (reduced.matches || !panel.open) {
      cancelAnimationFrame(frame);
      frame = 0;
      angle = +pitch.value;
      bank = +roll.value;
      if (panel.open) draw();
    } else if (!frame) {
      lastTime = performance.now();
      frame = requestAnimationFrame(animate);
    }
  }
  panel.addEventListener("input", update);
  panel.addEventListener("keydown", (e) => {
    if (e.target.closest("input, select, textarea, button")) return;
    const direction = {
      ArrowUp: [pitch, 2],
      ArrowDown: [pitch, -2],
      ArrowLeft: [roll, -3],
      ArrowRight: [roll, 3],
    }[e.key];
    if (!direction) return;
    e.preventDefault();
    const [input, delta] = direction;
    input.value = Number(input.value) + delta;
    update();
  });
  panel.querySelector("#level").onclick = () => {
    pitch.value = roll.value = 0;
    update();
  };
  panel.addEventListener("close", update);
  document
    .querySelectorAll('[data-open="plane"]')
    .forEach((button) => button.addEventListener("click", () => requestAnimationFrame(update)));
  reduced.addEventListener("change", update);
})();
