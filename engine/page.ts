// The page of section 7.5. Only the logic: the structure is in index.html, all styling in page.css.
import { run, shaderText } from "./engine.js";
import type { Settings } from "./engine.js";
import { runDeviceTest } from "../tests/device_test.js";

type Layout = Record<string, number>;

const ERROR_KINDS: GPUErrorFilter[] = ["validation", "out-of-memory", "internal"];
const BYTES_PER_WORD = 4;
const FILLER = 0xDEADBEEF;
const COUNTS_PER_KEV = 4194304;
const START_COUNTS = 2143284736n;
const SLICE_MASS_G = 900;
const CELL_MASS_G = 30;
const BOX_LENGTH_CM = 30;
const BOX_HALF_WIDTH_CM = 15;
const DOSE_UNIT = "keV per gram per photon";

function element<T extends Element = HTMLElement>(id: string): T {
  return document.getElementById(id) as unknown as T;
}
const runButton = element<HTMLButtonElement>("run");
const saveButton = element<HTMLButtonElement>("save");

function say(id: string, text: string): void {
  element(id).textContent = text;
}

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

// tsc writes this file to build/engine/, so the main folder is two folders up.
async function load(path: string): Promise<Response> {
  const response = await fetch(new URL("../../" + path, import.meta.url), { cache: "no-store" });
  if (!response.ok) throw new Error("could not load " + path);
  return response;
}

// ---------- The card ----------

const uncaptured: string[] = [];   // messages of uncapturederror since the last click
let deviceLost = false;

async function isLost(device: GPUDevice): Promise<boolean> {
  return (await Promise.race([device.lost, Promise.resolve(null)])) !== null;
}

async function throwIfCardFailed(device: GPUDevice): Promise<void> {
  if (await isLost(device)) throw new Error("the graphics card was lost");
  if (uncaptured.length > 0) throw new Error("graphics card error: " + uncaptured.join("; "));
}

function listen(device: GPUDevice): void {
  device.addEventListener("uncapturederror", (event) => {
    uncaptured.push(event.error.message);
    clearResult();
    say("status", "No dose. Graphics card error: " + event.error.message);
  });
  void device.lost.then((info) => {
    deviceLost = true;
    runButton.disabled = true;
    clearResult();
    say("status", "No dose. The graphics card was lost: " + info.message + " Load the page again.");
  });
}

async function prepareCard(): Promise<void> {
  try {
    if (!navigator.gpu) throw new Error("this browser has no WebGPU");
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) throw new Error("no graphics card found");
    const { vendor, architecture, isFallbackAdapter } = adapter.info;
    say("card", `Vendor: ${vendor}. Architecture: ${architecture}.`);
    if (isFallbackAdapter) throw new Error("this is not a real graphics card");
    const device = await adapter.requestDevice();
    listen(device);

    say("card-test", "Testing the math of this card. Please wait.");
    const test = await runDeviceTest(device);
    if (test.pass !== true) throw new Error("the math of this card is not within the limits");
    await throwIfCardFailed(device);

    say("card-test", "The math of this card is within the limits.");
    runButton.addEventListener("click", () => void runOnce(device, vendor, architecture));
    runButton.disabled = false;
  } catch (error) {
    say("card-test", "This card gives no dose: " + messageOf(error) + ".");
  }
}

// ---------- One run ----------

let doseJson = "";   // what the save button saves: the run that is shown

function clearResult(): void {
  doseJson = "";
  saveButton.disabled = true;
  element("result").hidden = true;
  for (const id of ["numbers", "how-sure", "curve", "picture"]) element(id).replaceChildren();
}

function readSettings(): Settings {
  const seed = element<HTMLInputElement>("seed").valueAsNumber;
  const photons = element<HTMLInputElement>("photons").valueAsNumber;
  if (seed >= 1000000 && seed <= 1999999) throw new Error("refused: seeds 1000000 to 1999999 are only for B1");
  if (seed >= 3000000 && seed <= 3999999) throw new Error("refused: seeds 3000000 to 3999999 are only for the hidden case");
  return {
    seed, photons,
    runNumber: crypto.getRandomValues(new Uint32Array(1))[0],
    photonsPerJob: 200000,
    startEnergy: 510.99891, cutoff: 10, beamSize: 10,
    face: [0, 0, 0], direction: [0, 0, 1],
  };
}

