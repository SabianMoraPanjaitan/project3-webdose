// WebGPU test harness (METHODOLOGY.md §4, §5, §7.2, §7.5, §9.1, §9.3).
import { runDeviceTest } from "./device_test.js";
import * as StubEngine from "./stub/engine.js";
import * as RealEngine from "../engine/engine.js";
import type { Settings } from "../engine/engine.js";

const FILLER = 0xdeadbeef;
const RESULT_WORDS = 2272;
const RECORD_WORDS = 16000;
const ERROR_SCOPES: readonly GPUErrorFilter[] = ["validation", "out-of-memory", "internal"];
const RUN_TOKEN = new URLSearchParams(window.location.search).get("token") ?? "";

interface DispatchLog {
  x: number;
  y: number;
  z: number;
}

interface RecordedSettings {
  seed: number;
  runNumber: number;
  first_photon: number;
  job_photons: number;
  startEnergy: number;
  cutoff: number;
  beamSize: number;
  gap: number;
  face: [number, number, number];
  photons: number;
  direction: [number, number, number];
  unused: number;
}

interface JobLog {
  first_photon: number;
  job_photons: number;
  workgroups: number;
  workgroups_y: number;
  workgroups_z: number;
  dispatches: DispatchLog[];
  settings: RecordedSettings | null;
}

interface HarnessPlan {
  mode: string;
  table: number[];
  table_sha256: string;
  layout: Record<string, number>;
  functions_wgsl: string;
  engine_wgsl?: string;
  shaders: Record<string, string>;
  t1_inputs?: Array<{ c: [number, number, number, number]; k: [number, number] }>;
  t10_edges?: Record<string, number[]>;
  t11_dirs?: Array<[number, number, number]>;
  engine_runs?: Array<{
    id: string;
    settings: Settings & { firstPhoton?: number };
    custom_table?: number[];
    skip_run_wrapper?: boolean;
  }>;
  job_time_spec?: {
    id: string;
    settings: Settings & { firstPhoton?: number };
  };
  seed_t5?: number;
  seed_t7?: number;
  seed_t10?: number;
  seed_t11?: number;
  t15a_bits?: number[];
  small_only?: string[];
  photons_per_job?: number;
  post_each?: boolean;
}

function setStatus(msg: string): void {
  const el = document.getElementById("status");
  if (el) el.textContent = msg;
}

async function sha256Hex(textOrBytes: string | ArrayBuffer | Uint8Array): Promise<string> {
  let buf: ArrayBuffer;
  if (typeof textOrBytes === "string") {
    buf = new TextEncoder().encode(textOrBytes).buffer;
  } else if (textOrBytes instanceof Uint8Array) {
    buf = textOrBytes.buffer.slice(textOrBytes.byteOffset, textOrBytes.byteOffset + textOrBytes.byteLength) as ArrayBuffer;
  } else {
    buf = textOrBytes;
  }
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function layoutConsts(layout: Record<string, number>): string {
  return Object.entries(layout)
    .map(([k, v]) => `const ${k} = ${v};`)
    .join("\n") + "\n";
}

function randomRunNumber(): number {
  const arr = new Uint32Array(1);
  crypto.getRandomValues(arr);
  return arr[0] >>> 0;
}

function makeSettingsBuffer(s: {
  seed: number;
  runNumber: number;
  firstPhoton: number;
  jobPhotons: number;
  startEnergy: number;
  cutoff: number;
  beamSize: number;
  gap: number;
  face: [number, number, number];
  photons: number;
  direction: [number, number, number];
}): ArrayBuffer {
  const ab = new ArrayBuffer(64);
  const u32 = new Uint32Array(ab);
  const f32 = new Float32Array(ab);
  u32[0] = s.seed >>> 0;
  u32[1] = s.runNumber >>> 0;
  u32[2] = s.firstPhoton >>> 0;
  u32[3] = s.jobPhotons >>> 0;
  f32[4] = s.startEnergy;
  f32[5] = s.cutoff;
  f32[6] = s.beamSize;
  f32[7] = s.gap;
  f32[8] = s.face[0];
  f32[9] = s.face[1];
  f32[10] = s.face[2];
  u32[11] = s.photons >>> 0;
  f32[12] = s.direction[0];
  f32[13] = s.direction[1];
  f32[14] = s.direction[2];
  u32[15] = 0;
  return ab;
}

function computeGap(face: [number, number, number], dir: [number, number, number]): number {
  if (face[2] === 0 || face[2] === 30) return 0.1 / Math.abs(dir[2]);
  if (face[0] === -15 || face[0] === 15) return 0.1 / Math.abs(dir[0]);
  return 0.1 / Math.abs(dir[1]);
}

async function isDeviceLost(device: GPUDevice): Promise<GPUDeviceLostInfo | null> {
  return Promise.race([device.lost, Promise.resolve(null)]);
}

class ScopedError extends Error {
  scopeErrors: string[];
  original: unknown;
  constructor(original: unknown, scopeErrors: string[]) {
    super(original instanceof Error ? original.message : String(original));
    this.original = original;
    this.scopeErrors = scopeErrors;
  }
}

async function withErrorScopes<T>(
  device: GPUDevice,
  label: string,
  fn: () => Promise<T>
): Promise<{ value: T; scopeErrors: string[] }> {
  for (const sc of ERROR_SCOPES) device.pushErrorScope(sc);
  let val!: T;
  let caughtErr: unknown = null;
  let hasErr = false;
  try {
    val = await fn();
  } catch (e) {
    caughtErr = e;
    hasErr = true;
  }
  const scopeErrors: string[] = [];
  for (let i = ERROR_SCOPES.length - 1; i >= 0; i--) {
    try {
      const err = await device.popErrorScope();
      if (err) scopeErrors.push(`${label}[${ERROR_SCOPES[i]}]: ${err.message}`);
    } catch (popErr) {
      scopeErrors.push(`${label}[${ERROR_SCOPES[i]}]: popErrorScope failed: ${String(popErr)}`);
    }
  }
  if (hasErr) {
    if (scopeErrors.length > 0) {
      throw new ScopedError(caughtErr, scopeErrors);
    }
    throw caughtErr;
  }
  return { value: val, scopeErrors };
}

function decodeCountersBigInt(words: Uint32Array): string[] {
  const out: string[] = new Array(1112);
  for (let i = 0; i < 1112; i++) {
    out[i] = (BigInt(words[2 * i + 1]) * 4294967296n + BigInt(words[2 * i])).toString();
  }
  return out;
}

async function readBufferWithFiller(
  device: GPUDevice,
  src: GPUBuffer,
  wordCount: number,
  opts: { copyBytes?: number; ignoreFiller?: boolean } = {}
): Promise<{ data: Uint32Array; fillerFound: boolean; deviceLost: boolean; scopeErrors: string[] }> {
  const { value, scopeErrors } = await withErrorScopes(device, "readback", async () => {
    const bytes = wordCount * 4;
    const copyBytes = opts.copyBytes ?? bytes;
    const readBuf = device.createBuffer({
      size: bytes,
      usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST,
      mappedAtCreation: true,
    });
    new Uint32Array(readBuf.getMappedRange()).fill(FILLER);
    readBuf.unmap();

    const enc = device.createCommandEncoder();
    if (copyBytes > 0) {
      enc.copyBufferToBuffer(src, 0, readBuf, 0, copyBytes);
    }
    device.queue.submit([enc.finish()]);
    await readBuf.mapAsync(GPUMapMode.READ);
    const lost = await isDeviceLost(device);
    const data = new Uint32Array(readBuf.getMappedRange().slice(0));
    readBuf.unmap();
    readBuf.destroy();
    const fillerFound = opts.ignoreFiller ? false : data.some((w) => w === FILLER);
    return { data, fillerFound, deviceLost: lost !== null };
  });
  return { ...value, scopeErrors };
}

function u32ToBase64(arr: Uint32Array): string {
  const bytes = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength);
  let bin = "";
  const step = 0x8000;
  for (let i = 0; i < bytes.length; i += step) {
    bin += String.fromCharCode(...bytes.subarray(i, i + step));
  }
  return btoa(bin);
}

