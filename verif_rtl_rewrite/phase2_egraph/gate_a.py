#!/usr/bin/env python3
"""Close Step A proof, simulation, and formal controls before admitting Step B."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from certify_a import HERE, legacy, run_pair, sha, save
from step_a import ARCHIVE, CALIBRATION, CASES, phase15
from check_probe import INTERFACES, tools_control


def read(path):
    return json.loads(path.read_text())


def verify_proof(root, case, width):
    first = run_pair(root,case,width)
    path = root/f"{case}-{width}"
    recorded = read(path/"receipt.json")
    with tempfile.TemporaryDirectory(prefix="regime4-replay-") as fresh:
        rebuilt = Path(fresh)
        second = run_pair(rebuilt,case,width)
        after = rebuilt/path.name
        result = read(after/"receipt.json")
        if first != second or len(recorded["steps"]) != len(result["steps"]):
            raise ValueError("replay summary changed")
        for before, verified in zip(recorded["steps"],result["steps"],strict=True):
            query = before["query"]
            scheme = lambda row: {k:v for k,v in row.items() if k!="seconds"}
            if scheme(before) != scheme(verified) or sha(path/query)!=sha(after/query):
                raise ValueError(f"replay obligation changed at {query}")
            if "(assert false)" in (path/query).read_text():
                raise ValueError(f"trivialized query {query}")
        for variant in ("raw.json","manual.json"):
            if sha(path/variant) != sha(after/variant):
                raise ValueError(f"RTLIL replay changed {variant}")
    return dict(first,replayed_steps=len(recorded["steps"]),
                theorem_steps=sum(not r["baseline"] for r in recorded["steps"]))


def check_controls(root,case,width):
    frozen=phase15.SOURCES
    if case in ("energy_elim","scale_cmp"):
        phase15.SOURCES += (HERE/"datapaths.sv",HERE/"properties.sv")
        phase15.COVERS[case]=5
        inputs={"valid":1,"clear":1,"sample_a":"W","sample_b":"W"}
        if case=="scale_cmp":
            inputs["gain_hi"]="W-1"
        INTERFACES[case]=(inputs,{"alarm":1,"fault":1})
    try:
        cover=phase15.trial(root/f"{case}-{width}-cover",case,width,"manual",phase15.CFG[0],
                            control="cover")
        mutant=phase15.trial(root/f"{case}-{width}-mutate",case,width,"manual",phase15.CFG[0],
                             control="mutate")
    finally:
        phase15.SOURCES=frozen
    sim_path=root/f"{case}-{width}-sim"
    sim_path.mkdir()
    tools={name:shutil.which(name) for name in ("verilator","iverilog","vvp")}
    source=HERE/"datapaths.sv" if case in ("energy_elim","scale_cmp") else legacy.source_for(case)
    sim=tools_control(source,case,width,sim_path,tools)
    save(sim_path/"receipt.json",sim)
    return {"cover":cover.get("control_result",{}).get("status")=="PASS",
            "mutation_detected":mutant.get("control_result",{}).get("status")=="FAIL",
            "lint_and_264_cycles":sim["pass"]}


def evaluate(timing_dir, out):
    original=read(timing_dir/"metadata.json")
    if any(sha(Path(path))!=digest for path,digest in original["sources"].items()):
        raise ValueError("Step A sources no longer match the timing receipts")
    if original["archive_trials_sha256"]!=sha(ARCHIVE/"results/confirm-v2/trials.jsonl"):
        raise ValueError("alias archive changed")
    out.mkdir()
    proofs=out/"proofs"
    controls=out/"controls"
    proofs.mkdir()
    controls.mkdir()
    timing=read(timing_dir/"timing_gate.json")
    fresh={(row["case"],row["width"]):[row] for row in timing["fresh"]}
    fresh["alias",32]=timing["alias_repeats"]
    rows=[]
    for case,width in (("alias",32),*CASES):
        stat=fresh[case,width]
        row={"case":case,"width":width,"timing":stat,"admitted":False}
        try:
            row["audit"]=verify_proof(proofs,case,width)
        except (ValueError,RuntimeError) as exc:
            row["audit"]={"proof":"REJECTED","reason":str(exc)}
        row["checks"]=check_controls(controls,case,width)
        row["admitted"]=(
            width==32 and all(t["timing_eligible"] and t["manual_induction"] is not None
                             for t in stat) and row["audit"]["proof"]=="PASS" and
            row["audit"]["direct_som_all_state_endpoints"] is False and
            all(row["checks"].values())
        )
        rows.append(row)
        save(out/"progress.json",rows)
        print(f"{case}/{width}: admitted={row['admitted']}",flush=True)
    admitted=sorted(row["case"] for row in rows if row["admitted"] and row["case"] in CALIBRATION)
    result={"go":len(admitted)>=3,"admitted":admitted,"required":3,"records":rows}
    save(out/"decision.json",result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("timing",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    result=evaluate(args.timing.resolve(),args.output.resolve())
    print(json.dumps({k:v for k,v in result.items() if k!="records"}))


if __name__=="__main__":
    main()
