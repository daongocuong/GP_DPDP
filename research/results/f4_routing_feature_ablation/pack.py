from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
root = Path(__file__).resolve().parent
with ZipFile(root / "evidence.zip", "w", ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted((root / "runs").glob("*/*/*")):
        z.write(p, p.relative_to(root))
    for p in sorted((root / "vnsme").glob("*/*/*.json")):
        if p.name != "manifest.json":
            z.write(p, p.relative_to(root))
        else:
            m = json.loads(p.read_text())
            keep = ["initial_locations", "contract_version", "policy", "vnsme_internal_search_budget_seconds", "seed"]
            z.writestr(str(p.relative_to(root)).replace("\\","/").replace("manifest.json","settings.json"),
                       json.dumps({k:m[k] for k in keep if k in m}))
