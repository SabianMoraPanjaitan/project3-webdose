"""Checks finished Geant4 runs: python3 check_runs.py run1.json run2.json ..."""
import json, sys

bad, seen = [], {}
for name in sys.argv[1:]:
    d = json.load(open(name))
    n, e_in = d["photons"], d["energy_in_keV"]
    tests = {
        "electrons never move": d["n_electron_steps"] == 0,
        "no other process": d["n_other"] == 0,
        "energy adds up": abs(d["absorbed_keV"] + d["escaped_keV"] - e_in) < 1e-9 * e_in,
        "every photon has one ending": d["n_photoelectric"] + d["n_cutoff"] + d["n_escaped"] == n,
        "no energy on slice borders": d["border_energy_keV"] == 0,
        "right Compton model": d["compton_model"] == "Klein-Nishina",
        "right photoelectric model": d["photoelectric_model"] == "PhotoElectric",
        "right water, cutoff and mass": d["water_g_cm3"] == 1 and d["cutoff_keV"] == 10 and d["slice_mass_g"] == 900,
    }
    bad += [f"{name}: {t}" for t, ok in tests.items() if not ok]
    key = (d["absorbed_keV"], d["n_compton"])
    if key in seen:
        bad.append(f"{name}: same result as {seen[key]}")
    seen[key] = name
print("\n".join(bad) or f"all {len(seen)} runs OK")
sys.exit(bool(bad))
