"""Route 112: targeted boundary and roundabout review, not production GTFS."""
import csv,json,math
from shapely.geometry import LineString,Point
from shapely.ops import substring
from compare_shapes import ROOT,PIN,fetch,line,compare
from audit_directions import road_index
from review_local112 import feature,votes,merge_parts,matching
from retry_local112 import retry
from review_route112 import read

OUT=ROOT/"local112-final-review"
ROUNDABOUT=312274180
def load_feature(f):
    g,n=line(f["geometry"]["coordinates"])
    if n:raise ValueError("Invalid feature")
    return g
def roundabout_review(src,candidate,ring,roads,meta,tree):
    m=compare(src,candidate)
    f,r=votes(candidate,roads,meta,tree)
    # Keep global maximum, length and endpoint bounds. Permit only the
    # specific roundabout's forward arc to explain the failed P95.
    checks=[]
    for a,b in ((src,candidate),(candidate,src)):
        n=math.ceil(a.length/20)
        pairs=[(p.distance(b),p.distance(ring)) for p in (a.interpolate(i/n,normalized=True) for i in range(n+1))]
        outside=sorted(d for d,q in pairs if q>5)
        checks.append({"samples_over_30m":sum(d>30 for d,q in pairs),
                       "over_30m_outside_roundabout":sum(d>30 and q>5 for d,q in pairs),
                       "outside_p95_m":round(outside[math.ceil(.95*len(outside))-1],2) if outside else None})
    # Audit traversal on the closed OSM ring; use modular chainage to handle
    # the ring's arbitrary start node.
    ring_s=[]
    for s in range(0,int(candidate.length),2):
        p=candidate.interpolate(s)
        if p.distance(ring)<=1.5:ring_s.append((s,ring.project(p)))
    forward=reverse=0
    for (a,x),(b,y) in zip(ring_s,ring_s[1:]):
        if b-a>4:continue
        delta=(y-x+ring.length/2)%ring.length-ring.length/2
        if .25<delta<=5:forward+=1
        elif -5<=delta<-.25:reverse+=1
    ok=(all(c["over_30m_outside_roundabout"]==0 and c["outside_p95_m"] is not None and c["outside_p95_m"]<=30 for c in checks)
        and checks[1]["samples_over_30m"]>0
        and max(m["app_to_movi_max_m"],m["movi_to_app_max_m"])<=80
        and abs(m["length_diff_pct"])<=15
        and max(m["start_gap_m"],m["end_gap_m"])<=10
        and r==0 and f>=5 and forward>=10 and reverse==0)
    return {"status":"passes_named_roundabout_exception" if ok else "roundabout_review_failed",
            "osm_roundabout_way":ROUNDABOUT,"osm_roundabout_forward_steps":forward,"osm_roundabout_reverse_steps":reverse,
            "source_to_candidate":checks[0],"candidate_to_source":checks[1],"forward_votes":f,"reverse_votes":r,**m}
def main():
    OUT.mkdir(exist_ok=True)
    osm=json.loads((ROOT/"direction-review/osm.json").read_text())
    ways={e["id"]:e.get("tags",{}) for e in osm["elements"] if e["type"]=="way"}
    roads,meta,tree=road_index(osm["elements"])
    matches=[e for e in osm["elements"] if e["type"]=="way" and e["id"]==ROUNDABOUT]
    if len(matches)!=1 or matches[0]["tags"].get("junction")!="roundabout" or matches[0]["tags"].get("name")!="Glorieta Las Antípodas" or matches[0]["tags"].get("oneway") in ("-1","no"):raise ValueError("Roundabout evidence mismatch")
    ring,n=line([(p["lon"],p["lat"]) for p in matches[0]["geometry"]])
    if n or not ring.is_closed:raise ValueError("Invalid roundabout geometry")
    prev=json.loads((ROOT/"local112-retry/review.geojson").read_text())["features"]
    def pick(zone,kind,**criteria):
        return next(f for f in prev if f["properties"].get("zone")==zone and f["properties"].get("kind")==kind and all(f["properties"].get(k)==v for k,v in criteria.items()))
    zones={r["zone"]:r for r in read(ROOT/"local112-review/zone_review.csv")}
    fs,_=fetch("ruta112Ida.geojson");g,n=line(fs[0]["geometry"]["coordinates"])
    if n:raise ValueError("Invalid source geometry")
    patches=[];features=[];attempts=[]
    for name in ("Ida-1","Ida-2"):
        z=zones[name];f=pick(name,"router_candidate",status="passes_geometry_screen")
        patches.append((float(z["from_m"]),float(z["to_m"]),load_feature(f)));features.append(f)
    # The old endpoint at 7270 m lies on the wrong side of Calle 8.
    # Extend to Avenida Carrera 7, but never overlap zone 4 at 7420 m.
    a=float(zones["Ida-3"]["from_m"])
    for b in (7350.,7325.,7375.,7400.):
        hit=matching(g,b,roads,meta,tree,ways)
        if not hit or hit[0]>5 or "carrera 7" not in hit[5].lower():
            attempts.append({"end_m":b,"status":"boundary_not_supported"});continue
        for step,block in ((50,5),(25,5)):
            h,m=retry(g,a,b,roads,meta,tree,ways,step,block)
            row={"end_m":b,"boundary_osm_way":hit[1],"boundary_distance_m":round(hit[0],2),**m}
            attempts.append(row);print("Ida-3",json.dumps(row),flush=True)
            if h is not None:features.append(feature(h,{"zone":"Ida-3","kind":"candidate","end_m":b,"status":m["status"]}))
            if m["status"]=="passes_geometry_screen":
                patches.append((a,b,h));break
        else:continue
        break
    a4,b4=(float(zones["Ida-4"][k]) for k in ("from_m","to_m"))
    h4=load_feature(pick("Ida-4","retry_candidate",step_m=50,blocksize=5))
    result4=roundabout_review(substring(g,a4,b4),h4,ring,roads,meta,tree)
    print("Ida-4",json.dumps(result4),flush=True)
    features.append(feature(h4,{"zone":"Ida-4","kind":"roundabout_candidate","status":result4["status"]}))
    if result4["status"]=="passes_named_roundabout_exception":patches.append((a4,b4,h4))
    composite=merge_parts(g,sorted(patches,key=lambda x:x[0]))
    f0,r0=votes(g,roads,meta,tree);f1,r1=votes(composite,roads,meta,tree)
    status="all_zones_screened" if len(patches)==4 and r1==0 else "requires_review"
    features.append(feature(composite,{"direction":"Ida","kind":"composite_research_only","status":status}))
    back=next(f for f in prev if f["properties"].get("direction")=="Regreso" and f["properties"].get("kind")=="composite_research_only")
    features.append(back)
    summary={"ida_status":status,"ida_passing_zones":len(patches),"ida_reverse_votes_before":r0,"ida_reverse_votes_after":r1,"ida_forward_votes_after":f1,"ida_comparison":compare(g,composite),"zone3_attempts":attempts,"zone4_roundabout":result4,"regreso_status":back["properties"]["status"],"limitations":"Research only. The named roundabout is a documented local geometric exception, not authorization of bus routing. Source boundaries may have short joins; verify topology, archived itinerary and stop assignments before using a production feed. No other routes modified."}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    (OUT/"review.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features}))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
