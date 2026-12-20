"""Stage the verified main evaluator in a disposable directory."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="Checkout containing dvrpsim source")
    parser.add_argument("built", type=Path, help="Directory with the two .pyd files and build manifest")
    parser.add_argument("stage", type=Path)
    args = parser.parse_args()
    args.stage.mkdir(parents=True, exist_ok=False)
    source = args.repo / "dvrpsim"
    for path in (*source.glob("*.py"), source / "input_git_metadata.json", source / "input_manifest.json"):
        shutil.copy2(path, args.stage)
    for name in ("native", "source_overlay"):
        shutil.copytree(source / name, args.stage / name)
    for name in ("native_build_manifest.json", "f4batch.cp313-win_amd64.pyd",
                 "fast_forecast.cp313-win_amd64.pyd"):
        shutil.copy2(args.built / name, args.stage / name)
    subprocess.run([sys.executable, str((args.stage / "native_manifest.py").resolve()), "verify"],
                   check=True)


if __name__ == "__main__":
    main()
