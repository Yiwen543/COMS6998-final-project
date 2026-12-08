#!/usr/bin/env python3
"""Revalidate the W32 exclusion witnesses after a legacy job interference."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from run import CFG, ROOT, SUITE, save, trial

LEGACY = SUITE/"results/screen-v1/009-fir-24-raw/smtbmc.log"
EXCLUSIONS = (
    ("fir", "raw", CFG[1], "bmc5"),
    ("energy", "global_ec", CFG[0], "bmc8"),
    ("complex", "global_ec", CFG[0], "bmc8"),
    ("dualgain", "global_ec", CFG[0], "bmc8"),
)


def verify_legacy_stopped():
    probe=subprocess.run(["/usr/sbin/lsof","-Fpcfn","+D",str(LEGACY.parent)],
                         capture_output=True,text=True)
    if probe.returncode!=1 or probe.stdout or probe.stderr:
        raise ValueError("legacy FIR workspace still open or lsof could not verify process exit")


def restore_legacy_snapshot(evidence):
    inventory=json.loads((ROOT/"original_sha256.json").read_text())
    name=str(LEGACY.relative_to(SUITE.parent))
    wanted=inventory[name]
    data=LEGACY.read_bytes()
    if hashlib.sha256(data).hexdigest()==wanted:
        return
    sizes=[n for n in range(len(data)) if hashlib.sha256(data[:n]).hexdigest()==wanted]
    if len(sizes)!=1:
        raise ValueError("cannot recover exact archival log from the frozen digest")
    size,=sizes
    evidence.mkdir(exist_ok=True)
    (evidence/"log_at_restore.log").write_bytes(data)
    (evidence/"appended_bytes_at_restore.log").write_bytes(data[size:])
    with LEGACY.open("r+b") as stream:
        if stream.read()!=data:
            raise ValueError("legacy log changed during snapshot recovery")
        stream.truncate(size)
    if hashlib.sha256(LEGACY.read_bytes()).hexdigest()!=wanted:
        raise ValueError("restored bytes do not match the frozen digest")
    save(evidence/"restoration.json",
         {"path":name,"sha256":wanted,"prefix_bytes":size,
          "preserved_appended_bytes":len(data)-size,"prior_timings_potentially_affected":
          ["screen-v1","confirm-v1"]})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    verify_legacy_stopped()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    restore_legacy_snapshot(out.parent/"legacy-interference")
    records=[]
    for case,arm,cfg,mode in EXCLUSIONS:
        r=trial(out/f"{case}-{arm}-{cfg}",case,32,arm,cfg)
        m=r[mode]
        records.append({"case":case,"arm":arm,"cfg":cfg,"mode":mode,
                        "status":m["status"],"seconds":m["total_seconds"],
                        "excludes":m["status"]=="PASS" and m["total_seconds"]<=10.0})
    verify_legacy_stopped()
    save(out/"exclusions.json",records)
    if not all(r["excludes"] for r in records):
        raise SystemExit("repeat the full clean W32 matrix for each unresolved family")


if __name__=="__main__":
    main()
