"""Execute every revised required experiment and the existing optional models."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", default="/home/xzx/fsad_resources/data/visa")
    ap.add_argument("--out", default="results_revised")
    ap.add_argument("--required-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--stages", nargs="+", help="Run selected independent stages")
    ap.add_argument("--status-file", default="run_status.json")
    args = ap.parse_args()
    os.chdir(ROOT)
    out = Path(args.out).resolve()
    (out / "logs").mkdir(parents=True, exist_ok=True)
    common = [sys.executable, "-u", "-B", "scripts/run.py", "--data-root", args.data_root,
              "--dataset", "visa", "--out", str(out), "--device", "cuda",
              "--save-maps", "--save-panels", "1"]
    stages = [
        ("official_anomalydino", ["--method", "official_anomalydino"]),
        ("foreground_bank", ["--method", "official_anomalydino", "--tag", "foreground_bank",
                             "--opt", "mask_ref_images=true"]),
        ("template_diff", ["--method", "template_diff", "--opt", "work_size=448", "align=none", "n_templates=1"]),
    ]
    if not args.required_only:
        stages += [
            ("reimplementation", ["--method", "anomalydino"]),
            ("autoencoder", ["--method", "autoencoder", "--shots", "-1", "8", "--seeds", "0", "--opt", "steps=2000"]),
            ("anomalyclip", ["--method", "anomalyclip", "--opt", "test_dataset=visa"]),
        ]
    if args.stages:
        available = {name for name, _ in stages}
        if not set(args.stages) <= available:
            ap.error(f"Unknown stages: {set(args.stages) - available}")
        stages = [(name, command) for name, command in stages if name in args.stages]
    status_path = out / args.status_file
    state = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "status": "running", "stages": []}
    for name, extra in stages:
        command = common + extra
        print("[stage]", name, " ".join(command), flush=True)
        if args.dry_run:
            continue
        stage = {"name": name, "command": command, "status": "running", "started": time.time()}
        state["stages"].append(stage)
        status_path.write_text(json.dumps(state, indent=2))
        with (out / "logs" / f"{name}.log").open("a", buffering=1) as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        stage.update(status="complete" if result.returncode == 0 else "failed",
                     returncode=result.returncode, elapsed_s=time.time()-stage["started"])
        status_path.write_text(json.dumps(state, indent=2))
        if result.returncode:
            state["status"] = "failed"
            status_path.write_text(json.dumps(state, indent=2))
            raise SystemExit(f"Stage {name} failed; inspect {out / 'logs' / (name+'.log')}")
        print("[complete]", name, round(stage["elapsed_s"], 1), "seconds", flush=True)
    if args.dry_run:
        return
    state["status"] = "complete"
    state["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    status_path.write_text(json.dumps(state, indent=2))


if __name__ == "__main__":
    main()
