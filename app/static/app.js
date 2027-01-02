// Brew Haven UI. Talks to the same FastAPI app: GET /menu and POST /ask.
const $ = (id) => document.getElementById(id);
const rupees = (n) => "₹" + n.toLocaleString("en-IN", { maximumFractionDigits: 2 });
const nice = (s) => (s[0].toUpperCase() + s.slice(1)).replaceAll("_", " ");
// Names come from the database, so escape them before putting them inside HTML.
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

let menu = [];
let maxMg = 210;
let level = 0;          // where the sun is: 0 = asleep, 1 = most caffeine
let category = "all";
let tray = {};          // { itemId: quantity }
try { tray = JSON.parse(localStorage.getItem("tray")) || {}; } catch { /* start empty */ }

/* ---------- video: the photo stays until it plays; still for people who turned motion off ---------- */
const film = $("film");
if (matchMedia("(prefers-reduced-motion: reduce)").matches) { film.removeAttribute("autoplay"); film.pause(); }
else {
  film.addEventListener("playing", () => film.classList.add("on"));
  if (!film.paused && film.readyState > 2) film.classList.add("on");
  film.muted = true;          // browsers only start a video by themselves when it is silent
  const roll = () => { if (film.paused && !document.hidden) film.play().catch(() => {}); };
  roll();
  film.addEventListener("canplay", roll);
  addEventListener("pageshow", roll);                       // came back with the back button
  document.addEventListener("visibilitychange", roll);      // came back from another tab
  // Some browsers (Low Power Mode, auto-play turned off) wait for a touch, so the first one anywhere starts it
  for (const touch of ["pointerdown", "pointerup", "click", "keydown"]) document.addEventListener(touch, roll);
}

/* ---------- the scene: a sun over a surface of coffee, drawn on the GPU ---------- */
const SHADER = `
precision highp float;
uniform vec2 size, sun;      // pixels, y up
uniform float time, level, horizon;

float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1,0)), f.x), mix(hash(i + vec2(0,1)), hash(i + vec2(1,1)), f.x), f.y);
}
float waves(vec2 p){
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 5; i++) { v += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + time * 0.12; a *= 0.5; }
  return v;
}
vec3 three(vec3 night, vec3 dawn, vec3 day){
  return level < 0.5 ? mix(night, dawn, smoothstep(0.0, 0.5, level)) : mix(dawn, day, smoothstep(0.5, 1.0, level));
}
vec3 sky(vec2 p){             // p in units of screen height, horizon at y = 0
  float h = clamp(p.y / 0.62, 0.0, 1.0);
  vec3 top  = three(vec3(.018,.026,.060), vec3(.120,.110,.190), vec3(.070,.230,.380));
  vec3 mid  = three(vec3(.045,.060,.115), vec3(.420,.230,.230), vec3(.260,.450,.560));
  vec3 low  = three(vec3(.200,.130,.130), vec3(.930,.480,.230), vec3(.970,.790,.560));
  vec3 c = mix(low, mid, smoothstep(0.0, 0.42, h));
  c = mix(c, top, smoothstep(0.25, 1.0, h));
  float cloud = waves(vec2(p.x * 1.7 + time * 0.01, p.y * 9.0));
  c += low * 0.16 * smoothstep(0.48, 0.8, cloud) * (1.0 - h);
  float d = length(p - sun);
  vec3 warm = mix(vec3(1.0,.46,.20), vec3(1.0,.88,.66), level);
  c += warm * (0.34 * exp(-d * 5.5) + 0.30 * exp(-d * 17.0));
  return c;
}
void main(){
  vec2 p = vec2(gl_FragCoord.x / size.y, gl_FragCoord.y / size.y - horizon);
  vec3 warm = mix(vec3(1.0,.60,.32), vec3(1.0,.95,.82), level);
  vec3 c;
  if (p.y > 0.0) {
    c = sky(p);
    float d = length(p - sun);
    c = mix(c, warm * 1.08, smoothstep(0.047, 0.043, d));
  } else {
    float depth = -p.y, z = 1.0 / (depth + 0.018);
    vec2 q = vec2((p.x - size.x / size.y * 0.5) * z * 1.5, z * 2.4);
    float e = 0.08, n = waves(q);
    vec2 slope = vec2(waves(q + vec2(e, 0.0)) - n, waves(q + vec2(0.0, e)) - n) / e;
    slope *= smoothstep(0.0, 0.10, depth) * 0.9 + 0.1;
    vec2 r = vec2(p.x + slope.x * 0.10, depth * 0.9 + abs(slope.y) * 0.16);
    vec3 coffee = mix(vec3(.040,.018,.010), vec3(.150,.066,.030), level * 0.8 + 0.1);
    float mirror = mix(0.10, 0.80, pow(1.0 - clamp(depth / 0.42, 0.0, 1.0), 2.6));
    c = mix(coffee, sky(r) * vec3(.86,.66,.52), mirror);
    float width = 0.030 + depth * 0.22;
    float path = exp(-pow((p.x - sun.x + slope.x * 0.07) / width, 2.0));
    float glint = smoothstep(0.02, 0.55, slope.y + 0.22) ;
    c += warm * path * glint * (0.75 - depth * 1.1) * (0.55 + 0.45 * level);
    c += vec3(.30,.16,.08) * smoothstep(0.35, 0.9, slope.x) * 0.10;
  }
  c += (hash(gl_FragCoord.xy + time) - 0.5) * 0.022;   // film grain, hides banding
  gl_FragColor = vec4(c, 1.0);
}`;

