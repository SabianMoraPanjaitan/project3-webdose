// Small test shader for Test 4: Table readback + mu(E) halfway and edge checks
@group(1) @binding(0) var<storage, read> t4_energies: array<f32>;
@group(1) @binding(1) var<storage, read_write> t4_mu: array<vec2<f32>>;
@group(1) @binding(2) var<storage, read_write> t4_table_copy: array<f32, 512>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  if (i < 512u) {
    t4_table_copy[i] = table[i];
  }
  if (i < arrayLength(&t4_energies)) {
    t4_mu[i] = mu(t4_energies[i]);
  }
}
