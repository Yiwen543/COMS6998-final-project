#!/usr/bin/env python3
"""Rebuild original state cuts and proof graph, then compare the archived queries."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from proof_chain import WITNESS_FILE, audit_one, source_for
from run import save, sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--receipt",type=Path,required=True)
    args=parser.parse_args()
    summary=json.loads((args.archive/"summary.json").read_text())
    checked=0
    total=0
    pairs=[]
    with TemporaryDirectory(prefix="phase15-proofs-") as directory:
        for original in summary:
            case,width=original["case"],original["width"]
            src=args.archive/f"{case}-{width}"
            raw=json.loads((src/"audit.json").read_text())
            assert raw["source_sha256"]==sha(source_for(case))
            assert raw["witness_sha256"]==sha(WITNESS_FILE)
            rebuilt=audit_one(Path(directory),case,width)
            assert rebuilt["status"]==original["status"]=="PASS",case
            fresh=json.loads((Path(directory)/f"{case}-{width}"/"audit.json").read_text())
            assert raw["elaboration_sha256"]==fresh["elaboration_sha256"]
            assert all(sha(src/name)==digest for name,digest in raw["elaboration_sha256"].items())
            assert len(raw["steps"])==len(fresh["steps"])
            for previous,current in zip(raw["steps"],fresh["steps"],strict=True):
                assert {k:v for k,v in previous.items() if k!="seconds"}=={
                    k:v for k,v in current.items() if k!="seconds"}
                query=src/previous["query"]
                assert sha(query)==previous["query_sha256"]
                assert "(assert false)" not in query.read_text()
                if not previous["baseline"]:
                    assert current["status"]=="unsat"
                    checked+=1
                total+=1
            pairs.append({"case":case,"width":width,"verified":True,
                          "audit_sha256":sha(src/"audit.json")})
    save(args.receipt,{"pairs":pairs,"certified_steps":checked,"som_only_probes":total-checked})
    print(f"Re-elaborated {len(summary)} pairs, rechecked {checked} certified CLI steps "
          f"and {total-checked} SOM-only probes")


if __name__=="__main__":
    main()