const HORIZON = 0.40;         // share of the hero that is coffee
let paint = () => {};
function setUpScene() {
  const canvas = $("scene");
  const gl = canvas.getContext("webgl", { antialias: false });
  if (!gl) return;            // the CSS gradient behind the canvas stays
  const program = gl.createProgram();
  for (const [type, code] of [[gl.VERTEX_SHADER, "attribute vec2 a; void main(){ gl_Position = vec4(a, 0.0, 1.0); }"], [gl.FRAGMENT_SHADER, SHADER]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) { canvas.hidden = true; return; }
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const corner = gl.getAttribLocation(program, "a");
  gl.enableVertexAttribArray(corner);
  gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
  const u = Object.fromEntries(["size", "sun", "time", "level", "horizon"].map((n) => [n, gl.getUniformLocation(program, n)]));

  paint = (ms = performance.now()) => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const scale = Math.min(devicePixelRatio, 1.25, 1500 / w);   // keeps laptops and phones cool
    const W = Math.round(w * scale), H = Math.round(h * scale);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; gl.viewport(0, 0, W, H); }
    const [x, y] = sunSpot(level);
    gl.uniform2f(u.size, W, H);
    gl.uniform2f(u.sun, (x + $("arc").offsetLeft) / h, 1 - (y + $("arc").offsetTop) / h - HORIZON);
    gl.uniform1f(u.time, ms / 1000);
    gl.uniform1f(u.level, level);
    gl.uniform1f(u.horizon, HORIZON);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };

  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  let visible = true;
  const loop = (ms) => { if (visible) { paint(ms); requestAnimationFrame(loop); } };
  new IntersectionObserver(([entry]) => {
    const was = visible;
    visible = entry.isIntersecting;
    if (visible && !was) requestAnimationFrame(loop);
  }).observe(canvas);
  requestAnimationFrame(loop);
}

/* ---------- the sun ---------- */
const MOODS = [[0.04, "Fast asleep"], [0.18, "One eye open"], [0.35, "Gently up"], [0.55, "Properly awake"], [0.8, "Getting things done"], [2, "Wide awake"]];
const EDGE = 50;
let shown = "";

function sunSpot(t) {         // left on the horizon at 0, high on the right at 1
  const w = $("arc").clientWidth, h = $("arc").clientHeight;
  return [EDGE + t * (w - EDGE * 2), h - h * Math.sin((t * Math.PI) / 2)];
}

function moveSun(t) {
  level = Math.max(0, Math.min(1, t));
  const mg = Math.round((level * maxMg) / 5) * 5;
  const [x, y] = sunSpot(level), sun = $("sun");
  sun.style.transform = `translate(${x}px,${y}px)`;
  const flip = x > $("arc").clientWidth - 190;
  $("hint").style.transform = `translate(${x + (flip ? -58 : 58)}px,${y - 14}px)` + (flip ? " translateX(-100%)" : "");
  const mood = MOODS.find(([limit]) => level < limit)[1];
  sun.setAttribute("aria-valuemax", maxMg);
  sun.setAttribute("aria-valuenow", mg);
  sun.setAttribute("aria-valuetext", `${mg} mg, ${mood}`);
  $("mg").textContent = mg + " mg";
  $("mood").textContent = mood;
  showPicks(mg);
  paint();
}

function showPicks(mg) {
  const gap = (item) => Math.abs(item.caffeine_mg - mg);
  const picks = menu.filter((m) => !soldOut(m)).sort((a, b) => gap(a) - gap(b) || a.id - b.id).slice(0, 3);
  const key = picks.map((p) => p.id).join();
  if (key === shown) return;            // only redraw when the picks change
  shown = key;
  $("picks").innerHTML = picks.map((p) => `<button data-add="${p.id}" aria-label="Add ${esc(p.name)} to cart">
    <b>${esc(p.name)}</b><span>${p.caffeine_mg} mg</span><span>${rupees(+p.price)}</span></button>`).join("");
}