// Wrap a GPUDevice to intercept shader modules, jobs, uniform writes, bind groups, and submits (§9.1, point 10)
function wrapDevice(
  device: GPUDevice,
  opts: {
    shaderMutator?: (code: string) => string;
    forceErrorScope?: { kind: GPUErrorFilter; phase: "setup" | "after_submit" } | null;
    trackJobTiming?: boolean;
  } = {}
): {
  wrapped: GPUDevice;
  shaders: Array<{ sha256: string; code: string }>;
  jobs: JobLog[];
  observedScopeErrors: string[];
  injectedScopeError: () => boolean;
  actualSettings: () => Record<string, unknown> | null;
  recorderError: () => string | null;
  jobDonePromise: () => Promise<number> | null;
  jobSubmitStartMs: () => number | null;
  clearLog: () => void;
  flushShaders: () => Promise<void>;
} {
  const shaders: Array<{ sha256: string; code: string }> = [];
  const shaderPromises: Promise<void>[] = [];
  const jobs: JobLog[] = [];
  const scopeStack: GPUErrorFilter[] = [];
  const observedScopeErrors: string[] = [];
  const recorderErrors: string[] = [];
  const bufferMeta = new Map<GPUBuffer, { size: number; usage: number }>();
  const uniformBuffers = new Set<GPUBuffer>();
  const bindGroupBinding0 = new Map<GPUBindGroup, { buffer: GPUBuffer; offset: number; size?: number }>();
  let pendingSettings: RecordedSettings | null = null;
  let pendingWriteBuf: GPUBuffer | null = null;
  const cmdBufDispatches = new WeakMap<GPUCommandBuffer, DispatchLog[]>();
  let firstSettings: RecordedSettings | null = null;
  let forceErr = opts.forceErrorScope ?? null;
  let forceScopeInjected = false;
  let submitCount = 0;
  let submitStartMs: number | null = null;
  let submitDonePromise: Promise<number> | null = null;

  const recordViolation = (msg: string) => {
    if (recorderErrors.length < 20) recorderErrors.push(msg);
  };

  const isUniformBuffer = (buf: GPUBuffer): boolean => {
    const m = bufferMeta.get(buf);
    return m !== undefined && (m.usage & GPUBufferUsage.UNIFORM) !== 0;
  };

  const origCreateBuffer = device.createBuffer.bind(device);
  const origCreateBindGroup = device.createBindGroup.bind(device);
  const origCreateShaderModule = device.createShaderModule.bind(device);
  const origCreateCommandEncoder = device.createCommandEncoder.bind(device);
  const origWriteBuffer = device.queue.writeBuffer.bind(device.queue);
  const origSubmit = device.queue.submit.bind(device.queue);
  const origOnDone = device.queue.onSubmittedWorkDone.bind(device.queue);
  const origPushScope = device.pushErrorScope.bind(device);
  const origPopScope = device.popErrorScope.bind(device);

  const wrappedQueue = new Proxy(device.queue, {
    get(target, prop) {
      if (prop === "writeBuffer") {
        return (
          buffer: GPUBuffer,
          bufferOffset: number,
          data: BufferSource | SharedArrayBuffer,
          dataOffset?: number,
          size?: number
        ) => {
          let ab: ArrayBuffer | null = null;
          let byteLen = 0;
          if (data instanceof ArrayBuffer || (typeof SharedArrayBuffer !== "undefined" && data instanceof SharedArrayBuffer)) {
            const off = dataOffset ?? 0;
            byteLen = size ?? (data.byteLength - off);
            if (byteLen === 64 && off >= 0 && off + 64 <= data.byteLength) {
              ab = data.slice(off, off + 64) as ArrayBuffer;
            }
          } else if (ArrayBuffer.isView(data)) {
            const elemBytes = "BYTES_PER_ELEMENT" in data
              ? (data as unknown as { BYTES_PER_ELEMENT: number }).BYTES_PER_ELEMENT
              : 1;
            const off = data.byteOffset + (dataOffset ?? 0) * elemBytes;
            byteLen = (size ?? (data.byteLength / elemBytes - (dataOffset ?? 0))) * elemBytes;
            if (byteLen === 64 && off >= 0 && off + 64 <= data.buffer.byteLength) {
              ab = data.buffer.slice(off, off + 64) as ArrayBuffer;
            }
          }
          if (isUniformBuffer(buffer)) {
            const meta = bufferMeta.get(buffer);
            if (bufferOffset !== 0 || byteLen !== 64 || !ab) {
              recordViolation(`partial_or_offset_uniform_write(offset=${bufferOffset}, size=${byteLen})`);
            } else if (meta && meta.size !== 64) {
              recordViolation(`uniform_buffer_size_not_64(size=${meta.size})`);
            } else if (pendingWriteBuf !== null) {
              recordViolation("multiple_uniform_writes_before_submit");
            } else {
              const u = new Uint32Array(ab);
              const f = new Float32Array(ab);
              const rec: RecordedSettings = {
                seed: u[0],
                runNumber: u[1],
                first_photon: u[2],
                job_photons: u[3],
                startEnergy: f[4],
                cutoff: f[5],
                beamSize: f[6],
                gap: f[7],
                face: [f[8], f[9], f[10]],
                photons: u[11],
                direction: [f[12], f[13], f[14]],
                unused: u[15],
              };
              pendingSettings = rec;
              pendingWriteBuf = buffer;
              if (!firstSettings) {
                firstSettings = rec;
              }
            }
          }
          return origWriteBuffer(buffer, bufferOffset, data as BufferSource, dataOffset, size);
        };
      }
      if (prop === "submit") {
        return (cmds: Iterable<GPUCommandBuffer>) => {
          submitCount++;
          const cmdList = Array.from(cmds);
          const submittedDispatches: DispatchLog[] = [];
          for (const cb of cmdList) {
            const ds = cmdBufDispatches.get(cb);
            if (ds) submittedDispatches.push(...ds);
          }
          const isJob = pendingSettings !== null || submittedDispatches.length > 0;
          if (isJob) {
            const single = submittedDispatches.length === 1 ? submittedDispatches[0] : null;
            jobs.push({
              first_photon: pendingSettings ? pendingSettings.first_photon : -1,
              job_photons: pendingSettings ? pendingSettings.job_photons : -1,
              workgroups: single ? single.x : -1,
              workgroups_y: single ? single.y : -1,
              workgroups_z: single ? single.z : -1,
              dispatches: submittedDispatches.slice(),
              settings: pendingSettings,
            });
            pendingSettings = null;
            pendingWriteBuf = null;
          }
          if (opts.trackJobTiming && isJob && submitStartMs === null) {
            submitStartMs = performance.now();
            const res = origSubmit(cmdList);
            submitDonePromise = origOnDone().then(() => performance.now());
            return res;
          }
          return origSubmit(cmdList);
        };
      }
      const val = Reflect.get(target, prop, target);
      return typeof val === "function" ? val.bind(target) : val;
    },
  });

  const wrapped = new Proxy(device, {
    get(target, prop) {
      if (prop === "queue") return wrappedQueue;
      if (prop === "createBuffer") {
        return (desc: GPUBufferDescriptor) => {
          const buf = origCreateBuffer(desc);
          const isUniform = (desc.usage & GPUBufferUsage.UNIFORM) !== 0;
          bufferMeta.set(buf, {
            size: desc.size,
            usage: desc.usage,
          });
          if (isUniform) {
            if (uniformBuffers.size >= 1) {
              recordViolation("second_uniform_settings_buffer_created");
            }
            uniformBuffers.add(buf);
            if (desc.size !== 64) {
              recordViolation(`uniform_buffer_size_not_64(size=${desc.size})`);
            }
            if (desc.mappedAtCreation) {
              recordViolation("uniform_buffer_mappedAtCreation");
            }
            if ((desc.usage & GPUBufferUsage.MAP_WRITE) !== 0) {
              recordViolation("uniform_buffer_MAP_WRITE");
            }
            if ((desc.usage & GPUBufferUsage.STORAGE) !== 0) {
              recordViolation("uniform_buffer_STORAGE");
            }
            if (desc.usage !== (GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST)) {
              recordViolation(`uniform_buffer_usage_invalid(usage=${desc.usage})`);
            }
            const origMap = buf.mapAsync.bind(buf);
            buf.mapAsync = (mode: GPUMapModeFlags, offset?: number, size?: number) => {
              recordViolation("mapAsync_on_uniform_buffer");
              return origMap(mode, offset, size);
            };
          }
          return buf;
        };
      }
      if (prop === "createBindGroup") {
        return (desc: GPUBindGroupDescriptor) => {
          const bg = origCreateBindGroup(desc);
          for (const entry of desc.entries) {
            if (entry.binding === 0 && typeof entry.resource === "object" && entry.resource !== null && "buffer" in entry.resource) {
              const br = entry.resource as GPUBufferBinding;
              bindGroupBinding0.set(bg, {
                buffer: br.buffer,
                offset: br.offset ?? 0,
                size: br.size,
              });
            }
          }
          return bg;
        };
      }
      if (prop === "createShaderModule") {
        return (desc: GPUShaderModuleDescriptor) => {
          const code = opts.shaderMutator ? opts.shaderMutator(desc.code) : desc.code;
          shaderPromises.push(sha256Hex(code).then((h) => { shaders.push({ sha256: h, code }); }));
          return origCreateShaderModule({ ...desc, code });
        };
      }
      if (prop === "createCommandEncoder") {
        return (desc?: GPUCommandEncoderDescriptor) => {
          const enc = origCreateCommandEncoder(desc);
          const encDispatches: DispatchLog[] = [];
          const origFinish = enc.finish.bind(enc);
          enc.finish = (fdesc?: GPUCommandBufferDescriptor) => {
            const cb = origFinish(fdesc);
            cmdBufDispatches.set(cb, encDispatches.slice());
            encDispatches.length = 0;
            return cb;
          };
          const origCopy = enc.copyBufferToBuffer.bind(enc);
          enc.copyBufferToBuffer = ((...args: unknown[]) => {
            // Handle both WebGPU overloads: (src, dst, size?) and (src, srcOff, dst, dstOff, size?)
            const dst = (typeof args[1] === "number" ? args[2] : args[1]) as GPUBuffer | undefined;
            if (dst && isUniformBuffer(dst)) {
              recordViolation("copyBufferToBuffer_into_uniform_buffer");
            }
            return (origCopy as (...a: unknown[]) => void)(...args);
          }) as typeof enc.copyBufferToBuffer;
          const origCopyTex = enc.copyTextureToBuffer.bind(enc);
          enc.copyTextureToBuffer = ((
            source: GPUTexelCopyTextureInfo,
            destination: GPUTexelCopyBufferInfo,
            copySize: GPUExtent3DStrict
          ) => {
            if (destination?.buffer && isUniformBuffer(destination.buffer)) {
              recordViolation("copyTextureToBuffer_into_uniform_buffer");
            }
            return origCopyTex(source, destination, copySize);
          }) as typeof enc.copyTextureToBuffer;
          const origClear = enc.clearBuffer.bind(enc);
          enc.clearBuffer = (buffer: GPUBuffer, offset?: number, size?: number) => {
            if (isUniformBuffer(buffer)) {
              recordViolation("clearBuffer_on_uniform_buffer");
            }
            return origClear(buffer, offset, size);
          };
          const origBegin = enc.beginComputePass.bind(enc);
          enc.beginComputePass = (pdesc?: GPUComputePassDescriptor) => {
            const pass = origBegin(pdesc);
            let boundG0Buf: GPUBuffer | null = null;
            let boundG0Ok = false;
            const origSetBg = pass.setBindGroup.bind(pass);
            pass.setBindGroup = ((
              index: GPUIndex32,
              bindGroup: GPUBindGroup | null | undefined,
              ...rest: unknown[]
            ) => {
              if (index === 0) {
                boundG0Buf = null;
                boundG0Ok = false;
                if (bindGroup) {
                  const b0 = bindGroupBinding0.get(bindGroup);
                  if (b0 && isUniformBuffer(b0.buffer)) {
                    const meta = bufferMeta.get(b0.buffer);
                    let dynOffsetBad = false;
                    if (rest.length > 0 && rest[0] !== undefined) {
                      const d0 = rest[0];
                      if (Array.isArray(d0) && d0.some((v) => v !== 0)) dynOffsetBad = true;
                      if (d0 instanceof Uint32Array) {
                        const offStart = typeof rest[1] === "number" ? rest[1] : 0;
                        const offLen = typeof rest[2] === "number" ? rest[2] : d0.length;
                        for (let k = offStart; k < offStart + offLen; k++) {
                          if (d0[k] !== 0) dynOffsetBad = true;
                        }
                      }
                    }
                    if (b0.offset !== 0 || (b0.size !== undefined && b0.size !== 64) || !meta || meta.size !== 64 || dynOffsetBad) {
                      recordViolation("uniform_binding_offset_or_size_invalid");
                    } else {
                      boundG0Buf = b0.buffer;
                      boundG0Ok = true;
                    }
                  }
                }
              }
              return (origSetBg as (...args: unknown[]) => void)(index, bindGroup, ...rest);
            }) as typeof pass.setBindGroup;

            const origDispatch = pass.dispatchWorkgroups.bind(pass);
            pass.dispatchWorkgroups = (x: number, y?: number, z?: number) => {
              encDispatches.push({ x, y: y ?? 1, z: z ?? 1 });
              if (uniformBuffers.size > 0 || pendingSettings !== null) {
                if (!boundG0Ok || boundG0Buf === null || pendingWriteBuf === null || boundG0Buf !== pendingWriteBuf) {
                  recordViolation("dispatch_bound_settings_buffer_mismatch_or_unwritten");
                }
              }
              return origDispatch(x, y, z);
            };

            const origDispatchIndirect = pass.dispatchWorkgroupsIndirect.bind(pass);
            pass.dispatchWorkgroupsIndirect = (indirectBuffer: GPUBuffer, indirectOffset: GPUSize64) => {
              recordViolation("dispatchWorkgroupsIndirect_forbidden");
              encDispatches.push({ x: -1, y: -1, z: -1 });
              return origDispatchIndirect(indirectBuffer, indirectOffset);
            };
            return pass;
          };
          return enc;
        };
      }
      if (prop === "pushErrorScope") {
        return (filter: GPUErrorFilter) => {
          scopeStack.push(filter);
          return origPushScope(filter);
        };
      }
      if (prop === "popErrorScope") {
        return () => {
          // Gap 10: capture phase SYNCHRONOUSLY when popErrorScope is called, not when it resolves
          const callPhase: "setup" | "after_submit" = submitCount > 0 ? "after_submit" : "setup";
          const poppedFilter = scopeStack.pop();
          const shouldInject = Boolean(
            forceErr && !forceScopeInjected && poppedFilter === forceErr.kind && callPhase === forceErr.phase
          );
          if (shouldInject) {
            forceScopeInjected = true;
          }
          const injectKind = forceErr?.kind ?? poppedFilter;
          return (async () => {
            const realErr = await origPopScope();
            if (realErr && observedScopeErrors.length < 20) {
              observedScopeErrors.push(`${poppedFilter ?? "unknown"}: ${realErr.message}`);
            }
            if (shouldInject) {
              return { message: `Injected ${injectKind} (${callPhase}) error for Test 22` } as GPUError;
            }
            return realErr;
          })();
        };
      }
      const val = Reflect.get(target, prop, target);
      return typeof val === "function" ? val.bind(target) : val;
    },
  });

  return {
    wrapped,
    shaders,
    jobs,
    observedScopeErrors,
    injectedScopeError: () => forceScopeInjected,
    actualSettings: () => firstSettings as unknown as Record<string, unknown> | null,
    recorderError: () => (recorderErrors.length > 0 ? recorderErrors.join("; ") : null),
    jobDonePromise: () => submitDonePromise,
    jobSubmitStartMs: () => submitStartMs,
    clearLog: () => {
      shaders.length = 0;
      shaderPromises.length = 0;
      jobs.length = 0;
      scopeStack.length = 0;
      observedScopeErrors.length = 0;
      recorderErrors.length = 0;
      bufferMeta.clear();
      uniformBuffers.clear();
      bindGroupBinding0.clear();
      pendingSettings = null;
      pendingWriteBuf = null;
      firstSettings = null;
      submitCount = 0;
      forceScopeInjected = false;
      submitStartMs = null;
      submitDonePromise = null;
    },
    flushShaders: async () => {
      await Promise.all(shaderPromises);
    },
  };
}

interface T11InputCache {
  dirs: Array<[number, number, number]>;
  batches: Float32Array[]; // 9 x (2 * 1_000_000) interleaved cos, phi
  nz: Float32Array; // 5 * 100_000 interleaved dx, dy, dz, cos, phi
  edges: Float32Array; // 5 * 2 interleaved dx, dy, dz, cos, phi
}

async function fetchT11Inputs(plan: HarnessPlan): Promise<T11InputCache> {
  const dirs = plan.t11_dirs;
  if (!dirs || dirs.length !== 9) {
    throw new Error("Plan missing 9 t11_dirs from Python");
  }
  const fetchF32 = async (url: string): Promise<Float32Array> => {
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`Failed to fetch ${url}: ${resp.status}`);
    const ab = await resp.arrayBuffer();
    return new Float32Array(ab);
  };
  const batches: Float32Array[] = [];
  for (let i = 0; i < 9; i++) {
    batches.push(await fetchF32(`/t11_batch/${i}`));
  }
  const nz = await fetchF32("/t11_nz");
  const edges = await fetchF32("/t11_edges");
  return { dirs, batches, nz, edges };
}

async function runTest2(
  device: GPUDevice,
  prefix: string,
  shaderBody: string
): Promise<{ u0: number; umax: number; fillerFound: boolean; deviceLost: boolean; scopeErrors: string[]; shader_sha256: string }> {
  const { value, scopeErrors } = await withErrorScopes(device, "t2", async () => {
    const inU32 = new Uint32Array([0, 0xffffffff]);
    const code = prefix + shaderBody;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bIn = device.createBuffer({ size: 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    const bOut = device.createBuffer({ size: 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    device.queue.writeBuffer(bIn, 0, inU32);
    const bg1 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(1),
      entries: [
        { binding: 0, resource: { buffer: bIn } },
        { binding: 1, resource: { buffer: bOut } },
      ],
    });
    const enc = device.createCommandEncoder();
    const pass = enc.beginComputePass();
    pass.setPipeline(pipe);
    pass.setBindGroup(1, bg1);
    pass.dispatchWorkgroups(1);
    pass.end();
    device.queue.submit([enc.finish()]);
    const { data, fillerFound, deviceLost, scopeErrors: rScopeErrs } = await readBufferWithFiller(device, bOut, 2);
    const f = new Float32Array(data.buffer);
    bIn.destroy();
    bOut.destroy();
    return { u0: f[0], umax: f[1], fillerFound, deviceLost, rScopeErrs, shader_sha256: await sha256Hex(code) };
  });
  return {
    u0: value.u0,
    umax: value.umax,
    fillerFound: value.fillerFound,
    deviceLost: value.deviceLost,
    scopeErrors: [...value.rScopeErrs, ...scopeErrors],
    shader_sha256: value.shader_sha256,
  };
}

async function runTest6(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  opts: { sizeOverride?: number } = {}
): Promise<{ size: number; bad: number; fillerFound: boolean; deviceLost: boolean; scopeErrors: string[]; shader_sha256: string }> {
  const { value, scopeErrors } = await withErrorScopes(device, "t6", async () => {
    const n6 = 4_194_304;
    const j6 = 100_000;
    const rn = randomRunNumber();
    const code = prefix + shaderBody;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const bCnt = device.createBuffer({ size: n6 * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const bg0 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(0),
      entries: [{ binding: 0, resource: { buffer: bSet } }],
    });
    const bg1 = device.createBindGroup({
      layout: pipe.getBindGroupLayout(1),
      entries: [{ binding: 0, resource: { buffer: bCnt } }],
    });
    for (let pos = 0; pos < n6; pos += j6) {
      const sz = Math.min(j6, n6 - pos);
      device.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
        seed: 2000600, runNumber: rn, firstPhoton: pos, jobPhotons: sz,
        startEnergy: 511, cutoff: 10, beamSize: 10, gap: 0.1,
        face: [0, 0, 0], photons: n6, direction: [0, 0, 1],
      }));
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg0);
      pass.setBindGroup(1, bg1);
      pass.dispatchWorkgroups(Math.ceil(sz / 64));
      pass.end();
      device.queue.submit([enc.finish()]);
    }
    const r6 = await readBufferWithFiller(device, bCnt, n6);
    let bad = 0;
    for (let i = 0; i < n6; i++) if (r6.data[i] !== 1) bad++;
    bSet.destroy(); bCnt.destroy();
    return { size: opts.sizeOverride ?? n6, bad, fillerFound: r6.fillerFound, deviceLost: r6.deviceLost, rScopeErrs: r6.scopeErrors, shader_sha256: await sha256Hex(code) };
  });
  return {
    size: value.size,
    bad: value.bad,
    fillerFound: value.fillerFound,
    deviceLost: value.deviceLost,
    scopeErrors: [...value.rScopeErrs, ...scopeErrors],
    shader_sha256: value.shader_sha256,
  };
}

