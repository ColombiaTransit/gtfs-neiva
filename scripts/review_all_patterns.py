"""Reproject stop candidates for corrected 112 shapes, preserving other patterns."""
import csv,json,hashlib
from collections import Counter,defaultdict
from shapely.geometry import Point
from shapely.ops import transform
from compare_shapes import ROOT,PROJ,PIN,line
from review_stop_candidates import projection
from review_route112 import INV,read

OUT=ROOT/"patterns-review"
def write(name,rows,fields=None):
    if fields is None:fields=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def main():
    OUT.mkdir(exist_ok=True)
    decision=json.loads((ROOT/"local112-final-review/summary.json").read_text())
    if decision["ida_status"]!="all_zones_screened" or decision["ida_reverse_votes_after"]!=0 or decision["regreso_status"]!="all_zones_screened":
        raise ValueError("Unexpected geometry decision artifact")
    features=json.loads((ROOT/"local112-final-review/review.geojson").read_text())["features"]
    shapes={}
    for f in features:
        p=f["properties"]
        if p.get("kind")!="composite_research_only":continue
        d=p["direction"]
        if d in shapes or p["status"]!="all_zones_screened":raise ValueError("Invalid composite")
        g,n=line(f["geometry"]["coordinates"])
        if n:raise ValueError("Invalid coordinate")
        shapes[d]=g
    if set(shapes)!={"Ida","Regreso"}:raise ValueError("Missing composite")
    stops=read(ROOT/"stop-review/stop_inventory_review.csv")
    ids={r["candidate_stop_id"] for r in stops}
    if len(stops)!=578 or len(ids)!=578:raise ValueError("Unexpected stop inventory")
    old=read(ROOT/"direction-review/provisional_stop_patterns.csv")
    others=[r for r in old if r["route_id"]!="112"]
    accepted=[r for r in others if r["candidate_class"].startswith("right_side")]
    if len(accepted)!=1419 or len({(r["route_id"],r["direction_label"]) for r in accepted})!=32:raise ValueError("Unexpected previous patterns")
    new=[];coverage=[];gaps=[]
    for d,g in shapes.items():
        rr=[];selected=[]
        for stop in stops:
            p=transform(PROJ,Point(float(stop["lon"]),float(stop["lat"])))
            dist,s,q,side=projection(p,g)
            if dist>100:continue
            # Repeated passes can produce ambiguous stop order; detect another
            # close, nonadjacent segment before using the nearest projection.
            chain=0;alternatives=[]
            from shapely.geometry import LineString
            for a,b in zip(g.coords,list(g.coords)[1:]):
                seg=LineString([a,b])
                if seg.length==0:continue
                if seg.distance(p)<=dist+3 and seg.distance(p)<=30:
                    along=chain+seg.project(p)
                    if abs(along-s)>100:alternatives.append(along)
                chain+=seg.length
            if alternatives:cls="repeated_pass_review"
            elif dist<=15 and side=="right":cls="right_side_candidate"
            elif dist<=30 and side=="right":cls="right_side_review"
            elif dist<=30 and side=="left":cls="left_side_review"
            elif dist<=30:cls="side_indeterminate"
            else:cls="distance_review"
            lon,lat=INV(q.x,q.y)
            r={"candidate_stop_id":stop["candidate_stop_id"],"lon":stop["lon"],"lat":stop["lat"],
               "source_feature_indices":stop["source_feature_indices"],"route_id":"112","direction_label":d,
               "corrected_distance_m":round(dist,2),"travel_along_m":round(s,2),
               "projection_lon":round(lon,8),"projection_lat":round(lat,8),"travel_side_hint":side,
               "orientation_hint":"accepted_composite","candidate_class":cls,"boarding_status":"unverified",
               "provisional_sequence":"","geometry_basis":"corrected_112_composite","alternate_chainages_m":"|".join(str(round(x,1)) for x in alternatives)}
            rr.append(r)
            if cls.startswith("right_side"):selected.append((s,r))
        selected.sort(key=lambda x:(x[0],x[1]["candidate_stop_id"]))
        for i,(_,r) in enumerate(selected,1):r["provisional_sequence"]=i
        vals=[0]+[s for s,_ in selected]+[g.length]
        for a,b in zip(vals,vals[1:]):
            if b-a<1000:continue
            p,q=g.interpolate(a),g.interpolate(b)
            x,y=INV(p.x,p.y);xx,yy=INV(q.x,q.y)
            inside=Counter(r["candidate_class"] for r in rr if a+1<float(r["travel_along_m"])<b-1)
            gaps.append({"route_id":"112","direction_label":d,"from_m":round(a,2),"to_m":round(b,2),"gap_m":round(b-a,2),"start_lon":x,"start_lat":y,"end_lon":xx,"end_lat":yy,"other_candidates":json.dumps(inside,sort_keys=True)})
        nearest_start=sorted((Point(g.coords[0]).distance(transform(PROJ,Point(float(r["lon"]),float(r["lat"])))),r["candidate_stop_id"]) for r in stops)
        nearest_end=sorted((Point(g.coords[-1]).distance(transform(PROJ,Point(float(r["lon"]),float(r["lat"])))),r["candidate_stop_id"]) for r in stops)
        coverage.append({"direction":d,"length_m":round(g.length,2),"classes":dict(Counter(r["candidate_class"] for r in rr)),
                         "selected_pairs":len(selected),"first_selected_gap_m":round(vals[1],2) if selected else None,
                         "last_selected_gap_m":round(g.length-vals[-2],2) if selected else None,
                         "nearest_start_stop":nearest_start[0][1],"nearest_start_m":round(nearest_start[0][0],2),
                         "nearest_end_stop":nearest_end[0][1],"nearest_end_m":round(nearest_end[0][0],2),
                         "largest_gap_m":round(max(b-a for a,b in zip(vals,vals[1:])),2)})
        new.extend(rr)
    combined=others+new
    provisional=[r for r in combined if r["candidate_class"].startswith("right_side")]
    provisional.sort(key=lambda r:(r["route_id"],r["direction_label"],float(r["travel_along_m"]),r["candidate_stop_id"]))
    used={r["candidate_stop_id"] for r in provisional}
    if not used<=ids:raise ValueError("Unknown stop ID")
    patterns=defaultdict(list)
    for r in provisional:patterns[r["route_id"],r["direction_label"]].append(r)
    for key,rs in patterns.items():
        if [int(r["provisional_sequence"]) for r in rs]!=list(range(1,len(rs)+1)):raise ValueError(f"Invalid order {key}")
    write("route112_candidates.csv",new)
    write("all_direction_candidates.csv",combined)
    write("provisional_stop_patterns.csv",provisional)
    write("unassigned_stop_inventory.csv",[r for r in stops if r["candidate_stop_id"] not in used],list(stops[0]))
    write("route112_gaps_over_1km.csv",gaps,["route_id","direction_label","from_m","to_m","gap_m","start_lon","start_lat","end_lon","end_lat","other_candidates"])
    report={"unchanged_non112_pairs":len(accepted),"route112":coverage,"provisional_pairs":len(provisional),
            "patterns_with_candidates":len(patterns),"unique_provisional_stops":len(used),"unassigned_stops":len(ids-used),
            "route112_gaps_over_1km":len(gaps),"source_commit":PIN,
            "geometry_artifact_sha256":hashlib.sha256((ROOT/"local112-final-review/review.geojson").read_bytes()).hexdigest(),
            "limitations":"112 uses distance to corrected working geometry, not both old sources; other 32 keep prior dual-source criteria. Right side and chainage are spatial evidence, not verified boarding. No stop deletion, invented terminals, official names, production GTFS or source rights clearance."}
    (OUT/"summary.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