const arc = $("arc");
let dragging = false;
const follow = (e) => {
  const box = arc.getBoundingClientRect();
  arc.classList.add("moved");
  moveSun((e.clientX - box.left - EDGE) / (box.width - EDGE * 2));
};
arc.addEventListener("pointerdown", (e) => { dragging = true; arc.setPointerCapture(e.pointerId); follow(e); });
arc.addEventListener("pointermove", (e) => dragging && follow(e));
for (const end of ["pointerup", "pointercancel"]) arc.addEventListener(end, () => (dragging = false));
document.addEventListener("selectstart", (e) => dragging && e.preventDefault());      // dragging the sun must not select text
$("sun").addEventListener("keydown", (e) => {
  const step = { ArrowRight: 0.05, ArrowUp: 0.05, ArrowLeft: -0.05, ArrowDown: -0.05, Home: -1, End: 1 }[e.key];
  if (step) { e.preventDefault(); arc.classList.add("moved"); moveSun(level + step); }
});
setUpScene();
new ResizeObserver(() => moveSun(level)).observe(arc);

/* ---------- menu ---------- */
// "Add" until the item is in the cart, then  - 2 +
const soldOut = (m) => m.in_stock === false;
const quantity = (m) => soldOut(m) ? `<span class="sold">Sold out</span>` : tray[m.id]
  ? `<button data-less="${m.id}" aria-label="One less ${esc(m.name)}">−</button><b>${tray[m.id]}</b><button data-add="${m.id}" aria-label="One more ${esc(m.name)}">+</button>`
  : `<button class="add" data-add="${m.id}" aria-label="Add ${esc(m.name)} to cart">Add</button>`;
function showChips() {
  const cats = ["all", ...new Set(menu.map((m) => m.category))];
  $("cats").innerHTML = cats.map((c) => `<button data-cat="${esc(c)}" aria-pressed="${c === category}">${esc(c === "all" ? "Everything" : nice(c))}</button>`).join("");
}
function showShelf() {
  const list = menu.filter((m) => (category === "all" || m.category === category) && (!$("vegan").checked || m.is_vegan));
  const groups = [...new Set(list.map((m) => m.category))];
  $("shelf").innerHTML = groups.map((g) => `<div class="group"><h3>${esc(nice(g))}</h3><ul>${list.filter((m) => m.category === g).map((m) => `<li${soldOut(m) ? ' class="gone"' : ""}>
      <div class="name"><b>${esc(m.name)}</b><span>${esc(nice(m.size))}${m.is_vegan ? ", vegan" : ""}</span></div>
      <div class="strength">${m.caffeine_mg ? `<i style="--w:${(m.caffeine_mg / maxMg) * 100}%"></i><span>${m.caffeine_mg} mg</span>` : ""}</div>
      <span class="price">${rupees(+m.price)}</span>
      <div class="qty" data-item="${m.id}">${quantity(m)}</div></li>`).join("")}</ul></div>`).join("")
    || `<p class="note">Nothing here matches. Try another category or turn off vegan only.</p>`;
}
$("cats").addEventListener("click", (e) => {
  const chip = e.target.closest("[data-cat]");
  if (!chip) return;
  category = chip.dataset.cat;
  for (const c of $("cats").children) c.setAttribute("aria-pressed", c === chip);
  showShelf();
});
$("vegan").addEventListener("change", showShelf);