async function runTest7(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  seed7: number,
  beamSize = 10
): Promise<{ outside: number; chi2: number; fillerFound: boolean; deviceLost: boolean; scopeErrors: string[]; shader_sha256: string }> {
  const { value, scopeErrors } = await withErrorScopes(device, "t7", async () => {
    const n7 = 1_000_000;
    const j7 = 200_000;
    const rn = randomRunNumber();
    const code = prefix + shaderBody;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const bXY = device.createBuffer({ size: n7 * 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const bg0 = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: bSet } }] });
    const bg1 = device.createBindGroup({ layout: pipe.getBindGroupLayout(1), entries: [{ binding: 0, resource: { buffer: bXY } }] });
    for (let pos = 0; pos < n7; pos += j7) {
      const sz = Math.min(j7, n7 - pos);
      device.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
        seed: seed7, runNumber: rn, firstPhoton: pos, jobPhotons: sz,
        startEnergy: 510.99891, cutoff: 10, beamSize, gap: 0.1,
        face: [0, 0, 0], photons: n7, direction: [0, 0, 1],
      }));
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg0);
      pass.setBindGroup(1, bg1);
      pass.dispatchWorkgroups(Math.ceil(sz / 64));
      pass.end();
      device.queue.submit([enc.finish()]);
    }
    const r7 = await readBufferWithFiller(device, bXY, n7 * 2);
    const f = new Float32Array(r7.data.buffer);
    let outside = 0;
    const hist = new Uint32Array(100);
    for (let i = 0; i < n7; i++) {
      const x = f[2 * i];
      const y = f[2 * i + 1];
      if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) > 5 || Math.abs(y) > 5) {
        outside++;
      } else {
        const bx = Math.min(9, Math.max(0, Math.floor(x + 5)));
        const by = Math.min(9, Math.max(0, Math.floor(y + 5)));
        hist[by * 10 + bx]++;
      }
    }
    let chi2 = 0;
    const exp = n7 / 100;
    for (let k = 0; k < 100; k++) {
      const d = hist[k] - exp;
      chi2 += (d * d) / exp;
    }
    bSet.destroy(); bXY.destroy();
    return { outside, chi2, fillerFound: r7.fillerFound, deviceLost: r7.deviceLost, rScopeErrs: r7.scopeErrors, shader_sha256: await sha256Hex(code) };
  });
  return {
    outside: value.outside,
    chi2: value.chi2,
    fillerFound: value.fillerFound,
    deviceLost: value.deviceLost,
    scopeErrors: [...value.rScopeErrs, ...scopeErrors],
    shader_sha256: value.shader_sha256,
  };
}

async function runTest10(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  seed10: number,
  t10Edges: Record<string, number[]>
): Promise<{ energyStats: Array<{ E: number; chi2: number; maxERel: number; badOk: number }>; deviceLost: boolean; scopeErrors: string[]; shader_sha256: string }> {
  const { value, scopeErrors } = await withErrorScopes(device, "t10", async () => {
    const energies = [511, 200, 60, 20];
    const n10 = 4_000_000;
    const j10 = 200_000;
    const code = prefix + shaderBody;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const bOut = device.createBuffer({ size: n10 * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const bg0 = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: bSet } }] });
    const bg1 = device.createBindGroup({ layout: pipe.getBindGroupLayout(1), entries: [{ binding: 0, resource: { buffer: bOut } }] });
    const energyStats: Array<{ E: number; chi2: number; maxERel: number; badOk: number }> = [];
    let anyLost = false;
    for (const E of energies) {
      const edgesArr = t10Edges[String(E)];
      if (!Array.isArray(edgesArr) || edgesArr.length !== 51) {
        throw new Error(`Plan missing exact 51 t10_edges for E=${E}`);
      }
      const edges = Float64Array.from(edgesArr);
      const rn = randomRunNumber();
      for (let pos = 0; pos < n10; pos += j10) {
        const sz = Math.min(j10, n10 - pos);
        device.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
          seed: seed10, runNumber: rn, firstPhoton: pos, jobPhotons: sz,
          startEnergy: E, cutoff: 10, beamSize: 10, gap: 0.1,
          face: [0, 0, 0], photons: n10, direction: [0, 0, 1],
        }));
        const enc = device.createCommandEncoder();
        const pass = enc.beginComputePass();
        pass.setPipeline(pipe);
        pass.setBindGroup(0, bg0);
        pass.setBindGroup(1, bg1);
        pass.dispatchWorkgroups(Math.ceil(sz / 64));
        pass.end();
        device.queue.submit([enc.finish()]);
      }
      const rb = device.createBuffer({ size: n10 * 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
      const enc = device.createCommandEncoder();
      enc.copyBufferToBuffer(bOut, 0, rb, 0, n10 * 16);
      device.queue.submit([enc.finish()]);
      await rb.mapAsync(GPUMapMode.READ);
      if ((await isDeviceLost(device)) !== null) anyLost = true;
      const fv = new Float32Array(rb.getMappedRange());
      const k = E / 510.99891;
      const hist = new Uint32Array(50);
      let badOk = 0;
      let maxERel = 0;
      for (let i = 0; i < n10; i++) {
        const c = fv[i * 4 + 0];
        const en = fv[i * 4 + 1];
        const ok = fv[i * 4 + 2];
        if (ok !== 1 || !Number.isFinite(c) || !Number.isFinite(en) || c < -1 || c > 1) { badOk++; continue; }
        const eExp = E / (1 + k * (1 - c));
        if (!Number.isFinite(eExp) || eExp <= 0) { badOk++; continue; }
        const rel = Math.abs(en - eExp) / eExp;
        if (rel > maxERel) maxERel = rel;
        let lo = 0, hi = 49;
        while (lo < hi) {
          const mid = (lo + hi + 1) >> 1;
          if (c >= edges[mid]) lo = mid; else hi = mid - 1;
        }
        hist[lo]++;
      }
      rb.unmap();
      rb.destroy();
      let chi2 = 0;
      const exp = n10 / 50;
      for (let b = 0; b < 50; b++) {
        const d = hist[b] - exp;
        chi2 += (d * d) / exp;
      }
      energyStats.push({ E, chi2, maxERel, badOk });
    }
    bSet.destroy(); bOut.destroy();
    return { energyStats, deviceLost: anyLost, shader_sha256: await sha256Hex(code) };
  });
  return { ...value, scopeErrors };
}

