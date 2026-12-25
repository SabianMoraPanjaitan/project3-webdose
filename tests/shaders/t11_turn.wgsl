// Small test shader for Test 11a: turn()
struct TurnIn {
  d: vec3<f32>,
  cosine: f32,
  phi: f32,
  pad0: f32,
  pad1: f32,
  pad2: f32,
};
@group(1) @binding(0) var<storage, read> t11_in: array<TurnIn>;
@group(1) @binding(1) var<storage, read_write> t11_out: array<vec4<f32>>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i >= arrayLength(&t11_in)) { return; }
  let item = t11_in[i];
  t11_out[i] = turn(item.d, item.cosine, item.phi);
}