/* ---------- cart (kept in this browser only) ---------- */
function changeTray(id, by) {
  tray[id] = (tray[id] || 0) + by;
  if (tray[id] <= 0) delete tray[id];
  showTray();
}
const bin = `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5"/></svg>`;
function showTray() {
  try { localStorage.setItem("tray", JSON.stringify(tray)); } catch { /* private mode */ }
  const lines = menu.filter((m) => tray[m.id]);
  const count = lines.reduce((n, m) => n + tray[m.id], 0);
  const total = lines.reduce((n, m) => n + tray[m.id] * m.price, 0);
  $("tray").hidden = !count;
  $("tray").textContent = `View cart, ${count} item${count === 1 ? "" : "s"}, ${rupees(total)}`;
  $("cartLink").textContent = count ? `Cart (${count})` : "Cart";
  $("place").disabled = !count;
  $("who").hidden = !count;
  $("slip").hidden = !count;
  showAsks(lines);
  $("total").textContent = rupees(total);
  $("lines").innerHTML = lines.map((m) => `<div class="line"><div class="what"><b>${esc(m.name)}</b><span>${rupees(tray[m.id] * m.price)}</span></div>
    <span class="qty">${quantity(m)}</span>
    <button class="drop" data-drop="${m.id}" aria-label="Remove ${esc(m.name)}">${bin}</button></div>`).join("") || `<p class="note">Your cart is empty. Add something from the menu.</p>`;
  for (const box of document.querySelectorAll("[data-item]")) box.innerHTML = quantity(menu.find((m) => m.id == box.dataset.item));
}
function plusOne(x, y) {      // a "+1" that floats up from where you tapped
  const el = document.createElement("span");
  el.className = "plus";
  el.textContent = "+1";
  el.style.left = x + "px";
  el.style.top = y + "px";
  ($("bill").open ? $("bill") : document.body).append(el);
  setTimeout(() => el.remove(), 900);
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-add],[data-less]");
  if (!b) return;
  const id = b.dataset.add || b.dataset.less, box = b.getBoundingClientRect();
  const home = b.closest("#picks") ? null : b.closest("dialog") ? $("lines") : b.closest("[data-item]");
  if (b.dataset.add) plusOne(box.left + box.width / 2, box.top);
  changeTray(id, b.dataset.add ? 1 : -1);
  // The buttons were redrawn, so put keyboard focus back on the matching one.
  home?.querySelector(b.dataset.add ? `[data-add="${id}"]` : `[data-less="${id}"],[data-add="${id}"]`)?.focus({ preventScroll: true });
});

// The bin takes the whole item out, however many there are.
$("lines").addEventListener("click", (e) => {
  const b = e.target.closest("[data-drop]");
  if (!b) return;
  delete tray[b.dataset.drop];
  showTray();
  ($("lines").querySelector("[data-drop]") || $("close")).focus({ preventScroll: true });
});

/* ---------- the note ---------- */
// Quick requests that fit what is in the cart. Tap to write one on the slip, tap again to take it off.
const HOT = ["Less sugar", "Extra hot"], ASKS = {
  coffee: ["Less sugar", "Extra hot", "Extra strong"],
  cold_brew: ["Less ice", "Less sugar"],
  chai: HOT, tea: HOT, "milk tea": HOT, "leamon tea": HOT, "jasmine tea": HOT,
  bakery: ["Warm it up"],
};
const parts = () => $("note").value.split(",").map((t) => t.trim()).filter(Boolean);
const written = (ask) => parts().some((t) => t.toLowerCase() === ask.toLowerCase());
function showAsks(lines) {
  const asks = [...new Set(lines.flatMap((m) => ASKS[m.category] || ["Less spicy"]))].slice(0, 5);
  $("asks").innerHTML = asks.map((t) => `<button type="button" aria-pressed="${written(t)}">${t}</button>`).join("");
}
function markAsks() {
  for (const b of $("asks").children) b.setAttribute("aria-pressed", written(b.textContent));
  $("note").style.height = "auto";                                // grow with the text
  $("note").style.height = $("note").scrollHeight + "px";
}
$("note").addEventListener("input", markAsks);
$("asks").addEventListener("click", (e) => {
  if (!e.target.matches("button")) return;
  const ask = e.target.textContent;
  const next = (written(ask) ? parts().filter((t) => t.toLowerCase() !== ask.toLowerCase()) : [...parts(), ask]).join(", ");
  if (next.length <= 200) $("note").value = next;
  markAsks();
});

/* ---------- placing the order ---------- */
// Sends item ids, quantities, email, phone and the note. The server works out the total and the order number.
async function placeOrder() {
  const button = $("place");
  const lines = menu.filter((m) => tray[m.id]);
  const items = {};                       // for example { 2: 2, 6: 1 }
  const note = $("note").value.trim();
  for (const m of lines) items[m.id] = tray[m.id];

  button.disabled = true;
  button.textContent = "Placing order…";
  let order;
  try {
    const res = await fetch("/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items, email: $("email").value.trim(), phone: $("phone").value, note }),
    });
    if (!res.ok) throw new Error(res.status);
    order = await res.json();
  } catch (error) {
    // Keep the cart as it is, so nothing has to be picked again.
    button.disabled = false;
    if (error.message === "409") {        // sold out after this page was opened
      await loadMenu().catch(() => {});
      button.textContent = "Something sold out, check your cart";
      return;
    }
    button.textContent = error.message === "422" ? "Check your email and phone" : "Order not sent, try again";
    return;
  }

  button.textContent = "Place order";
  $("number").textContent = order.id;
  $("receipt").innerHTML = lines.map((m) =>
    `<p class="total small"><span>${items[m.id]} × ${esc(m.name)}</span><b>${rupees(items[m.id] * m.price)}</b></p>`).join("")
    + `<p class="total"><span>Pay at the counter</span><b>${rupees(Number(order.total))}</b></p>`
    + (note ? `<p class="slip told">${esc(note)}</p>` : "");
  $("review").hidden = true;
  $("done").hidden = false;
  tray = {};
  $("who").reset();
  markAsks();
  showTray();
  $("finish").focus();
}
const openCart = () => { $("place").textContent = "Place order"; $("review").hidden = false; $("done").hidden = true; $("bill").showModal(); };
$("tray").addEventListener("click", openCart);
$("cartLink").addEventListener("click", openCart);
$("bill").addEventListener("click", (e) => e.target === $("bill") && $("bill").close());   // tap outside to close
// The browser runs this only when both boxes are filled in correctly.
$("who").addEventListener("submit", (e) => { e.preventDefault(); placeOrder(); });
$("close").addEventListener("click", () => $("bill").close());
$("finish").addEventListener("click", () => $("bill").close());

