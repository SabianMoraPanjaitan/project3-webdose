# Makes the photon table for the card (METHODOLOGY.md, section 6, "The table").
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

SOURCE_SHA256 = "d20090ac430be3a7cf84f947d60ed4911a8b5b7e24cb02879c765cbcfef61e23"
ROWS = 256

engine = Path(__file__).resolve().parent
source = (engine.parent / "geant4-reference" / "tables" / "water.csv").read_bytes()

source_sha256 = hashlib.sha256(source).hexdigest()
if source_sha256 != SOURCE_SHA256:
    raise SystemExit("water.csv has the wrong SHA-256: " + source_sha256)

rows = [r for r in csv.DictReader(source.decode("ascii").splitlines()) if r["is_grid_point"] == "1"]
if len(rows) != ROWS:
    raise SystemExit("wrong number of grid rows: " + str(len(rows)))

# ln in 64-bit, then rounded to 32-bit, little-endian. First all Compton, then all photoelectric.
values = [float(r[name]) for name in ("compton_per_cm", "photoelectric_per_cm") for r in rows]
table = np.log(np.array(values, dtype=np.float64)).astype(np.dtype(np.float32).newbyteorder("<")).tobytes()

hashes = {"source_sha256": source_sha256, "table_sha256": hashlib.sha256(table).hexdigest()}
(engine / "table.bin").write_bytes(table)
(engine / "table.json").write_bytes((json.dumps(hashes) + "\n").encode("ascii"))
print(hashes)
