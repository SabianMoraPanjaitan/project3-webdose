export interface Settings { seed: number; runNumber: number; photons: number; photonsPerJob: number;
  startEnergy: number; cutoff: number; beamSize: number;
  face: [number, number, number]; direction: [number, number, number];
  reverseJobs?: boolean; workgroupSize?: number }     // the last two only for the same-bits test

const ERROR_KINDS: GPUErrorFilter[] = ["validation", "out-of-memory", "internal"];
const BYTES_PER_WORD = 4;

// tsc writes this file to build/engine/, the other files stay in engine/.
async function loadText(name: string): Promise<string> {
  const response = await fetch(new URL("../../engine/" + name, import.meta.url));
  if (!response.ok) throw new Error("could not load " + name);
  return response.text();
}

// A whole number that fits in a u32. False for NaN too.
function isU32(x: number): boolean {
  return (x >>> 0) === x;
}

// The rows "Refuse" and "gap" of sections 7.5 and 7.1. Gives the gap.
function checkSettings(s: Settings, workgroupSize: number): number {
  const refuse = (why: string): never => { throw new Error("refused: " + why); };
  const [x, y, z] = s.face;
  const [dx, dy, dz] = s.direction;

  const all = [s.seed, s.runNumber, s.photons, s.photonsPerJob, s.startEnergy, s.cutoff, s.beamSize,
    x, y, z, dx, dy, dz, workgroupSize];
  if (!all.every((value) => Number.isFinite(value))) refuse("a setting is NaN or infinite");
  if (![s.seed, s.runNumber, s.photons, s.photonsPerJob, workgroupSize].every(isU32)) {
    refuse("seed, run number, photons, photons per job or workgroup size is not a whole number that fits");
  }
  if (!(s.startEnergy >= 10 && s.startEnergy <= 512)) refuse("start energy");
  if (!(s.cutoff >= 10)) refuse("cutoff");
  if (!(s.photons >= 1000 && s.photons <= 400000000)) refuse("number of photons");
  if (!(s.photonsPerJob >= 1 && workgroupSize >= 1)) refuse("photons per job or workgroup size");
  if (!(Math.ceil(s.photonsPerJob / workgroupSize) <= 65535)) refuse("too many workgroups in a job");

  const inBox = Math.abs(x) <= 15 && Math.abs(y) <= 15 && z >= 0 && z <= 30;
  // One entry for each side that the face point lies on: the part of the direction that points into the box.
  const inward: number[] = [];
  if (z === 0) inward.push(dz);
  if (z === 30) inward.push(-dz);
  if (x === -15) inward.push(dx);
  if (x === 15) inward.push(-dx);
  if (y === -15) inward.push(dy);
  if (y === 15) inward.push(-dy);
  if (!(inBox && inward.length === 1)) refuse("face is not on exactly one side of the box");
  if (!(inward[0] >= 0.01)) refuse("direction does not point into the box, or almost only grazes it");
  if (!(Math.abs(Math.hypot(dx, dy, dz) - 1) <= 0.00001)) refuse("length of the direction");

  if (!(s.beamSize >= 0)) refuse("beam size");
  if (s.beamSize > 0 && !(z === 0 || z === 30)) refuse("a square beam only goes through a z face");
  if (!(Math.abs(x) + s.beamSize / 2 <= 15 && Math.abs(y) + s.beamSize / 2 <= 15)) {
    refuse("the square sticks out of the face");
  }
  return 0.1 / inward[0];
}

async function checkTable(table: Float32Array<ArrayBuffer>): Promise<void> {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", table));
  const expected = JSON.parse(await loadText("table.json")).table_sha256;
  const hex = Array.from(digest, (byte) => byte.toString(16).padStart(2, "0")).join("");
  if (hex !== expected) throw new Error("refused: table hash");
}

// The uniform buffer of section 7.1, in its order.
function settingsBytes(s: Settings, gap: number, firstPhoton: number, jobPhotons: number): ArrayBuffer {
  const bytes = new ArrayBuffer(64);
  const view = new DataView(bytes);
  let at = 0;
  const u32 = (value: number) => { view.setUint32(at, value, true); at += BYTES_PER_WORD; };
  const f32 = (value: number) => { view.setFloat32(at, value, true); at += BYTES_PER_WORD; };
  u32(s.seed);
  u32(s.runNumber);
  u32(firstPhoton);
  u32(jobPhotons);
  f32(s.startEnergy);
  f32(s.cutoff);
  f32(s.beamSize);
  f32(gap);
  for (const value of s.face) f32(value);
  u32(s.photons);
  for (const value of s.direction) f32(value);
  u32(0);
  return bytes;
}

