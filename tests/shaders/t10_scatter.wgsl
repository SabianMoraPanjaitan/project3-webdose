// Small test shader for Test 10: scatter()
@group(1) @binding(0) var<storage, read_write> t10_out: array<vec4<f32>>; // cosine, energy, ok(1/0), 0

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let id = gid.x;
  if (!in_job(id)) { return; }
  let p = photon_number(id);
  let s = scatter(p, 1u, settings.start_energy);
  t10_out[p] = vec4<f32>(s.cosine, s.energy, select(0.0, 1.0, s.ok), 0.0);
}