/* ---------- ask Kavi ---------- */
$("ideas").innerHTML = ["What is the strongest coffee?", "Any vegan snacks?", "Something under ₹100?"].map((t) => `<button type="button">${t}</button>`).join("");
function openChat() {
  $("ask").hidden = false;
  $("call").hidden = true;
  if (matchMedia("(pointer: fine)").matches) $("q").focus();      // on a phone this would throw up the keyboard
}
function closeChat() {
  $("ask").hidden = true;
  $("call").hidden = false;
  $("call").focus();
}
for (const b of document.querySelectorAll("[data-siri]")) b.addEventListener("click", openChat);
$("hush").addEventListener("click", closeChat);
$("ask").addEventListener("keydown", (e) => e.key === "Escape" && closeChat());

function say(who, text) {
  const p = document.createElement("p");
  p.className = who;
  p.textContent = text;
  $("log").append(p);
  $("log").scrollTop = $("log").scrollHeight;
  return p;
}
// Menu items named in Kavi's answer. Longest names first, so "Boba Milk Tea" isn't also read as "Milk Tea".
function namedItems(text) {
  let rest = text.toLowerCase();
  const found = [];
  for (const m of [...menu].sort((a, b) => b.name.length - a.name.length)) {
    const name = m.name.toLowerCase();
    if (!rest.includes(name)) continue;
    rest = rest.replaceAll(name, " ");
    found.push(m);
  }
  return found.slice(0, 3);
}
async function ask(question) {
  const button = $("form").querySelector("button");
  if (!question || button.disabled) return;
  button.disabled = true;
  $("ideas").hidden = true;
  say("me", question);
  const reply = say("siri wait", "Looking at the menu");
  try {
    const res = await fetch("/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });
    if (!res.ok) throw new Error(res.status);
    reply.textContent = (await res.json()).answer.trim();
    const items = namedItems(reply.textContent);
    if (items.length) reply.insertAdjacentHTML("afterend", `<div class="offers">${items.map((m) => `<div class="offer">
      <div><b>${esc(m.name)}</b><span>${rupees(+m.price)}</span></div><div class="qty" data-item="${m.id}">${quantity(m)}</div></div>`).join("")}</div>`);
  } catch {
    reply.textContent = "I couldn't answer that just now. Please try again in a moment.";
  }
  reply.classList.remove("wait");
  $("log").scrollTop = $("log").scrollHeight;
  button.disabled = false;
}
$("form").addEventListener("submit", (e) => { e.preventDefault(); const q = $("q").value.trim(); $("q").value = ""; ask(q); });
$("ideas").addEventListener("click", (e) => e.target.matches("button") && ask(e.target.textContent));

/* ---------- start ---------- */
async function loadMenu() {
  const res = await fetch("/menu");
  if (!res.ok) throw new Error(res.status);
  menu = await res.json();
  for (const m of menu) if (soldOut(m)) delete tray[m.id];      // can't order these any more
  maxMg = Math.max(5, ...menu.map((m) => m.caffeine_mg));
  moveSun(level);
  showChips();
  showShelf();
  showTray();
}
async function start() {
  // The sun starts where the clock suggests: strong in the morning, gentle at night.
  const hour = new Date().getHours();
  const first = hour < 5 ? 0 : hour < 12 ? 0.6 : hour < 17 ? 0.4 : hour < 21 ? 0.22 : 0;
  moveSun(first);
  try {
    await loadMenu();
  } catch {
    $("shelf").innerHTML = `<p class="note">The menu didn't load. Check that the database is running, then refresh.</p>`;
  }
}
start();