// Closes the three scopes at once. Never rejects, a failed pop counts as an error.
async function closeScopes(device: GPUDevice): Promise<string[]> {
  const pops = await Promise.allSettled(ERROR_KINDS.map(() => device.popErrorScope()));
  return pops.flatMap((pop) => {
    if (pop.status === "rejected") return [String(pop.reason)];
    return pop.value ? [pop.value.message] : [];
  });
}

// Does the work inside the three scopes. They are closed again, also when the work throws.
function inScopes<T>(device: GPUDevice, work: () => T): { value: T; errors: Promise<string[]> } {
  for (const kind of ERROR_KINDS) device.pushErrorScope(kind);
  let value: T;
  try {
    value = work();
  } catch (error) {
    void closeScopes(device);
    throw error;
  }
  return { value, errors: closeScopes(device) };
}

function throwIfAny(errors: string[]): void {
  if (errors.length > 0) throw new Error("graphics card error: " + errors.join("; "));
}

export async function run(device: GPUDevice, table: Float32Array, s: Settings): Promise<{ result: GPUBuffer; record: GPUBuffer }> {
  const workgroupSize = s.workgroupSize ?? 64;
  const gap = checkSettings(s, workgroupSize);
  const tableCopy = new Float32Array(table);
  await checkTable(tableCopy);
  const { layout, code } = await loadShader();
  if ((await Promise.race([device.lost, Promise.resolve(null)])) !== null) throw new Error("refused: the device is lost");

  const buffers: GPUBuffer[] = [];
  const newBuffer = (size: number, usage: GPUBufferUsageFlags): GPUBuffer => {
    const buffer = device.createBuffer({ size, usage });
    buffers.push(buffer);
    return buffer;
  };
  try {
    const setup = inScopes(device, () => {
      const settings = newBuffer(64, GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST);
      const tableBuffer = newBuffer(tableCopy.byteLength, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST);
      const result = newBuffer(layout.RESULT_WORDS * BYTES_PER_WORD, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC);
      const record = newBuffer(layout.RECORD_PHOTONS * layout.RECORD_WORDS * BYTES_PER_WORD,
        GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC);
      device.queue.writeBuffer(tableBuffer, 0, tableCopy);
      const pipeline = device.createComputePipeline({
        layout: "auto",
        compute: { module: device.createShaderModule({ code }), entryPoint: "main", constants: { WG: workgroupSize } },
      });
      const bindGroup = device.createBindGroup({
        layout: pipeline.getBindGroupLayout(0),
        entries: [settings, tableBuffer, result, record].map((buffer, binding) => ({ binding, resource: { buffer } })),
      });
      return { settings, tableBuffer, result, record, pipeline, bindGroup };
    });
    throwIfAny(await setup.errors);
    const { settings, tableBuffer, result, record, pipeline, bindGroup } = setup.value;

    const firstPhotons: number[] = [];
    for (let first = 0; first < s.photons; first += s.photonsPerJob) firstPhotons.push(first);
    if (s.reverseJobs) firstPhotons.reverse();

    const jobErrors = firstPhotons.map((first) => inScopes(device, () => {
      const jobPhotons = Math.min(s.photonsPerJob, s.photons - first);
      device.queue.writeBuffer(settings, 0, settingsBytes(s, gap, first, jobPhotons));
      const encoder = device.createCommandEncoder();
      const pass = encoder.beginComputePass();
      pass.setPipeline(pipeline);
      pass.setBindGroup(0, bindGroup);
      pass.dispatchWorkgroups(Math.ceil(jobPhotons / workgroupSize), 1, 1);
      pass.end();
      device.queue.submit([encoder.finish()]);
    }).errors);
    throwIfAny((await Promise.all(jobErrors)).flat());

    settings.destroy();
    tableBuffer.destroy();
    return { result, record };
  } catch (error) {
    for (const buffer of buffers) buffer.destroy();
    throw error;
  }
}

// Loads the three files once. Gives the layout and the final shader of section 5.
async function loadShader(): Promise<{ layout: Record<string, number>; code: string }> {
  const [layoutText, functions, engine] = await Promise.all(
    ["layout.json", "functions.wgsl", "engine.wgsl"].map(loadText));
  const layout: Record<string, number> = JSON.parse(layoutText);
  const lines = Object.entries(layout).map(([name, value]) => `const ${name} = ${value};\n`);
  return { layout, code: lines.join("") + functions + engine };
}

export async function shaderText(): Promise<string> {
  return (await loadShader()).code;
}
