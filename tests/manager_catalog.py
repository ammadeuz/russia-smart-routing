"""Run the actual Zapret-Manager catalog flattener and AWK importer against the snapshot."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

manager, catalog = map(lambda p: Path(p).resolve(), sys.argv[1:])
code = manager.read_text()
flatten_at = code.index("\n_json_flat() {\n")
import_at = code.index("\n_st_cat_build() {\n", flatten_at)
prelude = code[flatten_at:import_at]
with tempfile.TemporaryDirectory() as tmp:
    temp = Path(tmp)
    test = temp / "test.sh"
    test.write_text(prelude + """
set -e
_json_flat "$1" > "$2/flat"
awk -F '\\t' -v kp=zmc0_ -v gname=Russia -v idx="$2/index" -v meta="$2/meta" "$ZM_CAT_AWK" "$2/flat" > "$2/services"
""")
    subprocess.run(["sh", str(test), str(catalog), str(temp)], check=True)
    manifest = json.loads(catalog.read_text())
    expect = [(e, "d") for e in manifest["domain_lists"]] + [(e, "s") for e in manifest["categories"]]
    actual = set((temp / "index").read_text().splitlines())
    assert actual == {f'zmc0_{e["id"]}|{e["format"]}|{e["url"]}|{kind}' for e, kind in expect}
    tiles = (temp / "services").read_text().splitlines()
    assert len(tiles) == 1
    assert tiles[0].split("|")[7] == "zmc0_rsr_universal,zmc0_rsr_service_ip"
    print("OK: the actual Zapret-Manager parser exposes one tile with both sets")
