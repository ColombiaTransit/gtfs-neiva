"""Verify the frozen Neiva editor baseline independently of ZIP timestamps."""
import argparse,csv,hashlib,io,json,zipfile
from collections import defaultdict
from pathlib import Path

FROZEN={"agency.txt","routes.txt","stops.txt","shapes.txt"}
def read_tables(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError("Invalid ZIP")
        names=z.namelist()
        if len(set(names))!=len(names) or any("/" in n or not n.endswith(".txt") for n in names):
            raise ValueError("Unexpected archive members")
        return {name:z.read(name) for name in names}

def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"),newline="")))

def sequences(tables):
    trips={r["trip_id"]:r["shape_id"] for r in rows(tables["trips.txt"])}
    per_trip=defaultdict(list)
    for r in rows(tables["stop_times.txt"]):
        per_trip[r["trip_id"]].append((int(r["stop_sequence"]),r["stop_id"],r["shape_dist_traveled"]))
    result={}
    if set(per_trip)!=set(trips):raise ValueError("Incomplete stop sequence")
    for tid,seq in per_trip.items():
        key=trips[tid]
        seq=sorted(seq)
        if key in result and result[key]!=seq:raise ValueError("Conflicting sequences for shape "+key)
        result[key]=seq
    return result

def compare(original,generated,original_summary,generated_summary):
    same_profile=original_summary["assumptions"]==generated_summary["assumptions"]
    diffs=[]
    if set(original)!=set(generated):diffs.append("table_inventory")
    table_reports={}
    for n in sorted(set(original)&set(generated)):
        equal=original[n]==generated[n]
        table_reports[n]={"identical":equal,"original_sha256":hashlib.sha256(original[n]).hexdigest(),
                          "generated_sha256":hashlib.sha256(generated[n]).hexdigest()}
        if not equal and (same_profile or n in FROZEN):diffs.append(n)
    if sequences(original)!=sequences(generated):diffs.append("stop_pattern_sequences")
    for key in ("routes","shapes","stops","used_stops","unused_stops","original_stop_pattern_pairs","source_commit","shape_source_sha256","corrected_geometry_sha256"):
        if original_summary[key]!=generated_summary[key]:diffs.append(key)
    return {"status":"pass" if not diffs else "fail","same_service_profile":same_profile,
            "all_csv_tables_byte_identical":set(original)==set(generated) and all(t["identical"] for t in table_reports.values()),
            "tables":table_reports,"unexpected_differences":diffs,
            "scope":"CSV bytes, source geometry checksums and stop-pattern sequences; ZIP metadata may differ. If the service profile is intentionally edited, schedule tables may differ, but frozen routes, stops and shapes may not."}

def main():
    p=argparse.ArgumentParser()
    for arg in ("original","generated","original-summary","generated-summary","out"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    report=compare(read_tables(a.original),read_tables(a.generated),
                   json.loads(a.original_summary.read_text()),json.loads(a.generated_summary.read_text()))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2))
    print("NEIVA_REPRODUCTION",json.dumps(report),flush=True)
    if report["status"]!="pass":raise SystemExit(1)

if __name__=="__main__":main()
