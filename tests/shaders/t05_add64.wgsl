// Small test shader for Test 5: add64 (mode in settings.run_number)
// run_number: 0 = pair edge cases, 1 = 2^20 x 64 to counter 0, 2 = 2^20 x 64 to counter thread%30, 3 = +1 job to counter 0
@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
  let id = gid.x;
  if (settings.run_number == 0u) {
    if (id == 0u) {
      // Counter 0: 0xffffffff + 1
      add64(0u, 0xffffffffu);
      add64(0u, 1u);
      // Counter 1: 0 + 0
      add64(1u, 0u);
      add64(1u, 0u);
      // Counter 2: 3 * 2143284736
      add64(2u, 2143284736u);
      add64(2u, 2143284736u);
      add64(2u, 2143284736u);
    }
    return;
  }
  if (!in_job(id)) { return; }
  if (settings.run_number == 3u) {
    if (id == 0u) {
      add64(0u, 1u);
    }
    return;
  }
  let thread = photon_number(id);
  let target = select(0u, thread % 30u, settings.run_number == 2u);
  for (var b: u32 = 0u; b < 64u; b = b + 1u) {
    let w = draws(thread, 1u, b);
    add64(target, w.x % 2143284737u);
  }
}