async function runTest11a(
  device: GPUDevice,
  prefix: string,
  shaderBody: string,
  t11In: T11InputCache
): Promise<{ worstDot: number; worstComp: number; worstChi2: number; nearNzChi2: number; deviceLost: boolean; scopeErrors: string[]; shader_sha256: string }> {
  const { value, scopeErrors } = await withErrorScopes(device, "t11a", async () => {
    const code = prefix + shaderBody;
    const mod = device.createShaderModule({ code });
    const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
    let worstDot = 0;
    let worstComp = 0;
    let worstChi2 = 0;
    let nearNzChi2 = Number.NaN;
    let anyLost = false;

    const runTurnBatch = async (
      n: number,
      fillIn: (inF: Float32Array) => void,
      checkChi2: boolean,
      constD?: [number, number, number]
    ) => {
      const inF = new Float32Array(n * 8);
      fillIn(inF);
      const bIn = device.createBuffer({ size: inF.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      const bOut = device.createBuffer({ size: n * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      const rb = device.createBuffer({ size: n * 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
      device.queue.writeBuffer(bIn, 0, inF);
      const bg1 = device.createBindGroup({
        layout: pipe.getBindGroupLayout(1),
        entries: [
          { binding: 0, resource: { buffer: bIn } },
          { binding: 1, resource: { buffer: bOut } },
        ],
      });
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(1, bg1);
      pass.dispatchWorkgroups(Math.ceil(n / 64));
      pass.end();
      enc.copyBufferToBuffer(bOut, 0, rb, 0, n * 16);
      device.queue.submit([enc.finish()]);
      await rb.mapAsync(GPUMapMode.READ);
      if ((await isDeviceLost(device)) !== null) anyLost = true;
      const ov = new Float32Array(rb.getMappedRange());
      const hist = new Uint32Array(36);
      let chiN = 0;
      let t1x = 0, t1y = 0, t1z = 0, t2x = 0, t2y = 0, t2z = 0;
      if (constD) {
        const [dx, dy, dz] = constD.map(Math.fround);
        const g = dz >= 0 ? 1 : -1;
        const a = -1 / (g + dz);
        const b = dx * dy * a;
        t1x = 1 + g * dx * dx * a; t1y = g * b; t1z = -g * dx;
        t2x = b; t2y = g + dy * dy * a; t2z = -dy;
      }
      for (let i = 0; i < n; i++) {
        const dx = inF[i * 8 + 0], dy = inF[i * 8 + 1], dz = inF[i * 8 + 2];
        const c = inF[i * 8 + 3], phi = inF[i * 8 + 4];
        const gx = ov[i * 4 + 0];
        const gy = ov[i * 4 + 1], gz = ov[i * 4 + 2];
        if (!Number.isFinite(gx) || !Number.isFinite(gy) || !Number.isFinite(gz)) {
          worstDot = Infinity; worstComp = Infinity; continue;
        }
        const dotErr = Math.abs(dx * gx + dy * gy + dz * gz - c);
        if (dotErr > worstDot) worstDot = dotErr;
        const g = dz >= 0 ? 1 : -1;
        const a = -1 / (g + dz);
        const b = dx * dy * a;
        const r1x = 1 + g * dx * dx * a, r1y = g * b, r1z = -g * dx;
        const r2x = b, r2y = g + dy * dy * a, r2z = -dy;
        const rad = (1 - c) * (1 + c);
        const s = rad > 0 ? Math.sqrt(rad) : 0;
        const cp = Math.cos(phi), sp = Math.sin(phi);
        const nx = c * dx + s * (cp * r1x + sp * r2x);
        const ny = c * dy + s * (cp * r1y + sp * r2y);
        const nz = c * dz + s * (cp * r1z + sp * r2z);
        const inv = 1 / Math.sqrt(nx * nx + ny * ny + nz * nz);
        const ce = Math.max(Math.abs(gx - nx * inv), Math.abs(gy - ny * inv), Math.abs(gz - nz * inv));
        if (ce > worstComp) worstComp = ce;
        // Point 20: exclude only exact -1 and 1 where azimuth is undefined; point 41: also near -z batch with per-row basis
        if (checkChi2 && Math.abs(c) < 1) {
          const p1 = constD ? (gx * t1x + gy * t1y + gz * t1z) : (gx * r1x + gy * r1y + gz * r1z);
          const p2 = constD ? (gx * t2x + gy * t2y + gz * t2z) : (gx * r2x + gy * r2y + gz * r2z);
          const ang = Math.atan2(p2, p1);
          const bin = Math.min(35, Math.max(0, Math.floor(((ang + Math.PI) / (2 * Math.PI)) * 36)));
          hist[bin]++;
          chiN++;
        }
      }
      rb.unmap(); rb.destroy(); bIn.destroy(); bOut.destroy();
      if (checkChi2 && chiN > 0) {
        let chi2 = 0;
        const exp = chiN / 36;
        for (let b = 0; b < 36; b++) {
          const d = hist[b] - exp;
          chi2 += (d * d) / exp;
        }
        if (chi2 > worstChi2) worstChi2 = chi2;
        if (!constD) nearNzChi2 = chi2;
      }
    };

    for (let di = 0; di < 9; di++) {
      const d = t11In.dirs[di];
      const batch = t11In.batches[di];
      const n = batch.length / 2;
      const dx32 = Math.fround(d[0]), dy32 = Math.fround(d[1]), dz32 = Math.fround(d[2]);
      await runTurnBatch(n, (inF) => {
        for (let i = 0; i < n; i++) {
          inF[i * 8 + 0] = dx32;
          inF[i * 8 + 1] = dy32;
          inF[i * 8 + 2] = dz32;
          inF[i * 8 + 3] = batch[i * 2 + 0];
          inF[i * 8 + 4] = batch[i * 2 + 1];
        }
      }, true, d);
    }
    const nNz = t11In.nz.length / 5;
    await runTurnBatch(nNz, (inF) => {
      for (let i = 0; i < nNz; i++) {
        inF[i * 8 + 0] = t11In.nz[i * 5 + 0];
        inF[i * 8 + 1] = t11In.nz[i * 5 + 1];
        inF[i * 8 + 2] = t11In.nz[i * 5 + 2];
        inF[i * 8 + 3] = t11In.nz[i * 5 + 3];
        inF[i * 8 + 4] = t11In.nz[i * 5 + 4];
      }
    }, true);
    const nEdge = t11In.edges.length / 5;
    await runTurnBatch(nEdge, (inF) => {
      for (let i = 0; i < nEdge; i++) {
        inF[i * 8 + 0] = t11In.edges[i * 5 + 0];
        inF[i * 8 + 1] = t11In.edges[i * 5 + 1];
        inF[i * 8 + 2] = t11In.edges[i * 5 + 2];
        inF[i * 8 + 3] = t11In.edges[i * 5 + 3];
        inF[i * 8 + 4] = t11In.edges[i * 5 + 4];
      }
    }, false);
    return { worstDot, worstComp, worstChi2, nearNzChi2, deviceLost: anyLost, shader_sha256: await sha256Hex(code) };
  });
  return { ...value, scopeErrors };
}

async function runSmallTests(
  device: GPUDevice,
  plan: HarnessPlan,
  scopeErrorsOut: string[],
  t11Cache?: T11InputCache
): Promise<Record<string, unknown>> {
  // Section 5 (E2): const lines + functions.wgsl unchanged + small shader, nothing in between!
  const prefix = layoutConsts(plan.layout) + plan.functions_wgsl;
  const tableArr = new Float32Array(plan.table);
  const out: Record<string, unknown> = {};
  const want = (id: string) => !plan.small_only || plan.small_only.includes(id);

  // --- Test 1: Philox ---
  if (want("1")) {
    const { value, scopeErrors } = await withErrorScopes(device, "t1", async () => {
      const inputs = plan.t1_inputs ?? [];
      const n = inputs.length;
      const inU32 = new Uint32Array(n * 8);
      for (let i = 0; i < n; i++) {
        inU32[i * 8 + 0] = inputs[i].c[0] >>> 0;
        inU32[i * 8 + 1] = inputs[i].c[1] >>> 0;
        inU32[i * 8 + 2] = inputs[i].c[2] >>> 0;
        inU32[i * 8 + 3] = inputs[i].c[3] >>> 0;
        inU32[i * 8 + 4] = inputs[i].k[0] >>> 0;
        inU32[i * 8 + 5] = inputs[i].k[1] >>> 0;
      }
      const code = prefix + plan.shaders.t01_philox;
      const mod = device.createShaderModule({ code });
      const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
      const bIn = device.createBuffer({ size: inU32.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      const bOut = device.createBuffer({ size: n * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      device.queue.writeBuffer(bIn, 0, inU32);
      const bg1 = device.createBindGroup({
        layout: pipe.getBindGroupLayout(1),
        entries: [
          { binding: 0, resource: { buffer: bIn } },
          { binding: 1, resource: { buffer: bOut } },
        ],
      });
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(1, bg1);
      pass.dispatchWorkgroups(Math.ceil(n / 64));
      pass.end();
      device.queue.submit([enc.finish()]);
      const r1 = await readBufferWithFiller(device, bOut, n * 4);
      bIn.destroy();
      bOut.destroy();
      return { outputs_b64: u32ToBase64(r1.data), fillerFound: r1.fillerFound, deviceLost: r1.deviceLost, rScopeErrs: r1.scopeErrors, shader_sha256: await sha256Hex(code) };
    });
    const t1Scopes = [...value.rScopeErrs, ...scopeErrors];
    scopeErrorsOut.push(...t1Scopes);
    out.t1 = { outputs_b64: value.outputs_b64, fillerFound: value.fillerFound, deviceLost: value.deviceLost, scopeErrors: t1Scopes, shader_sha256: value.shader_sha256 };
  }

  // --- Test 2: unit() ---
  if (want("2")) {
    const r2 = await runTest2(device, prefix, plan.shaders.t02_unit);
    scopeErrorsOut.push(...r2.scopeErrors);
    out.t2 = r2;
  }

  // --- Test 4: Table & mu() ---
  if (want("4")) {
    const { value, scopeErrors } = await withErrorScopes(device, "t4", async () => {
      const energies = new Float32Array(257);
      for (let i = 0; i < 255; i++) {
        energies[i] = Math.fround(10.0 * Math.pow(51.2, (i + 0.5) / 255.0));
      }
      energies[255] = 10.0;
      energies[256] = 512.0;
      const code = prefix + plan.shaders.t04_mu;
      const mod = device.createShaderModule({ code });
      const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
      const bTab = device.createBuffer({ size: tableArr.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      const bE = device.createBuffer({ size: energies.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      const bMu = device.createBuffer({ size: 257 * 8, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      const bTabOut = device.createBuffer({ size: 512 * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      device.queue.writeBuffer(bTab, 0, tableArr);
      device.queue.writeBuffer(bE, 0, energies);
      const bg0 = device.createBindGroup({
        layout: pipe.getBindGroupLayout(0),
        entries: [{ binding: 1, resource: { buffer: bTab } }],
      });
      const bg1 = device.createBindGroup({
        layout: pipe.getBindGroupLayout(1),
        entries: [
          { binding: 0, resource: { buffer: bE } },
          { binding: 1, resource: { buffer: bMu } },
          { binding: 2, resource: { buffer: bTabOut } },
        ],
      });
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg0);
      pass.setBindGroup(1, bg1);
      pass.dispatchWorkgroups(Math.ceil(512 / 64));
      pass.end();
      device.queue.submit([enc.finish()]);
      const rMu = await readBufferWithFiller(device, bMu, 257 * 2);
      const rTab = await readBufferWithFiller(device, bTabOut, 512);
      bTab.destroy(); bE.destroy(); bMu.destroy(); bTabOut.destroy();
      return {
        table_b64: u32ToBase64(rTab.data),
        mu_b64: u32ToBase64(rMu.data),
        fillerFound: rMu.fillerFound || rTab.fillerFound,
        deviceLost: rMu.deviceLost || rTab.deviceLost,
        rScopeErrs: [...rMu.scopeErrors, ...rTab.scopeErrors],
        shader_sha256: await sha256Hex(code),
      };
    });
    const t4Scopes = [...value.rScopeErrs, ...scopeErrors];
    scopeErrorsOut.push(...t4Scopes);
    out.t4 = {
      table_b64: value.table_b64,
      mu_b64: value.mu_b64,
      fillerFound: value.fillerFound,
      deviceLost: value.deviceLost,
      scopeErrors: t4Scopes,
      shader_sha256: value.shader_sha256,
    };
  }

  // --- Test 5: add64 ---
  if (want("5")) {
    const { value, scopeErrors } = await withErrorScopes(device, "t5", async () => {
      const seed5 = plan.seed_t5 ?? 2000500;
      const code = prefix + plan.shaders.t05_add64;
      const mod = device.createShaderModule({ code });
      const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
      const bSet = device.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
      const mkResAndBg = () => {
        const bRes = device.createBuffer({ size: RESULT_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
        const bg0 = device.createBindGroup({
          layout: pipe.getBindGroupLayout(0),
          entries: [
            { binding: 0, resource: { buffer: bSet } },
            { binding: 2, resource: { buffer: bRes } },
          ],
        });
        return { bRes, bg0 };
      };
      const dispatchMode = (bg0: GPUBindGroup, runNum: number, first: number, jobPhotons: number, wgs: number) => {
        const ab = makeSettingsBuffer({
          seed: seed5, runNumber: runNum, firstPhoton: first, jobPhotons,
          startEnergy: 511, cutoff: 10, beamSize: 10, gap: 0.1,
          face: [0, 0, 0], photons: jobPhotons, direction: [0, 0, 1],
        });
        device.queue.writeBuffer(bSet, 0, ab);
        const enc = device.createCommandEncoder();
        const pass = enc.beginComputePass();
        pass.setPipeline(pipe);
        pass.setBindGroup(0, bg0);
        pass.dispatchWorkgroups(wgs);
        pass.end();
        device.queue.submit([enc.finish()]);
      };

      // Sub-test 0: pair edge cases
      const s0 = mkResAndBg();
      dispatchMode(s0.bg0, 0, 0, 1, 1);
      const rPairs = await readBufferWithFiller(device, s0.bRes, 6);
      s0.bRes.destroy();

      // Sub-test 1: 2^20 threads x 64 to counter 0
      const s1 = mkResAndBg();
      const nT5 = 1 << 20;
      const ch5 = 1 << 18;
      for (let pos = 0; pos < nT5; pos += ch5) {
        dispatchMode(s1.bg0, 1, pos, ch5, Math.ceil(ch5 / 64));
      }
      const rOne = await readBufferWithFiller(device, s1.bRes, 2);
      s1.bRes.destroy();

      // Sub-test 2: 2^20 threads x 64 to counter thread%30
      const s2 = mkResAndBg();
      for (let pos = 0; pos < nT5; pos += ch5) {
        dispatchMode(s2.bg0, 2, pos, ch5, Math.ceil(ch5 / 64));
      }
      const rMod30 = await readBufferWithFiller(device, s2.bRes, 60);
      s2.bRes.destroy();

      // Sub-test 3: 4096 jobs adding 1 each
      const s3 = mkResAndBg();
      for (let j = 0; j < 4096; j++) {
        dispatchMode(s3.bg0, 3, j, 1, 1);
      }
      const rJobs = await readBufferWithFiller(device, s3.bRes, 2);
      s3.bRes.destroy();

      const toBig = (u: Uint32Array, i: number) => (BigInt(u[2 * i + 1]) * 4294967296n + BigInt(u[2 * i])).toString();
      const mod30: string[] = [];
      for (let i = 0; i < 30; i++) mod30.push(toBig(rMod30.data, i));

      bSet.destroy();
      return {
        overflow: toBig(rPairs.data, 0),
        zero: toBig(rPairs.data, 1),
        three_x: toBig(rPairs.data, 2),
        one_counter: toBig(rOne.data, 0),
        mod30,
        jobs: toBig(rJobs.data, 0),
        fillerFound: rPairs.fillerFound || rOne.fillerFound || rMod30.fillerFound || rJobs.fillerFound,
        deviceLost: rPairs.deviceLost || rOne.deviceLost || rMod30.deviceLost || rJobs.deviceLost,
        rScopeErrs: [...rPairs.scopeErrors, ...rOne.scopeErrors, ...rMod30.scopeErrors, ...rJobs.scopeErrors],
        shader_sha256: await sha256Hex(code),
      };
    });
    const t5Scopes = [...value.rScopeErrs, ...scopeErrors];
    scopeErrorsOut.push(...t5Scopes);
    out.t5 = {
      overflow: value.overflow,
      zero: value.zero,
      three_x: value.three_x,
      one_counter: value.one_counter,
      mod30: value.mod30,
      jobs: value.jobs,
      fillerFound: value.fillerFound,
      deviceLost: value.deviceLost,
      scopeErrors: t5Scopes,
      shader_sha256: value.shader_sha256,
    };
  }

  // --- Test 6: Photon numbers ---
  if (want("6")) {
    const r6 = await runTest6(device, prefix, plan.shaders.t06_photon_number);
    scopeErrorsOut.push(...r6.scopeErrors);
    out.t6 = r6;
  }

  // --- Test 7: Start square ---
  if (want("7")) {
    const r7 = await runTest7(device, prefix, plan.shaders.t07_start_point, plan.seed_t7 ?? 2000700, 10);
    scopeErrorsOut.push(...r7.scopeErrors);
    out.t7 = r7;
  }

  // --- Test 10: Scatter angle (4 energies x 4M) ---
  if (want("10")) {
    const r10 = await runTest10(device, prefix, plan.shaders.t10_scatter, plan.seed_t10 ?? 2001000, plan.t10_edges ?? {});
    scopeErrorsOut.push(...r10.scopeErrors);
    out.t10 = r10;
  }

  // --- Test 11a: turn() (inputs from Python!) ---
  if (want("11a")) {
    const cache = t11Cache ?? await fetchT11Inputs(plan);
    const r11 = await runTest11a(device, prefix, plan.shaders.t11_turn, cache);
    scopeErrorsOut.push(...r11.scopeErrors);
    out.t11a = r11;
  }

  // --- Test 15a: Error counters ---
  if (want("15a")) {
    const { value, scopeErrors } = await withErrorScopes(device, "t15a", async () => {
      const bits = new Uint32Array(plan.t15a_bits ?? []);
      const code = prefix + plan.shaders.t15a_errors;
      const mod = device.createShaderModule({ code });
      const pipe = device.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
      const bBits = device.createBuffer({ size: bits.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      // Point 32: result has STORAGE | COPY_SRC only (new buffer is zero-initialized)
      const bRes = device.createBuffer({ size: RESULT_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      device.queue.writeBuffer(bBits, 0, bits);
      const bg0 = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 2, resource: { buffer: bRes } }] });
      const bg1 = device.createBindGroup({ layout: pipe.getBindGroupLayout(1), entries: [{ binding: 0, resource: { buffer: bBits } }] });
      const enc = device.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg0);
      pass.setBindGroup(1, bg1);
      pass.dispatchWorkgroups(Math.ceil(bits.length / 64));
      pass.end();
      device.queue.submit([enc.finish()]);
      const r15 = await readBufferWithFiller(device, bRes, RESULT_WORDS);
      const wErr = Array.from(r15.data.slice(2260, 2269));
      bBits.destroy(); bRes.destroy();
      return { errors: wErr, fillerFound: r15.fillerFound, deviceLost: r15.deviceLost, rScopeErrs: r15.scopeErrors, shader_sha256: await sha256Hex(code) };
    });
    const t15aScopes = [...value.rScopeErrs, ...scopeErrors];
    scopeErrorsOut.push(...t15aScopes);
    out.t15a = { errors: value.errors, fillerFound: value.fillerFound, deviceLost: value.deviceLost, scopeErrors: t15aScopes, shader_sha256: value.shader_sha256 };
  }

  return out;
}

async function runStubSmallMutants(
  device: GPUDevice,
  plan: HarnessPlan,
  t11Cache: T11InputCache
): Promise<Record<string, Array<Record<string, unknown>>>> {
  const mustReplace = (src: string, from: string, to: string, label: string): string => {
    if (!src.includes(from)) throw new Error(`Stub mutant anchor not found for ${label}: ${from}`);
    return src.replace(from, to);
  };
  const lc = layoutConsts(plan.layout);
  const basePrefix = lc + plan.functions_wgsl;

  // Test 2 non-finite mutant (§9.1)
  const fnUnitNan = mustReplace(
    plan.functions_wgsl,
    "return (f32(x >> 9u) + 0.5) * 0x1p-23f;",
    "return bitcast<f32>((x & 0u) | 0x7fc00000u);",
    "t2_unit_nan"
  );
  const t2: Array<Record<string, unknown>> = [
    {
      name: "unit returns non-finite (NaN)",
      added: true,
      result: await runTest2(device, lc + fnUnitNan, plan.shaders.t02_unit),
    },
  ];

  // Test 6 mutants (§9.4 row 6 + each single limit)
  const t6: Array<Record<string, unknown>> = [
    {
      name: "end of job not checked",
      added: false,
      result: await runTest6(device, basePrefix, mustReplace(plan.shaders.t06_photon_number, "if (!in_job(id)) { return; }", "", "t6_no_end")),
    },
    {
      name: "photon number off by 1",
      added: true,
      result: await runTest6(device, basePrefix, mustReplace(plan.shaders.t06_photon_number, "let p = photon_number(id);", "let p = photon_number(id) + 1u;", "t6_off1")),
    },
    {
      name: "size mismatch (4194303)",
      added: true,
      result: await runTest6(device, basePrefix, plan.shaders.t06_photon_number, { sizeOverride: 4_194_303 }),
    },
  ];

  // Test 7 mutants (§9.4 row 7 + each single limit)
  const s7 = plan.seed_t7 ?? 2000700;
  const fnSameXY = mustReplace(plan.functions_wgsl, "settings.beam_size * (unit(w.y) - 0.5)", "settings.beam_size * (unit(w.x) - 0.5)", "t7_same_xy");
  const t7: Array<Record<string, unknown>> = [
    { name: "beam 10.2 cm wide", added: false, result: await runTest7(device, basePrefix, plan.shaders.t07_start_point, s7, 10.2) },
    { name: "x and y from same word", added: false, result: await runTest7(device, lc + fnSameXY, plan.shaders.t07_start_point, s7, 10) },
    { name: "beam 10.01 cm wide (bounds only)", added: true, result: await runTest7(device, basePrefix, plan.shaders.t07_start_point, s7, 10.01) },
  ];

  // Test 10 mutants (§9.4 row 10 + each single limit)
  const s10 = plan.seed_t10 ?? 2001000;
  const t10Edges = plan.t10_edges ?? {};
  const fnSameU = mustReplace(plan.functions_wgsl, "let u2 = unit(w.y);", "let u2 = u1;", "t10_same_u");
  const fn8Tries = mustReplace(plan.functions_wgsl, "block <= 128u", "block <= 8u", "t10_8_tries");
  const fnEOff = mustReplace(plan.functions_wgsl, "return Scatter(c, energy * q, true);", "return Scatter(c, energy * q * 1.00001, true);", "t10_e_off");
  const fnOkFalse = mustReplace(plan.functions_wgsl, "for (var block: u32 = 1u;", "if (photon == 100u && energy == 511.0) { return Scatter(1.0, energy, false); }\n  for (var block: u32 = 1u;", "t10_ok_false");
  const fnCos3 = mustReplace(plan.functions_wgsl, "for (var block: u32 = 1u;", "if (photon == 100u && energy == 511.0) { return Scatter(3.0, 511.0, true); }\n  for (var block: u32 = 1u;", "t10_cos3");
  const t10: Array<Record<string, unknown>> = [
    { name: "u1 and u2 from same word", added: false, result: await runTest10(device, lc + fnSameU, plan.shaders.t10_scatter, s10, t10Edges) },
    { name: "gives up after 8 tries", added: false, result: await runTest10(device, lc + fn8Tries, plan.shaders.t10_scatter, s10, t10Edges) },
    { name: "new energy off 0.001%", added: true, result: await runTest10(device, lc + fnEOff, plan.shaders.t10_scatter, s10, t10Edges) },
    { name: "1 of 16M returns ok=false", added: true, result: await runTest10(device, lc + fnOkFalse, plan.shaders.t10_scatter, s10, t10Edges) },
    { name: "1 of 16M returns cos=3, E=511, ok=true", added: true, result: await runTest10(device, lc + fnCos3, plan.shaders.t10_scatter, s10, t10Edges) },
  ];

  // Test 11a mutants (§9.4 row 11 + each single isolated limit)
  const fnAlwaysZ = mustReplace(
    mustReplace(plan.functions_wgsl, "let x = d.x;\n  let y = d.y;\n  let z = d.z;", "let x = 0.0;\n  let y = 0.0;\n  let z = 1.0;", "t11_always_z_xyz"),
    "let n = cosine * d +", "let n = cosine * vec3<f32>(0.0, 0.0, 1.0) +", "t11_always_z_n"
  );
  const fnGOne = mustReplace(plan.functions_wgsl, "let g = select(-1.0, 1.0, z >= 0.0);", "let g = 1.0;", "t11_g_one");
  const fnDotOnly = mustReplace(
    plan.functions_wgsl,
    "let xyz = select(vec3<f32>(0.0), n * inverseSqrt(w), w >= 0.99 && w <= 1.01);",
    "let xyz = select(vec3<f32>(0.0), n * inverseSqrt(w) + 0.0008 * d, w >= 0.99 && w <= 1.01);",
    "t11_dot_only"
  );
  const t11CompOnly = mustReplace(plan.shaders.t11_turn, "t11_out[i] = turn(item.d, item.cosine, item.phi);", "t11_out[i] = turn(item.d, item.cosine, item.phi + 0.01);", "t11_comp_only");
  const t11Chi2Only = mustReplace(
    plan.shaders.t11_turn,
    "t11_out[i] = turn(item.d, item.cosine, item.phi);",
    "let rad_m = (1.0 - item.cosine) * (1.0 + item.cosine); let s_m = max(sqrt(max(rad_m, 0.0)), 0.001); t11_out[i] = turn(item.d, item.cosine, item.phi + 0.0009 * cos(18.0 * item.phi) / s_m);",
    "t11_chi2_only"
  );
  const fnTurnNan = mustReplace(
    plan.functions_wgsl,
    "return vec4<f32>(xyz, w);",
    "var nan_bits: u32 = 0x7fc00000u;\n  return vec4<f32>(bitcast<f32>(nan_bits), xyz.y, xyz.z, w);",
    "t11_turn_nan"
  );
  const t11a: Array<Record<string, unknown>> = [
    { name: "turns as if always along z", added: false, result: await runTest11a(device, lc + fnAlwaysZ, plan.shaders.t11_turn, t11Cache) },
    { name: "g is always 1", added: false, result: await runTest11a(device, lc + fnGOne, plan.shaders.t11_turn, t11Cache) },
    { name: "old dot new off 0.0008 (dot only)", added: true, result: await runTest11a(device, lc + fnDotOnly, plan.shaders.t11_turn, t11Cache) },
    { name: "phi shifted 0.01 rad (comp only)", added: true, result: await runTest11a(device, basePrefix, t11CompOnly, t11Cache) },
    { name: "phi + 0.0009*cos(18*phi)/s (chi2 only)", added: true, result: await runTest11a(device, basePrefix, t11Chi2Only, t11Cache) },
    { name: "turn returns non-finite (NaN)", added: true, result: await runTest11a(device, lc + fnTurnNan, plan.shaders.t11_turn, t11Cache) },
  ];

  return { t2, t6, t7, t10, t11a };
}

async function runStubTest3Mutants(device: GPUDevice): Promise<Array<Record<string, unknown>>> {
  const muts: Array<{ name: string; added: boolean; mutate: (code: string) => string }> = [
    { name: "log relative error 0.00001", added: false, mutate: (c) => c.replace("log(inp[i])", "log(inp[i]) * 1.00001") },
    { name: "sine wrong by 0.001", added: false, mutate: (c) => c.replace("sin(x)", "sin(x) + 0.001") },
    { name: "log [0.5,2] abs error 0.00001", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), log(inp[i]) + 0.00001, inp[i] >= 0.5 && inp[i] <= 2.0)") },
    { name: "log unit outside [0.5,2] error", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), log(inp[i]) * 1.00001, inp[i] < 0.5)") },
    { name: "log energies [10,512] error", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), log(inp[i]) * 1.00001, inp[i] >= 10.0)") },
    { name: "exp error", added: true, mutate: (c) => c.replace("exp(inp[i])", "exp(inp[i]) * 1.001") },
    { name: "cosine wrong by 0.001", added: true, mutate: (c) => c.replace("cos(x)", "cos(x) + 0.001") },
    { name: "division error", added: true, mutate: (c) => c.replace("num[i] / den[i]", "(num[i] / den[i]) * 1.0001") },
    { name: "inverseSqrt error", added: true, mutate: (c) => c.replace("inverseSqrt(inp[i])", "inverseSqrt(inp[i]) * 1.0001") },
    { name: "log returns non-finite (NaN)", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), bitcast<f32>((i & 0u) | 0x7fc00000u), i == 0u)") },
    // Point 33: unit index 3,085,996 = 0.36787945f (0x3ebc5ab2), exact log = -0.999999975, 1 ULP = 2^-24 -> -(1 + 2^-22) is 4.417 ULP > 4
    { name: "log at unit 3085996 gives -(1 + 2^-22)", added: true, mutate: (c) => c.replace("log(inp[i])", "select(log(inp[i]), -(1.0 + 0x1p-22f), bitcast<u32>(inp[i]) == 0x3ebc5ab2u)") },
  ];
  const results: Array<Record<string, unknown>> = [];
  for (const m of muts) {
    const w = wrapDevice(device, { shaderMutator: m.mutate });
    const r = await runDeviceTest(w.wrapped);
    await w.flushShaders();
    const uniq: Array<{ sha256: string; code: string }> = [];
    const seen = new Set<string>();
    for (const s of w.shaders) {
      if (!seen.has(s.sha256)) {
        seen.add(s.sha256);
        uniq.push(s);
      }
    }
    const mSha = await sha256Hex(uniq.map((s) => s.code).join("\n"));
    const lost = (await isDeviceLost(device)) !== null;
    results.push({
      name: m.name,
      added: m.added,
      pass: r.pass,
      worst: r.worst,
      deviceLost: lost,
      scopeErrors: w.observedScopeErrors.slice(),
      shader_sha256: mSha,
      shader_hashes: uniq.map((s) => s.sha256),
    });
  }
  return results;
}

async function runStubHarnessScopeMutant(device: GPUDevice): Promise<Array<Record<string, unknown>>> {
  const out: Array<Record<string, unknown>> = [];

  // 1) Point 8: a harness submit with a real WebGPU validation mistake must be caught by withErrorScopes
  const { scopeErrors } = await withErrorScopes(device, "stub_bad_submit", async () => {
    const src = device.createBuffer({ size: 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const dst = device.createBuffer({ size: 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
    const enc = device.createCommandEncoder();
    enc.copyBufferToBuffer(src, 0, dst, 0, 32);
    device.queue.submit([enc.finish()]);
    src.destroy();
    dst.destroy();
  });
  const lost1 = (await isDeviceLost(device)) !== null;
  out.push({
    name: "harness submit with out-of-bounds copy caught by error scopes",
    added: true,
    pass: scopeErrors.length === 0,
    deviceLost: lost1,
    scopeErrors,
    shader_hashes: [],
  });

  // 2) Point 8: a submit inside device_test.ts with a validation mistake -> device_test.ts scopes catch it and return pass: false
  {
    const w = wrapDevice(device);
    let injected = false;
    const origSubmit = w.wrapped.queue.submit.bind(w.wrapped.queue);
    const badSubmitQueue = new Proxy(w.wrapped.queue, {
      get(target, prop) {
        if (prop === "submit") {
          return (cmds: Iterable<GPUCommandBuffer>) => {
            const res = origSubmit(cmds);
            if (!injected) {
              injected = true;
              // Submit an extra invalid command buffer inside device_test.ts's submit error scope
              const b1 = device.createBuffer({ size: 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
              const b2 = device.createBuffer({ size: 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
              const e = device.createCommandEncoder();
              e.copyBufferToBuffer(b1, 0, b2, 0, 32);
              device.queue.submit([e.finish()]);
              b1.destroy();
              b2.destroy();
            }
            return res;
          };
        }
        const val = Reflect.get(target, prop, target);
        return typeof val === "function" ? val.bind(target) : val;
      },
    });
    const devBadSubmit = new Proxy(w.wrapped, {
      get(target, prop) {
        if (prop === "queue") return badSubmitQueue;
        const val = Reflect.get(target, prop, target);
        return typeof val === "function" ? val.bind(target) : val;
      },
    });
    const r = await runDeviceTest(devBadSubmit);
    await w.flushShaders();
    const uniqHashes = Array.from(new Set(w.shaders.map((s) => s.sha256)));
    const lost2 = (await isDeviceLost(device)) !== null;
    out.push({
      name: "device_test submit with validation error caught by scopes",
      added: true,
      pass: r.pass,
      worst: r.worst,
      deviceLost: lost2,
      scopeErrors: w.observedScopeErrors.slice(),
      shader_hashes: uniqHashes,
    });
  }

  // 3) Point 8: a fresh device that becomes lost during device_test.ts mapAsync -> device_test.ts catches it and returns pass: false
  {
    const freshAdapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
    if (!freshAdapter) throw new Error("Failed to obtain fresh adapter for device_test device-lost check");
    const freshDev = await freshAdapter.requestDevice();
    const w = wrapDevice(freshDev);
    let lostInjected = false;
    const origCreateBuf = w.wrapped.createBuffer.bind(w.wrapped);
    const devLoseOnMap = new Proxy(w.wrapped, {
      get(target, prop) {
        if (prop === "createBuffer") {
          return (desc: GPUBufferDescriptor) => {
            const buf = origCreateBuf(desc);
            if ((desc.usage & GPUBufferUsage.MAP_READ) !== 0 && !lostInjected) {
              const origMap = buf.mapAsync.bind(buf);
              buf.mapAsync = async (mode: GPUMapModeFlags, offset?: number, size?: number) => {
                await origMap(mode, offset, size);
                if (!lostInjected) {
                  lostInjected = true;
                  freshDev.destroy();
                  await freshDev.lost;
                }
              };
            }
            return buf;
          };
        }
        const val = Reflect.get(target, prop, target);
        return typeof val === "function" ? val.bind(target) : val;
      },
    });
    const r = await runDeviceTest(devLoseOnMap);
    await w.flushShaders();
    const uniqHashes = Array.from(new Set(w.shaders.map((s) => s.sha256)));
    const lost3 = (await isDeviceLost(freshDev)) !== null;
    out.push({
      name: "device_test device lost during mapAsync caught",
      added: true,
      pass: r.pass,
      worst: r.worst,
      deviceLost: lost3,
      scopeErrors: w.observedScopeErrors.slice(),
      shader_hashes: uniqHashes,
    });
  }

  // 4) Point 8 (extra attack vector): buffer creation error inside device_test.ts caught by setup error scopes
  {
    const w = wrapDevice(device);
    let injected = false;
    const origCreateBuf = w.wrapped.createBuffer.bind(w.wrapped);
    const devBadBuf = new Proxy(w.wrapped, {
      get(target, prop) {
        if (prop === "createBuffer") {
          return (desc: GPUBufferDescriptor) => {
            if (!injected) {
              injected = true;
              // Invalid WebGPU usage combination (MAP_READ | STORAGE) triggers validation error in device_test.ts setup scope
              try {
                const bad = device.createBuffer({ size: 16, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.STORAGE });
                bad.destroy();
              } catch {
                // ignore synchronous throw if any
              }
            }
            return origCreateBuf(desc);
          };
        }
        const val = Reflect.get(target, prop, target);
        return typeof val === "function" ? val.bind(target) : val;
      },
    });
    const r = await runDeviceTest(devBadBuf);
    await w.flushShaders();
    const uniqHashes = Array.from(new Set(w.shaders.map((s) => s.sha256)));
    const lost4 = (await isDeviceLost(device)) !== null;
    out.push({
      name: "device_test buffer creation error caught by scopes",
      added: true,
      pass: r.pass,
      worst: r.worst,
      deviceLost: lost4,
      scopeErrors: w.observedScopeErrors.slice(),
      shader_hashes: uniqHashes,
    });
  }

  return out;
}

async function verifyShaderText(
  shaderTextFn: () => Promise<string>,
  expectedShader: string
): Promise<{ ok: boolean; error: string | null; sha256: string }> {
  try {
    const got = await shaderTextFn();
    if (typeof got !== "string") {
      return { ok: false, error: "shaderText() did not return a string", sha256: "" };
    }
    const sha = await sha256Hex(got);
    if (got !== expectedShader) {
      return { ok: false, error: "shaderText() does not match expected final shader", sha256: sha };
    }
    return { ok: true, error: null, sha256: sha };
  } catch (err) {
    return { ok: false, error: `shaderText() threw: ${err instanceof Error ? err.message : String(err)}`, sha256: "" };
  }
}

async function assertFinalShaderText(
  plan: HarnessPlan,
  shaderTextFn: () => Promise<string> = RealEngine.shaderText,
  expectedShaderOverride?: string
): Promise<void> {
  const expFinalShader = expectedShaderOverride ?? (layoutConsts(plan.layout) + plan.functions_wgsl + (plan.engine_wgsl ?? ""));
  const stChk = await verifyShaderText(shaderTextFn, expFinalShader);
  if (!stChk.ok) {
    throw new Error(stChk.error ?? "shaderText() verification failed");
  }
}

async function runTest22Suite(
  device: GPUDevice,
  table: Float32Array,
  runFn: (d: GPUDevice, t: Float32Array, s: Settings) => Promise<{ result: GPUBuffer; record: GPUBuffer }>,
  variantName: string,
  opts: { skipFillerCase?: boolean } = {}
): Promise<{ pass: boolean; failures: string[]; cases: Array<{ name: string; refused: boolean }> }> {
  const base: Settings = {
    seed: 2002200,
    runNumber: 0,
    photons: 5_000_000,
    photonsPerJob: 200_000,
    startEnergy: 510.99891,
    cutoff: 10,
    beamSize: 10,
    face: [0, 0, 0],
    direction: [0, 0, 1],
  };
  const badTable = new Float32Array(table);
  const tbBytes = new Uint8Array(badTable.buffer);
  tbBytes[0] ^= 0xff;

  const cases: Array<{
    name: string;
    s: Settings;
    t?: Float32Array;
    destroy?: boolean;
    scope?: { kind: GPUErrorFilter; phase: "setup" | "after_submit" };
  }> = [
    { name: "energy_9", s: { ...base, startEnergy: 9 } },
    { name: "energy_513", s: { ...base, startEnergy: 513 } },
    { name: "cutoff_9", s: { ...base, cutoff: 9 } },
    { name: "photons_999", s: { ...base, photons: 999 } },
    { name: "photons_400000001", s: { ...base, photons: 400_000_001 } },
    { name: "photonsPerJob_0", s: { ...base, photonsPerJob: 0 } },
    { name: "bad_table_byte", s: { ...base }, t: badTable },
    { name: "face_inside_box", s: { ...base, face: [0, 0, 1] } },
    { name: "dir_out_of_box", s: { ...base, direction: [0, 0, -1] } },
    { name: "beam1_on_side_face", s: { ...base, face: [15, 0, 15], direction: [-1, 0, 0], beamSize: 1 } },
    { name: "beam_neg1", s: { ...base, beamSize: -1 } },
    { name: "beam10_face_14_0_0", s: { ...base, beamSize: 10, face: [14, 0, 0] } },
    { name: "beam10_face_n14_0_0", s: { ...base, beamSize: 10, face: [-14, 0, 0] } },
    { name: "beam10_face_0_14_0", s: { ...base, beamSize: 10, face: [0, 14, 0] } },
    { name: "beam10_face_0_n14_0", s: { ...base, beamSize: 10, face: [0, -14, 0] } },
    { name: "grazing_dir", s: { ...base, beamSize: 0, direction: [0.99996, 0, 0.009] } },
    { name: "dir_len_1001", s: { ...base, direction: [0, 0, 1.001] } },
    { name: "dir_len_100005", s: { ...base, direction: [0, 0, 1.00005] } },
    { name: "workgroups_65536", s: { ...base, photons: 5_000_000, photonsPerJob: 4_194_241 } },
    // Point 22: exact face (15, 0, 0) with direction (0, 0, 1) from section 9.3
    { name: "face_15_dir_001", s: { ...base, beamSize: 0, face: [15, 0, 0], direction: [0, 0, 1] } },
    { name: "start_energy_nan", s: { ...base, startEnergy: Number.NaN } },
    { name: "photons_1000_5", s: { ...base, photons: 1000.5 } },
    // Gap 15: seven additional refusals from section 7.5 / 9.3
    { name: "cutoff_nan", s: { ...base, cutoff: Number.NaN } },
    { name: "cutoff_inf", s: { ...base, cutoff: Number.POSITIVE_INFINITY } },
    { name: "beam_size_nan", s: { ...base, beamSize: Number.NaN } },
    { name: "dir_nan", s: { ...base, direction: [Number.NaN, 0, 1] } },
    { name: "seed_1_5", s: { ...base, seed: 1.5 } },
    { name: "photons_per_job_1000_5", s: { ...base, photonsPerJob: 1000.5 } },
    { name: "face_15_0_40", s: { ...base, beamSize: 0, face: [15, 0, 40], direction: [-1, 0, 0] } },
    { name: "device_destroyed", s: { ...base, photons: 1000 }, destroy: true },
    // Gap 10: each error scope kind injected once during setup and once at first popErrorScope called after a submit
    { name: "scope_validation_setup", s: { ...base, photons: 1000 }, scope: { kind: "validation", phase: "setup" } },
    { name: "scope_oom_setup", s: { ...base, photons: 1000 }, scope: { kind: "out-of-memory", phase: "setup" } },
    { name: "scope_internal_setup", s: { ...base, photons: 1000 }, scope: { kind: "internal", phase: "setup" } },
    { name: "scope_validation_after_submit", s: { ...base, photons: 1000 }, scope: { kind: "validation", phase: "after_submit" } },
    { name: "scope_oom_after_submit", s: { ...base, photons: 1000 }, scope: { kind: "out-of-memory", phase: "after_submit" } },
    { name: "scope_internal_after_submit", s: { ...base, photons: 1000 }, scope: { kind: "internal", phase: "after_submit" } },
  ];

  const list = cases;

  const failures: string[] = [];
  const results: Array<{ name: string; refused: boolean }> = [];
  for (const c of list) {
    let dev = device;
    let scopeWrap: ReturnType<typeof wrapDevice> | null = null;
    if (c.destroy) {
      const freshAdapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
      if (!freshAdapter) throw new Error("Failed to obtain fresh adapter for device_destroyed check");
      dev = await freshAdapter.requestDevice();
      dev.destroy();
      await dev.lost;
    } else if (c.scope) {
      scopeWrap = wrapDevice(device, { forceErrorScope: c.scope });
      dev = scopeWrap.wrapped;
    }
    // Point 7: fresh runNumber from crypto.getRandomValues for EVERY case
    const sWithRun: Settings = { ...c.s, runNumber: randomRunNumber() };
    // Point 23: only an error thrown by run() itself counts as refused
    let refused = false;
    let res: { result?: GPUBuffer; record?: GPUBuffer } | null = null;
    try {
      res = await runFn(dev, c.t ?? table, sWithRun);
    } catch {
      refused = true;
    }
    if (!refused) {
      try { res?.result?.destroy?.(); } catch { /* ignore cleanup error */ }
      try { res?.record?.destroy?.(); } catch { /* ignore cleanup error */ }
    }
    // Gap 10: if the injected scope error was never consumed, this case was NOT refused -> FAIL
    if (scopeWrap && !scopeWrap.injectedScopeError()) {
      refused = false;
    }
    results.push({ name: c.name, refused });
    if (!refused) failures.push(`${variantName}:${c.name}`);
  }
  // Check 0xDEADBEEF filler detection directly inside readBufferWithFiller()
  if (!opts.skipFillerCase) {
    const { value: fillerOk, scopeErrors: fScopeErrs } = await withErrorScopes(device, "t22_filler", async () => {
      const tmpBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      const fullCopy = await readBufferWithFiller(device, tmpBuf, 4);
      const partialCopy = await readBufferWithFiller(device, tmpBuf, 4, { copyBytes: 12 });
      const partialWordLeft = partialCopy.data[3] === FILLER;
      const fillerDetected = partialWordLeft && partialCopy.fillerFound;
      tmpBuf.destroy();
      return fillerDetected && !fullCopy.fillerFound && !fullCopy.deviceLost && !partialCopy.deviceLost
        && fullCopy.scopeErrors.length === 0 && partialCopy.scopeErrors.length === 0;
    });
    const ok = fillerOk && fScopeErrs.length === 0;
    if (!ok) failures.push(`${variantName}:filler_check`);
    results.push({ name: "filler_deadbeef_detected", refused: ok });
  }
  return { pass: failures.length === 0, failures, cases: results };
}

async function runStubFillerMutant(
  device: GPUDevice,
  table: Float32Array,
  stubShaderSha: string
): Promise<Record<string, unknown>> {
  const base26 = await runTest22Suite(device, table, StubEngine.run, "ignore_filler", { skipFillerCase: true });
  const { value } = await withErrorScopes(device, "t22_filler_mutant", async () => {
    const tmpBuf = device.createBuffer({ size: 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
    const blind = await readBufferWithFiller(device, tmpBuf, 4, { copyBytes: 12, ignoreFiller: true });
    tmpBuf.destroy();
    const hasWord = blind.data[3] === FILLER;
    const refused = blind.fillerFound;
    return { hasWord, refused };
  });
  const allCases = [...base26.cases, { name: "filler_deadbeef_detected", refused: value.refused }];
  return {
    name: "readBufferWithFiller ignores 0xDEADBEEF",
    variant: "ignore_filler",
    shader_sha256: stubShaderSha,
    pass: base26.pass && value.hasWord && value.refused,
    cases: allCases,
  };
}

async function runStubTest17Checks(
  device: GPUDevice,
  table: Float32Array,
  uncapturedErrors: string[]
): Promise<Array<Record<string, unknown>>> {
  const base: Settings = {
    seed: 2001700,
    runNumber: 0,
    photons: 1_000_000,
    photonsPerJob: 200_000,
    startEnergy: 510.99891,
    cutoff: 10,
    beamSize: 10,
    face: [0, 0, 0],
    direction: [0, 0, 1],
  };
  const results: Array<Record<string, unknown>> = [];
  const w = wrapDevice(device);

  const runCase = async (name: string, variant: StubEngine.StubVariant, rev: boolean) => {
    w.clearLog();
    const rn = randomRunNumber();
    const r = await StubEngine.runWithVariant(w.wrapped, table, { ...base, runNumber: rn, reverseJobs: rev }, variant);
    await w.flushShaders();
    const rRes = await readBufferWithFiller(device, r.result, RESULT_WORDS);
    const rRec = await readBufferWithFiller(device, r.record, RECORD_WORDS);
    r.result.destroy(); r.record.destroy();
    const lost = (await isDeviceLost(device)) !== null || rRes.deviceLost || rRec.deviceLost;
    const allScopeErrs = [...w.observedScopeErrors, ...rRes.scopeErrors, ...rRec.scopeErrors];
    const shList = w.shaders.map((s) => s.sha256);
    results.push({
      name,
      shader_sha256: shList[0] ?? "",
      jobs: w.jobs.length,
      run: {
        requested_run_number: rn,
        deviceLost: lost,
        fillerFound: rRes.fillerFound || rRec.fillerFound,
        scopeError: allScopeErrs.length > 0 ? allScopeErrs.join("; ") : null,
        uncapturedError: uncapturedErrors.length > 0 ? uncapturedErrors.join("; ") : null,
        recorderError: w.recorderError(),
        shaders: shList,
        actual_settings: w.actualSettings(),
        jobs: w.jobs.map((j) => ({ ...j })),
      },
    });
  };

  await runCase("RIGHT stub forward", "right", false);
  await runCase("RIGHT stub reverse", "right", true);
  await runCase("ignore photonsPerJob", "ignore_photons_per_job", false);
  await runCase("ignore reverseJobs", "ignore_reverse_jobs", true);
  await runCase("wrong workgroups count", "wrong_workgroups", false);
  await runCase("wrong workgroups y dimension", "wrong_workgroups_y", false);
  await runCase("wrong photons per job count", "wrong_job_photons", false);
  await runCase("wrong settings in later job", "wrong_later_job_settings", false);
  // Point 10: every forbidden way to mutate uniform settings or dispatch indirectly
  await runCase("partial 4-byte uniform write changes beam width", "partial_uniform_write", false);
  await runCase("non-zero offset uniform write", "offset_uniform_write", false);
  await runCase("copyBufferToBuffer into uniform buffer", "copy_into_uniform", false);
  await runCase("copyTextureToBuffer into uniform buffer", "copy_texture_into_uniform", false);
  await runCase("clearBuffer on uniform buffer", "clear_uniform", false);
  await runCase("second uniform buffer created", "second_uniform_buffer", false);
  await runCase("mappedAtCreation uniform buffer", "mapped_uniform_buffer", false);
  await runCase("dispatchWorkgroupsIndirect used", "indirect_dispatch", false);
  await runCase("dispatches encoded but submit([]) called", "submit_empty", false);

  return results;
}

async function runEngineJob(
  device: GPUDevice,
  plan: HarnessPlan,
  spec: NonNullable<HarnessPlan["engine_runs"]>[number],
  uncapturedErrors: string[],
  engineRunFn: (d: GPUDevice, t: Float32Array, s: Settings) => Promise<{ result: GPUBuffer; record: GPUBuffer }> = RealEngine.run
): Promise<Record<string, unknown>> {
  const tableArr = new Float32Array(spec.custom_table ?? plan.table);
  // Point 7: fresh browser-drawn runNumber for EVERY call of run() and every direct start
  const reqRunNumber = randomRunNumber();

  if (spec.skip_run_wrapper) {
    // Direct shader launch for Test 15 b) and 15 c) through wrapDevice + error scopes (points 8, 29, 32)
    const w = wrapDevice(device);
    const { value, scopeErrors } = await withErrorScopes(w.wrapped, `direct_${spec.id}`, async () => {
      const code = layoutConsts(plan.layout) + plan.functions_wgsl + (plan.engine_wgsl ?? "");
      const mod = w.wrapped.createShaderModule({ code });
      const pipe = w.wrapped.createComputePipeline({ layout: "auto", compute: { module: mod, entryPoint: "main" } });
      const bSet = w.wrapped.createBuffer({ size: 64, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
      const bTab = w.wrapped.createBuffer({ size: tableArr.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      // Point 32: STORAGE | COPY_SRC only (new WebGPU buffers start at 0)
      const bRes = w.wrapped.createBuffer({ size: RESULT_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      const bRec = w.wrapped.createBuffer({ size: RECORD_WORDS * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
      w.wrapped.queue.writeBuffer(bTab, 0, tableArr);
      w.wrapped.queue.writeBuffer(bSet, 0, makeSettingsBuffer({
        seed: spec.settings.seed,
        runNumber: reqRunNumber,
        firstPhoton: spec.settings.firstPhoton ?? 0,
        jobPhotons: spec.settings.photons,
        startEnergy: spec.settings.startEnergy,
        cutoff: spec.settings.cutoff,
        beamSize: spec.settings.beamSize,
        gap: computeGap(spec.settings.face, spec.settings.direction),
        face: spec.settings.face,
        photons: spec.settings.photons,
        direction: spec.settings.direction,
      }));
      const bg0 = w.wrapped.createBindGroup({
        layout: pipe.getBindGroupLayout(0),
        entries: [
          { binding: 0, resource: { buffer: bSet } },
          { binding: 1, resource: { buffer: bTab } },
          { binding: 2, resource: { buffer: bRes } },
          { binding: 3, resource: { buffer: bRec } },
        ],
      });
      const enc = w.wrapped.createCommandEncoder();
      const pass = enc.beginComputePass();
      pass.setPipeline(pipe);
      pass.setBindGroup(0, bg0);
      pass.dispatchWorkgroups(Math.ceil(spec.settings.photons / 64), 1, 1);
      pass.end();
      w.wrapped.queue.submit([enc.finish()]);
      await w.flushShaders();
      const rRes = await readBufferWithFiller(device, bRes, RESULT_WORDS);
      const rRec = await readBufferWithFiller(device, bRec, RECORD_WORDS);
      bSet.destroy(); bTab.destroy(); bRes.destroy(); bRec.destroy();
      return { rRes, rRec };
    });
    const allScopeErrs = [...scopeErrors, ...value.rRes.scopeErrors, ...value.rRec.scopeErrors];
    const lost = await isDeviceLost(device);
    return {
      id: spec.id,
      requested_run_number: reqRunNumber,
      result_b64: u32ToBase64(value.rRes.data),
      record_b64: u32ToBase64(value.rRec.data),
      counters_text: decodeCountersBigInt(value.rRes.data),
      fillerFound: value.rRes.fillerFound || value.rRec.fillerFound,
      deviceLost: lost !== null || value.rRes.deviceLost || value.rRec.deviceLost,
      scopeError: allScopeErrs.length > 0 ? allScopeErrs.join("\n---\n") : null,
      uncapturedError: uncapturedErrors.length > 0 ? uncapturedErrors.join("\n---\n") : null,
      recorderError: w.recorderError(),
      shaders: w.shaders.map((s) => s.sha256),
      actual_settings: w.actualSettings(),
      jobs: w.jobs,
    };
  }
  const w = wrapDevice(device);
  const runSettings: Settings = { ...spec.settings, runNumber: reqRunNumber };
  const { result, record } = await engineRunFn(w.wrapped, tableArr, runSettings);
  await w.flushShaders();
  let rRes: { data: Uint32Array; fillerFound: boolean; deviceLost: boolean; scopeErrors: string[] };
  let rRec: { data: Uint32Array; fillerFound: boolean; deviceLost: boolean; scopeErrors: string[] } | null = null;
  let recReadErr: unknown = null;
  let recScopeErrors: string[] = [];
  try {
    rRes = await readBufferWithFiller(device, result, RESULT_WORDS);
  } catch (e) {
    result.destroy();
    record.destroy();
    throw e;
  }
  try {
    rRec = await readBufferWithFiller(device, record, RECORD_WORDS);
  } catch (e) {
    recReadErr = e;
    if (e instanceof ScopedError) {
      recScopeErrors = e.scopeErrors;
    }
  } finally {
    result.destroy();
    record.destroy();
  }
  const lost = await isDeviceLost(device);
  const allScopeErrs = [...w.observedScopeErrors, ...rRes.scopeErrors, ...(rRec ? rRec.scopeErrors : recScopeErrors)];
  if (recReadErr !== null) {
    return {
      id: spec.id,
      requested_run_number: reqRunNumber,
      result_b64: u32ToBase64(rRes.data),
      counters_text: decodeCountersBigInt(rRes.data),
      fillerFound: rRes.fillerFound ? true : null,
      deviceLost: lost !== null || rRes.deviceLost,
      scopeError: allScopeErrs.length > 0 ? allScopeErrs.join("\n---\n") : null,
      uncapturedError: uncapturedErrors.length > 0 ? uncapturedErrors.join("\n---\n") : null,
      recorderError: w.recorderError(),
      shaders: w.shaders.map((s) => s.sha256),
      actual_settings: w.actualSettings(),
      jobs: w.jobs,
    };
  }
  return {
    id: spec.id,
    requested_run_number: reqRunNumber,
    result_b64: u32ToBase64(rRes.data),
    record_b64: u32ToBase64(rRec!.data),
    counters_text: decodeCountersBigInt(rRes.data),
    fillerFound: rRes.fillerFound || rRec!.fillerFound,
    deviceLost: lost !== null || rRes.deviceLost || rRec!.deviceLost,
    scopeError: allScopeErrs.length > 0 ? allScopeErrs.join("\n---\n") : null,
    uncapturedError: uncapturedErrors.length > 0 ? uncapturedErrors.join("\n---\n") : null,
    recorderError: w.recorderError(),
    shaders: w.shaders.map((s) => s.sha256),
    actual_settings: w.actualSettings(),
    jobs: w.jobs,
  };
}

async function runJobTimeMode(
  device: GPUDevice,
  plan: HarnessPlan,
  tableArr: Float32Array,
  uncapturedErrors: string[],
  harnessScopeErrors: string[],
  engine: {
    run: (d: GPUDevice, t: Float32Array, s: Settings) => Promise<{ result: GPUBuffer; record: GPUBuffer }>;
    shaderText: () => Promise<string>;
  } = RealEngine,
  expectedShaderOverride?: string
): Promise<{ ok: boolean; job_time: Record<string, unknown> }> {
  // Gap 25 (section 9.1): verify shaderText() gives the exact final shader BEFORE run() is called
  await assertFinalShaderText(plan, engine.shaderText, expectedShaderOverride);
  // Point 9: job_time is an engine run; time 1 job first, then read back and check 9.2 + meta + counters_text
  const j = plan.photons_per_job ?? 200_000;
  const jtBase = plan.job_time_spec?.settings ?? {
    seed: 2000900,
    runNumber: 0,
    photons: j,
    photonsPerJob: j,
    startEnergy: 510.99891,
    cutoff: 10,
    beamSize: 10,
    face: [0, 0, 0] as [number, number, number],
    direction: [0, 0, 1] as [number, number, number],
  };
  const reqRunNumber = randomRunNumber();
  const w = wrapDevice(device, { trackJobTiming: true });
  setStatus(`Timing 1 job of ${j} photons...`);
  const { result, record } = await engine.run(w.wrapped, tableArr, {
    ...jtBase,
    runNumber: reqRunNumber,
  });
  const startMs = w.jobSubmitStartMs();
  const doneP = w.jobDonePromise();
  let elapsedS = Number.NaN;
  if (startMs !== null && doneP !== null) {
    const endMs = await doneP;
    elapsedS = (endMs - startMs) / 1000;
  }
  await w.flushShaders();
  // Read back AFTER timing finished
  const rRes = await readBufferWithFiller(device, result, RESULT_WORDS);
  const rRec = await readBufferWithFiller(device, record, RECORD_WORDS);
  result.destroy();
  record.destroy();
  const lost = await isDeviceLost(device);
  const allScopeErrs = [...w.observedScopeErrors, ...rRes.scopeErrors, ...rRec.scopeErrors];
  harnessScopeErrors.push(...allScopeErrs);
  return {
    ok: lost === null && !rRes.deviceLost && !rRec.deviceLost && allScopeErrs.length === 0 && Number.isFinite(elapsedS),
    job_time: {
      job_time_s: elapsedS,
      photons_per_job: j,
      requested_run_number: reqRunNumber,
      result_b64: u32ToBase64(rRes.data),
      record_b64: u32ToBase64(rRec.data),
      counters_text: decodeCountersBigInt(rRes.data),
      fillerFound: rRes.fillerFound || rRec.fillerFound,
      deviceLost: lost !== null || rRes.deviceLost || rRec.deviceLost,
      scopeError: allScopeErrs.length > 0 ? allScopeErrs.join("\n---\n") : null,
      uncapturedError: uncapturedErrors.length > 0 ? uncapturedErrors.join("\n---\n") : null,
      recorderError: w.recorderError(),
      shaders: w.shaders.map((s) => s.sha256),
      actual_settings: w.actualSettings(),
      jobs: w.jobs,
    },
  };
}

async function runStubRecordReadErrorCases(
  device: GPUDevice,
  plan: HarnessPlan,
  uncapturedErrors: string[]
): Promise<Array<Record<string, unknown>>> {
  const out: Array<Record<string, unknown>> = [];
  for (const [name, withFiller] of [
    ["record read error without filler", false],
    ["record read error with filler", true],
  ] as const) {
    const spec: NonNullable<HarnessPlan["engine_runs"]>[number] = {
      id: withFiller ? "stub_rec_err_filler" : "stub_rec_err_clean",
      settings: {
        seed: 2000900,
        runNumber: 0,
        photons: 1_000,
        photonsPerJob: 1_000,
        startEnergy: 510.99891,
        cutoff: 10,
        beamSize: 10,
        face: [0, 0, 0],
        direction: [0, 0, 1],
      },
    };
    const origCreateBuf = device.createBuffer.bind(device);
    const origCreateEnc = device.createCommandEncoder.bind(device);
    const devProxy = new Proxy(device, {
      get(target, prop) {
        if (prop === "createBuffer") {
          return (desc: GPUBufferDescriptor) => {
            const buf = origCreateBuf(desc);
            if ((desc.usage & GPUBufferUsage.MAP_READ) !== 0 && desc.size === RECORD_WORDS * 4) {
              const origMap = buf.mapAsync.bind(buf);
              buf.mapAsync = async () => {
                // Keep real error scope capture after submit, then fail readback
                void origMap;
                throw new Error("simulated record mapAsync error");
              };
            }
            return buf;
          };
        }
        if (prop === "createCommandEncoder") {
          return (desc?: GPUCommandEncoderDescriptor) => {
            const enc = origCreateEnc(desc);
            if (withFiller) {
              const origCopy = enc.copyBufferToBuffer.bind(enc);
              enc.copyBufferToBuffer = ((...args: unknown[]) => {
                if (args.length === 5 && args[4] === RESULT_WORDS * 4) {
                  return (origCopy as (...a: unknown[]) => void)(args[0], args[1], args[2], args[3], RESULT_WORDS * 4 - 4);
                }
                return (origCopy as (...a: unknown[]) => void)(...args);
              }) as typeof enc.copyBufferToBuffer;
            }
            return enc;
          };
        }
        const val = Reflect.get(target, prop, target);
        return typeof val === "function" ? val.bind(target) : val;
      },
    });
    const res = await runEngineJob(devProxy, plan, spec, uncapturedErrors, async (d, t, s) => {
      const r = await StubEngine.run(d, t, s);
      // Destroy record before readback so Chrome emits a real validation error in the readback scope
      r.record.destroy();
      return r;
    });
    out.push({ name, ...res });
  }
  return out;
}

async function runStubJobTimeShaderTextChecks(
  device: GPUDevice,
  plan: HarnessPlan,
  tableArr: Float32Array,
  uncapturedErrors: string[],
  stubEngText: string
): Promise<Array<Record<string, unknown>>> {
  const cases: Array<{ name: string; shaderText: () => Promise<string> }> = [
    { name: "RIGHT job_time shaderText", shaderText: async () => stubEngText },
    { name: "job_time shaderText with extra LF", shaderText: async () => stubEngText + "\n" },
    { name: "job_time shaderText throws", shaderText: async () => { throw new Error("stub shaderText failed"); } },
  ];
  const out: Array<Record<string, unknown>> = [];
  for (const c of cases) {
    let runCalls = 0;
    const localScopeErrs: string[] = [];
    try {
      const jtRes = await runJobTimeMode(
        device,
        plan,
        tableArr,
        uncapturedErrors,
        localScopeErrs,
        {
          shaderText: c.shaderText,
          run: async (d, t, s) => {
            runCalls++;
            return StubEngine.run(d, t, s);
          },
        },
        stubEngText
      );
      out.push({
        name: c.name,
        ok: jtRes.ok && localScopeErrs.length === 0,
        error: localScopeErrs.length > 0 ? localScopeErrs.join("; ") : null,
        run_calls: runCalls,
      });
    } catch (err) {
      out.push({
        name: c.name,
        ok: false,
        error: err instanceof Error ? err.message : String(err),
        run_calls: runCalls,
      });
    }
  }
  return out;
}

async function runDeviceTestWithHashes(device: GPUDevice): Promise<{
  result: { pass: boolean; worst: Record<string, number> };
  shader_sha256: string;
  shader_hashes: string[];
  deviceLost: boolean;
  scopeErrors: string[];
}> {
  const w3 = wrapDevice(device);
  const result = await runDeviceTest(w3.wrapped);
  await w3.flushShaders();
  const uniq: Array<{ sha256: string; code: string }> = [];
  const seen = new Set<string>();
  for (const s of w3.shaders) {
    if (!seen.has(s.sha256)) {
      seen.add(s.sha256);
      uniq.push(s);
    }
  }
  const shader_sha256 = await sha256Hex(uniq.map((s) => s.code).join("\n"));
  const deviceLost = (await isDeviceLost(device)) !== null;
  return {
    result,
    shader_sha256,
    shader_hashes: uniq.map((s) => s.sha256),
    deviceLost,
    scopeErrors: w3.observedScopeErrors.slice(),
  };
}

async function main(): Promise<void> {
  const payload: Record<string, unknown> = {
    ok: false,
    error: null,
    deviceLost: null,
    scopeError: null,
    uncapturedError: null,
    externalViolation: null,
  };
  const externalViolations: string[] = [];
  const harnessScopeErrors: string[] = [];
  const origFetch = globalThis.fetch.bind(globalThis);
  const selfOrigin = window.location.origin;

  document.addEventListener("securitypolicyviolation", (ev) => {
    const uri = ev.blockedURI || "(unknown)";
    if (externalViolations.length < 20) externalViolations.push(`csp:${ev.effectiveDirective}:${uri}`);
  });

  globalThis.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    try {
      const rawUrl = typeof input === "string" ? input : (input instanceof URL ? input.href : input.url);
      const parsed = new URL(rawUrl, window.location.href);
      if (parsed.origin !== selfOrigin) {
        if (externalViolations.length < 20) externalViolations.push(`fetch:${parsed.origin}${parsed.pathname}`);
      }
    } catch {
      if (externalViolations.length < 20) externalViolations.push("fetch:invalid_url");
    }
    return origFetch(input, init);
  };

  let activeDevice: GPUDevice | null = null;
  try {
    if (!navigator.gpu) throw new Error("WebGPU not available");
    const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
    if (!adapter) throw new Error("No WebGPU adapter");
    const info = adapter.info;
    // Section 4 (E1): require full Chrome version from high-entropy userAgentData (never shortened x.0.0.0 or fallback)
    const ua = (navigator as unknown as { userAgentData?: { getHighEntropyValues: (k: string[]) => Promise<{ fullVersionList?: Array<{ brand: string; version: string }> }> } }).userAgentData;
    let chromeVersion = "";
    if (ua) {
      const he = await ua.getHighEntropyValues(["fullVersionList"]);
      const entry = he.fullVersionList?.find((x) => x.brand.includes("Chrome") || x.brand.includes("Chromium"));
      if (entry) chromeVersion = entry.version;
    }
    payload.gpu = {
      vendor: info.vendor,
      architecture: info.architecture,
      isFallbackAdapter: (info as unknown as { isFallbackAdapter?: boolean }).isFallbackAdapter,
    };
    payload.chrome = chromeVersion;
    if (!/^\d+\.\d+\.\d+\.\d+$/.test(chromeVersion) || /^\d+\.0\.0\.0$/.test(chromeVersion)) {
      payload.errorKind = "missing_chrome_version";
      throw new Error(`Missing or shortened Chrome fullVersionList version: '${chromeVersion}'`);
    }
    if (info.vendor !== "nvidia") {
      payload.errorKind = "wrong_gpu";
      throw new Error(`Expected vendor 'nvidia', got '${info.vendor}'`);
    }
    if ((info as unknown as { isFallbackAdapter?: boolean }).isFallbackAdapter !== false) {
      payload.errorKind = "wrong_gpu";
      throw new Error(`Expected isFallbackAdapter === false`);
    }

    const device = await adapter.requestDevice();
    activeDevice = device;
    const uncapturedErrors: string[] = [];
    device.addEventListener("uncapturederror", (ev: GPUUncapturedErrorEvent) => {
      if (uncapturedErrors.length < 10) uncapturedErrors.push(ev.error.message);
    });

    setStatus("Fetching test plan...");
    const planResp = await fetch("/plan.json");
    if (!planResp.ok) throw new Error(`Failed to fetch /plan.json: ${planResp.status}`);
    const plan = (await planResp.json()) as HarnessPlan;
    const tableArr = new Float32Array(plan.table);

    if (plan.mode === "stub") {
      StubEngine.setStubTableSha256(plan.table_sha256);
      const stubEngText = await StubEngine.shaderText();
      const stubEngSha = await sha256Hex(stubEngText);
      payload.stub_engine_shader_sha256 = stubEngSha;
      setStatus("Checking shaderText() (gap 25)...");
      payload.shader_text_checks = [
        { name: "RIGHT shaderText", ...(await verifyShaderText(StubEngine.shaderText, stubEngText)) },
        { name: "shaderText with extra LF", ...(await verifyShaderText(async () => stubEngText + "\n", stubEngText)) },
        { name: "shaderText throws", ...(await verifyShaderText(async () => { throw new Error("stub shaderText failed"); }, stubEngText)) },
      ];
      setStatus("Checking job_time shaderText() (gap 25)...");
      payload.job_time_shader_text_checks = await runStubJobTimeShaderTextChecks(device, plan, tableArr, uncapturedErrors, stubEngText);
      setStatus("Checking record read error handling (point 2)...");
      payload.record_read_error_checks = await runStubRecordReadErrorCases(device, plan, uncapturedErrors);
      setStatus("Running Test 3 (right)...");
      const t3w = await runDeviceTestWithHashes(device);
      payload.t3_right = { ...t3w.result, deviceLost: t3w.deviceLost, scopeErrors: t3w.scopeErrors };
      payload.t3_shader_sha256 = t3w.shader_sha256;
      payload.t3_shader_hashes = t3w.shader_hashes;
      setStatus("Running Test 3 mutants...");
      payload.t3_mutants = await runStubTest3Mutants(device);
      setStatus("Running small tests (1,2,4,5,6,7,10,11a,15a)...");
      const t11Cache = await fetchT11Inputs(plan);
      payload.small = await runSmallTests(device, plan, harnessScopeErrors, t11Cache);
      setStatus("Running stub wrong versions for tests 2, 6, 7, 10, 11a...");
      payload.small_mutants = await runStubSmallMutants(device, plan, t11Cache);
      setStatus("Running harness & device_test scope/lost wrong versions (point 8)...");
      payload.harness_mutants = await runStubHarnessScopeMutant(device);
      setStatus("Running Test 17 stub checks (incl. point 10 recorder)...");
      payload.t17_stub = await runStubTest17Checks(device, tableArr, uncapturedErrors);
      const t22Mutants: Array<Record<string, unknown>> = [];
      const mSpecs: Array<{ v: StubEngine.StubVariant; name: string; skip?: string }> = [
        { v: "missing_energy_check", name: "missing energy refusal" },
        { v: "right", name: "missing energy_9 refusal", skip: "energy_9" },
        { v: "right", name: "missing energy_513 refusal", skip: "energy_513" },
        { v: "right", name: "missing cutoff_9 refusal", skip: "cutoff_9" },
        { v: "right", name: "missing photons_999 refusal", skip: "photons_999" },
        { v: "right", name: "missing photons_400000001 refusal", skip: "photons_400000001" },
        { v: "right", name: "missing photonsPerJob_0 refusal", skip: "photonsPerJob_0" },
        { v: "right", name: "missing bad_table_byte refusal", skip: "bad_table_byte" },
        { v: "right", name: "missing face_inside_box refusal", skip: "face_inside_box" },
        { v: "right", name: "missing dir_out_of_box refusal", skip: "dir_out_of_box" },
        { v: "right", name: "missing beam1_on_side_face refusal", skip: "beam1_on_side_face" },
        { v: "right", name: "missing beam_neg1 refusal", skip: "beam_neg1" },
        { v: "right", name: "missing beam10_face_14_0_0 refusal", skip: "beam10_face_14_0_0" },
        { v: "square_only_plus", name: "square checked only on + side" },
        { v: "right", name: "missing beam10_face_n14_0_0 refusal", skip: "beam10_face_n14_0_0" },
        { v: "square_only_x", name: "square checked only along x" },
        { v: "right", name: "missing beam10_face_0_14_0 refusal", skip: "beam10_face_0_14_0" },
        { v: "right", name: "missing beam10_face_0_n14_0 refusal", skip: "beam10_face_0_n14_0" },
        { v: "right", name: "missing grazing_dir refusal", skip: "grazing_dir" },
        { v: "right", name: "missing dir_len_1001 refusal", skip: "dir_len_1001" },
        { v: "right", name: "missing dir_len_100005 refusal", skip: "dir_len_100005" },
        { v: "right", name: "missing workgroups_65536 refusal", skip: "workgroups_65536" },
        { v: "right", name: "missing face_15_dir_001 refusal", skip: "face_15_dir_001" },
        { v: "missing_nan_check", name: "missing NaN refusal" },
        { v: "right", name: "missing start_energy_nan refusal", skip: "start_energy_nan" },
        { v: "right", name: "missing photons_1000_5 refusal", skip: "photons_1000_5" },
        { v: "right", name: "missing cutoff_nan refusal", skip: "cutoff_nan" },
        { v: "right", name: "missing cutoff_inf refusal", skip: "cutoff_inf" },
        { v: "right", name: "missing beam_size_nan refusal", skip: "beam_size_nan" },
        { v: "right", name: "missing dir_nan refusal", skip: "dir_nan" },
        { v: "right", name: "missing seed_1_5 refusal", skip: "seed_1_5" },
        { v: "right", name: "missing photons_per_job_1000_5 refusal", skip: "photons_per_job_1000_5" },
        { v: "right", name: "missing face_15_0_40 refusal", skip: "face_15_0_40" },
        { v: "missing_lost_check", name: "missing device-lost check" },
        { v: "ignore_error_scope", name: "error scope ignored" },
        { v: "right", name: "missing validation scope setup", skip: "scope_validation_setup" },
        { v: "right", name: "missing oom scope setup", skip: "scope_oom_setup" },
        { v: "right", name: "missing internal scope setup", skip: "scope_internal_setup" },
        { v: "right", name: "missing out-of-memory scope", skip: "scope_oom" },
        { v: "right", name: "missing internal scope", skip: "scope_internal" },
        { v: "right", name: "missing scope_validation_after_submit refusal", skip: "scope_validation_after_submit" },
        { v: "right", name: "missing scope_oom_after_submit refusal", skip: "scope_oom_after_submit" },
        { v: "right", name: "missing scope_internal_after_submit refusal", skip: "scope_internal_after_submit" },
        { v: "ignore_scope_after_submit", name: "ignores error scopes after submit" },
        { v: "resolve_empty_object", name: "run() resolves without buffers" },
      ];
      setStatus(`Running Test 22 (right + all ${mSpecs.length + 1} full-suite stub mutants)...`);
      payload.t22_right = await runTest22Suite(device, tableArr, StubEngine.run, "right");
      for (const ms of mSpecs) {
        const res = await runTest22Suite(
          device, tableArr,
          (d, t, s) => StubEngine.runWithVariant(d, t, s, ms.v, ms.skip),
          ms.skip ?? ms.v
        );
        t22Mutants.push({
          name: ms.name,
          variant: ms.skip ?? ms.v,
          shader_sha256: stubEngSha,
          pass: res.pass,
          cases: res.cases,
        });
      }
      t22Mutants.push(await runStubFillerMutant(device, tableArr, stubEngSha));
      payload.t22_mutants = t22Mutants;
      payload.ok = true;
    } else if (plan.mode === "small") {
      setStatus("Running Test 3...");
      const t3w = await runDeviceTestWithHashes(device);
      payload.t3_right = { ...t3w.result, deviceLost: t3w.deviceLost, scopeErrors: t3w.scopeErrors };
      payload.t3_shader_sha256 = t3w.shader_sha256;
      payload.t3_shader_hashes = t3w.shader_hashes;
      setStatus("Running small tests...");
      payload.small = await runSmallTests(device, plan, harnessScopeErrors);
      payload.ok = true;
    } else if (plan.mode === "small_one") {
      const only = plan.small_only ?? [];
      if (only.includes("3")) {
        setStatus("Running Test 3...");
        const t3w = await runDeviceTestWithHashes(device);
        payload.t3_right = { ...t3w.result, deviceLost: t3w.deviceLost, scopeErrors: t3w.scopeErrors };
        payload.t3_shader_sha256 = t3w.shader_sha256;
        payload.t3_shader_hashes = t3w.shader_hashes;
      }
      setStatus(`Running small test(s): ${only.join(",")}...`);
      payload.small = await runSmallTests(device, plan, harnessScopeErrors);
      payload.ok = true;
    } else if (plan.mode === "job_time") {
      const jtRes = await runJobTimeMode(device, plan, tableArr, uncapturedErrors, harnessScopeErrors);
      payload.job_time = jtRes.job_time;
      payload.ok = jtRes.ok;
    } else if (plan.mode === "engine") {
      // Gap 25 (section 9.1): verify shaderText() gives the exact final shader BEFORE the first run starts
      await assertFinalShaderText(plan);
      const engOut: Record<string, unknown> = {};
      let stoppedByServer = false;
      for (const spec of plan.engine_runs ?? []) {
        setStatus(`Running engine job ${spec.id}...`);
        if (plan.post_each) {
          let runData: Record<string, unknown>;
          try {
            runData = await runEngineJob(device, plan, spec, uncapturedErrors);
          } catch (runErr) {
            const lostNow = await isDeviceLost(device);
            if (lostNow !== null) {
              payload.deviceLost = lostNow.message || "device lost";
              payload.errorKind = "device_lost";
              stoppedByServer = true;
              break;
            }
            throw runErr;
          }
          // Point 2: let queued uncapturederror events fire, then ALWAYS send the complete result WITH any error so Python checks 9.2 first!
          await new Promise((resolve) => setTimeout(resolve, 0));
          const lostBeforeSave = await isDeviceLost(device);
          let hasPostErr = false;
          if (lostBeforeSave !== null || runData.deviceLost) {
            runData.deviceLost = true;
            payload.deviceLost = lostBeforeSave?.message || "device lost";
            payload.errorKind = "device_lost";
            hasPostErr = true;
          }
          if (uncapturedErrors.length > 0) {
            runData.uncapturedError = uncapturedErrors.join("\n---\n");
            payload.uncapturedError = runData.uncapturedError;
            if (!payload.errorKind) payload.errorKind = "uncaptured_error";
            hasPostErr = true;
          }
          if (runData.scopeError) {
            harnessScopeErrors.push(String(runData.scopeError));
            if (!payload.errorKind) payload.errorKind = "scope_error";
            hasPostErr = true;
          }
          if (externalViolations.length > 0) {
            runData.externalViolation = externalViolations.join("; ");
            payload.externalViolation = runData.externalViolation;
            if (!payload.errorKind) payload.errorKind = "external_request";
            hasPostErr = true;
          }
          const saveResp = await origFetch("/save_run", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-Webdose-Token": RUN_TOKEN },
            body: JSON.stringify({
              id: spec.id,
              run: runData,
              gpu: payload.gpu,
              chrome: payload.chrome,
            }),
          });
          if (!saveResp.ok || hasPostErr) {
            stoppedByServer = true;
            payload.stoppedByServer = true;
            break;
          }
        } else {
          const runData = await runEngineJob(device, plan, spec, uncapturedErrors);
          if (runData.scopeError) harnessScopeErrors.push(String(runData.scopeError));
          engOut[spec.id] = runData;
        }
      }
      if (!plan.post_each) {
        payload.engine = engOut;
      }
      payload.ok = !stoppedByServer && !payload.deviceLost && uncapturedErrors.length === 0 && harnessScopeErrors.length === 0 && externalViolations.length === 0;
    } else if (plan.mode === "t22") {
      setStatus("Running Test 22 on engine...");
      payload.t22_right = await runTest22Suite(device, tableArr, RealEngine.run, "engine");
      payload.ok = true;
    } else {
      throw new Error(`Unknown harness mode: ${plan.mode}`);
    }

    if (harnessScopeErrors.length > 0) {
      payload.scopeError = harnessScopeErrors.join("\n---\n");
      payload.ok = false;
    }
    if (uncapturedErrors.length > 0) {
      payload.uncapturedError = uncapturedErrors.join("\n---\n");
      payload.ok = false;
    }
    const lost = await isDeviceLost(device);
    if (lost !== null) {
      payload.deviceLost = lost.message;
      payload.ok = false;
    }
  } catch (err) {
    payload.ok = false;
    payload.error = err instanceof Error ? `${err.message}\n${err.stack ?? ""}` : String(err);
    if (activeDevice) {
      const lostCatch = await Promise.race([activeDevice.lost, Promise.resolve(null)]);
      if (lostCatch !== null) {
        payload.deviceLost = lostCatch.message || "device lost";
      }
    }
  }

  // Also inspect browser resource entries for any non-self origin
  try {
    const entries = performance.getEntriesByType("resource") as PerformanceResourceTiming[];
    for (const e of entries) {
      try {
        const u = new URL(e.name, window.location.href);
        if (u.origin !== selfOrigin) {
          const msg = `resource:${u.origin}${u.pathname}`;
          if (!externalViolations.includes(msg) && externalViolations.length < 20) {
            externalViolations.push(msg);
          }
        }
      } catch {
        // ignore unparseable pseudo-URLs
      }
    }
  } catch {
    // ignore if performance API unavailable
  }
  if (externalViolations.length > 0) {
    payload.externalViolation = externalViolations.join("; ");
    payload.ok = false;
  }

  setStatus(payload.ok ? "Done! Posting results..." : `FAILED: ${payload.error ?? payload.externalViolation ?? payload.deviceLost ?? "see server log"}`);
  await origFetch("/result", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Webdose-Token": RUN_TOKEN },
    body: JSON.stringify(payload),
  });
}

main();
