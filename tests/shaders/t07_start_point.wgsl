// Small test shader for Test 7: start_point()
@group(1) @binding(0) var<storage, read_write> t7_xy: array<vec2<f32>>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let id = gid.x;
  if (!in_job(id)) { return; }
  let p = photon_number(id);
  let q = start_point(p);
  t7_xy[p] = vec2<f32>(q.x, q.y);
}