// The row "Reading back" of section 7.5.
async function readBack(device: GPUDevice, source: GPUBuffer, words: number): Promise<Uint32Array> {
  const size = words * BYTES_PER_WORD;
  for (const kind of ERROR_KINDS) device.pushErrorScope(kind);
  let reading: GPUBuffer | undefined;
  let mapped: Promise<undefined> | undefined;
  let scopes: Promise<GPUError | null>[] = [];
  try {
    try {
      reading = device.createBuffer({ size, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
      device.queue.writeBuffer(reading, 0, new Uint32Array(words).fill(FILLER));
      const encoder = device.createCommandEncoder();
      encoder.copyBufferToBuffer(source, 0, reading, 0, size);
      device.queue.submit([encoder.finish()]);
      mapped = reading.mapAsync(GPUMapMode.READ);
    } finally {
      scopes = ERROR_KINDS.map(() => device.popErrorScope());
    }
    const errors: string[] = [];
    for (const done of await Promise.allSettled([mapped, ...scopes])) {
      if (done.status === "rejected") errors.push(messageOf(done.reason));
      else if (done.value) errors.push(done.value.message);
    }
    if (errors.length > 0) throw new Error("graphics card error: " + errors.join("; "));
    await throwIfCardFailed(device);
    return new Uint32Array(reading.getMappedRange().slice(0));
  } finally {
    reading?.destroy();
  }
}

// Counter i has its low word at 2i and its high word at 2i + 1.
function countersOf(words: Uint32Array, layout: Layout): bigint[] {
  return Array.from({ length: layout.C_PHOTON_SUM + 1 },
    (_, i) => BigInt(words[2 * i + 1]) * 4294967296n + BigInt(words[2 * i]));
}

function sum(values: bigint[]): bigint {
  return values.reduce((total, value) => total + value, 0n);
}

// Every row of section 9.2. Gives the rules that are broken.
function brokenRules(words: Uint32Array, counters: bigint[], layout: Layout, s: Settings): string[] {
  const broken: string[] = [];
  const rule = (ok: boolean, name: string) => { if (!ok) broken.push(name); };
  const word = (place: number) => BigInt(words[place]);
  const n = BigInt(s.photons);
  const slices = counters.slice(layout.C_SLICE, layout.C_SLICE + layout.SLICES);
  const startCounts = BigInt(Math.round(Math.fround(s.startEnergy) * COUNTS_PER_KEV));

  rule(!words.includes(FILLER), "no filler is left");
  rule(words[layout.W_SEED] === s.seed, "the seed is the one that was asked for");
  rule(words[layout.W_RUN_NUMBER] === s.runNumber, "the run number is the one that was asked for");
  rule(words[layout.W_PHOTONS] === s.photons, "the number of photons is the one that was asked for");
  rule(words.slice(layout.W_ERRORS, layout.W_SEED).every((count) => count === 0), "all nine error words are 0");
  rule(word(layout.W_FINISHED) === n, "finished = photons");
  rule(counters[layout.C_PHOTON_SUM] === n * (n - 1n) / 2n, "sum of the photon numbers = n (n - 1) / 2");
  rule(word(layout.W_PHOTOELECTRIC) + word(layout.W_CUTOFF) + word(layout.W_LEFT) === n,
    "photoelectric + cutoff + left = photons");
  const firstHits = Array.from(words.slice(layout.W_FIRST_HITS, layout.W_FIRST_HITS + layout.SLICES), BigInt);
  rule(sum(firstHits) + word(layout.W_NO_HIT) === n, "first hits + no hit = photons");
  rule(startCounts === START_COUNTS, "counts of the start energy");
  rule(sum(slices) + counters[layout.C_LEFT] === n * startCounts,
    "slices + energy that left = photons x counts of the start energy");
  rule(slices.every((slice, k) => {
    const first = layout.C_PICTURE + k * layout.BINS;
    return sum(counters.slice(first, first + layout.BINS)) === slice;
  }), "every column of the dose picture adds up to its slice");
  return broken;
}

async function sha256(text: string): Promise<string> {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
  return Array.from(digest, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function howSure(vendor: string, architecture: string): Promise<string> {
  try {
    const status = await (await load("b1_status.json")).json();
    if (vendor === "nvidia" && architecture === "ampere" && status.passed === true
      && status.shader_sha256 === await sha256(await shaderText())) {
      return "B1 passed on an RTX 3050 Laptop. Your card: nvidia ampere, maybe not the same one.";
    }
  } catch {
    // No file, or it can't be read: not checked.
  }
  return "not checked on this graphics card";
}

async function runOnce(device: GPUDevice, vendor: string, architecture: string): Promise<void> {
  runButton.disabled = true;
  clearResult();
  uncaptured.length = 0;
  say("status", "Running.");
  let buffers: GPUBuffer[] = [];
  try {
    const settings = readSettings();
    const layout: Layout = await (await load("engine/layout.json")).json();
    const table = new Float32Array(await (await load("engine/table.bin")).arrayBuffer());

    const start = performance.now();
    const { result, record } = await run(device, table, settings);
    buffers = [result, record];
    const words = await readBack(device, result, layout.RESULT_WORDS);
    const seconds = (performance.now() - start) / 1000;

    const sure = await howSure(vendor, architecture);
    await throwIfCardFailed(device);
    const counters = countersOf(words, layout);
    const broken = brokenRules(words, counters, layout, settings);
    if (broken.length > 0) throw new Error("this check failed: " + broken.join("; "));

    // From here on nothing waits, so no error can come in between.
    const keV = (counter: bigint) => Number(counter) / COUNTS_PER_KEV;
    const curve = counters.slice(layout.C_SLICE, layout.C_SLICE + layout.SLICES)
      .map((counter) => keV(counter) / (SLICE_MASS_G * settings.photons));
    const picture = counters.slice(layout.C_PICTURE, layout.C_PICTURE + layout.SLICES * layout.BINS)
      .map((counter) => keV(counter) / (CELL_MASS_G * settings.photons));
    drawCurve(curve);
    drawPicture(picture, layout);
    say("numbers", `Photons: ${settings.photons}. Seed: ${settings.seed}. Time: ${seconds.toFixed(2)} s.`);
    say("how-sure", sure);
    doseJson = JSON.stringify({ seed: settings.seed, photons: settings.photons, counters: counters.map(String), curve, picture });
    element("result").hidden = false;
    saveButton.disabled = false;
    say("status", "Finished.");
  } catch (error) {
    clearResult();
    say("status", "No dose. " + messageOf(error) + "." + (deviceLost ? " Load the page again." : ""));
  } finally {
    for (const buffer of buffers) buffer.destroy();
    runButton.disabled = deviceLost;
  }
}

function save(): void {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([doseJson], { type: "application/json" }));
  link.download = "dose.json";
  link.click();
}

// ---------- The two drawings. Only shapes, places, sizes and the colour of a cell ----------

const LEFT = 80;
const TOP = 20;
const WIDTH = 640;
const CURVE_WIDTH = 520;
const CURVE_HEIGHT = 300;
const CELL = 14;
const STRIPS = 60;
const STRIP_WIDTH = 18;
const TICK = 6;

function add(svg: Element, tag: string, className: string, places: Record<string, string | number>, text = ""): void {
  const part = document.createElementNS(svg.namespaceURI, tag);
  part.setAttribute("class", className);
  for (const [name, value] of Object.entries(places)) part.setAttribute(name, String(value));
  part.textContent = text;
  svg.append(part);
}

// Round steps from 0 to at most the highest value.
function doseTicks(highest: number): number[] {
  const rough = highest / 5;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = power * ([1, 2, 5].find((factor) => factor * power >= rough) ?? 10);
  return Array.from({ length: Math.floor(highest / step) + 1 }, (_, i) => Number((i * step).toPrecision(3)));
}

// Depth axis from 0 to 30 cm, below both drawings.
function depthAxis(svg: Element, width: number, bottom: number): void {
  add(svg, "line", "axis", { x1: LEFT, x2: LEFT + width, y1: bottom, y2: bottom });
  for (let depth = 0; depth <= BOX_LENGTH_CM; depth += 5) {
    const x = LEFT + depth / BOX_LENGTH_CM * width;
    add(svg, "line", "axis", { x1: x, x2: x, y1: bottom, y2: bottom + TICK });
    add(svg, "text", "tick-below", { x, y: bottom + 20 }, String(depth));
  }
  add(svg, "text", "label-below", { x: LEFT + width / 2, y: bottom + 42 }, "Depth (cm)");
}

function leftTick(svg: Element, y: number, text: string): void {
  add(svg, "line", "axis", { x1: LEFT - TICK, x2: LEFT, y1: y, y2: y });
  add(svg, "text", "tick-left", { x: LEFT - 10, y }, text);
}

function sideLabel(svg: Element, x: number, y: number, text: string): void {
  add(svg, "text", "label-side", { transform: `translate(${x} ${y}) rotate(-90)` }, text);
}

// One flat piece for each slice, because each number is the dose of a whole slice.
function drawCurve(curve: number[]): void {
  const svg = element("curve");
  const bottom = TOP + CURVE_HEIGHT;
  const highest = Math.max(...curve);
  const xOf = (slice: number) => LEFT + slice / curve.length * CURVE_WIDTH;
  const yOf = (dose: number) => bottom - dose / highest * CURVE_HEIGHT;
  svg.setAttribute("viewBox", `0 0 ${WIDTH} ${bottom + 50}`);
  depthAxis(svg, CURVE_WIDTH, bottom);
  add(svg, "line", "axis", { x1: LEFT, x2: LEFT, y1: TOP, y2: bottom });
  for (const dose of doseTicks(highest)) leftTick(svg, yOf(dose), String(dose));
  sideLabel(svg, 16, TOP + CURVE_HEIGHT / 2, `Dose (${DOSE_UNIT})`);
  const points = curve.flatMap((dose, k) => [`${xOf(k)},${yOf(dose)}`, `${xOf(k + 1)},${yOf(dose)}`]);
  add(svg, "polyline", "curve-line", { points: points.join(" ") });
}

// From light (0) to dark (1).
function cellColour(share: number): string {
  const mix = (light: number, dark: number) => Math.round(light + share * (dark - light));
  return `rgb(${mix(240, 8)}, ${mix(246, 40)}, ${mix(252, 100)})`;
}

// Seen from the side: depth to the right, x upwards.
function drawPicture(picture: number[], layout: Layout): void {
  const svg = element("picture");
  const width = layout.SLICES * CELL;
  const height = layout.BINS * CELL;
  const bottom = TOP + height;
  const highest = Math.max(...picture);
  svg.setAttribute("viewBox", `0 0 ${WIDTH} ${bottom + 50}`);
  picture.forEach((dose, i) => {
    const slice = Math.floor(i / layout.BINS);
    const bin = i % layout.BINS;
    add(svg, "rect", "cell", { x: LEFT + slice * CELL, y: bottom - (bin + 1) * CELL, width: CELL, height: CELL,
      fill: cellColour(dose / highest) });
  });
  depthAxis(svg, width, bottom);
  add(svg, "line", "axis", { x1: LEFT, x2: LEFT, y1: TOP, y2: bottom });
  for (let x = -BOX_HALF_WIDTH_CM; x <= BOX_HALF_WIDTH_CM; x += 5) {
    leftTick(svg, bottom - (x + BOX_HALF_WIDTH_CM) / (2 * BOX_HALF_WIDTH_CM) * height, String(x));
  }
  sideLabel(svg, 30, TOP + height / 2, "x (cm)");

  const scaleLeft = LEFT + width + 24;
  const scaleRight = scaleLeft + STRIP_WIDTH;
  for (let i = 0; i < STRIPS; i++) {
    add(svg, "rect", "cell", { x: scaleLeft, y: bottom - (i + 1) * height / STRIPS, width: STRIP_WIDTH, height: height / STRIPS,
      fill: cellColour((i + 0.5) / STRIPS) });
  }
  for (const dose of doseTicks(highest)) {
    const y = bottom - dose / highest * height;
    add(svg, "line", "axis", { x1: scaleRight, x2: scaleRight + TICK, y1: y, y2: y });
    add(svg, "text", "tick-right", { x: scaleRight + 10, y }, String(dose));
  }
  sideLabel(svg, WIDTH - 20, TOP + height / 2, `Dose (${DOSE_UNIT})`);
}

saveButton.addEventListener("click", save);
void prepareCard();
