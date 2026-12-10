"""Retry only the two unresolved 112 zones. Preserve previous passing patches."""
import csv,json,math
from collections import Counter
from shapely.geometry import LineString,Point
from shapely.ops import substring
from compare_shapes import ROOT,PIN,fetch,line,compare
from review_local112 import matching,merge_parts,feature,votes,append_coords
from audit_directions import road_index
from review_route112 import request,INV,read

OUT=ROOT/"local112-retry"
def retry(g,a,b,roads,meta,tree,ways,step,blocksize):
    anchors=[(a,g.interpolate(a),None,"source_boundary",0)]
    for s in range(math.ceil(a)+step,math.floor(b),step):
        hit=matching(g,s,roads,meta,tree,ways)
        if hit:
            dist,wid,p,_,_,name=hit
            anchors.append((s,p,wid,name,round(dist,2)))
    anchors.append((b,g.interpolate(b),None,"source_boundary",0))
    maxgap=max(y[0]-x[0] for x,y in zip(anchors,anchors[1:]))
    base={"step_m":step,"blocksize":blocksize,"anchors":len(anchors),"max_anchor_gap_m":round(maxgap,2)}
    if maxgap>300:return None,{**base,"status":"anchor_gap"}
    merged=[];distance=0
    try:
        for i in range(0,len(anchors)-1,blocksize-1):
            block=anchors[i:i+blocksize]
            p=request([list(INV(x[1].x,x[1].y)) for x in block])
            h,n=line(p["points"]["coordinates"])
            if n:raise RuntimeError("Invalid routed geometry")
            start=Point(h.coords[0]).distance(block[0][1])
            end=Point(h.coords[-1]).distance(block[-1][1])
            join=Point(merged[-1]).distance(Point(h.coords[0])) if merged else 0
            if max(start,end)>10 or join>5:
                return None,{**base,"status":"routing_failed","block_from_m":block[0][0],"block_to_m":block[-1][0],"start_snap_m":round(start,2),"end_snap_m":round(end,2),"join_gap_m":round(join,2)}
            append_coords(merged,h.coords)
            distance+=p.get("distance",0)
    except RuntimeError as exc:
        return None,{**base,"status":"routing_failed","error":str(exc)}
    h=LineString(merged);ref=substring(g,a,b);m=compare(ref,h)
    f0,r0=votes(ref,roads,meta,tree);f1,r1=votes(h,roads,meta,tree)
    ok=(max(m["app_to_movi_p95_m"],m["movi_to_app_p95_m"])<=30
        and max(m["app_to_movi_max_m"],m["movi_to_app_max_m"])<=80
        and abs(m["length_diff_pct"])<=15
        and max(m["start_gap_m"],m["end_gap_m"])<=10
        and r1<=max(1,r0*.1) and f1>=5)
    return h,{**base,"status":"passes_geometry_screen" if ok else "fails_geometry_screen","router_distance_m":round(distance,2),"forward_before":f0,"reverse_before":r0,"forward_after":f1,"reverse_after":r1,**m}
def main():
    OUT.mkdir(exist_ok=True)
    osm=json.loads((ROOT/"direction-review/osm.json").read_text())
    ways={e["id"]:e.get("tags",{}) for e in osm["elements"] if e["type"]=="way"}
    roads,meta,tree=road_index(osm["elements"])
    previous=json.loads((ROOT/"local112-review/review.geojson").read_text())
    zones=read(ROOT/"local112-review/zone_review.csv")
    if len(zones)!=5 or {r["zone"] for r in zones if r["status"]!="passes_geometry_screen"}!={"Ida-3","Ida-4"}:
        raise ValueError("Unexpected prior results")
    prior={f["properties"]["zone"]:f for f in previous["features"] if f["properties"].get("kind")=="router_candidate" and f["properties"].get("status")=="passes_geometry_screen"}
    rows=[];features=[];summary=[]
    for d,reverse in (("Ida",False),("Regreso",True)):
        fs,_=fetch(f"ruta112{d}.geojson")
        g,n=line(fs[0]["geometry"]["coordinates"])
        if n:raise ValueError("Invalid source geometry")
        if reverse:g=LineString(list(g.coords)[::-1])
        patches=[];total=0
        for z in [r for r in zones if r["direction"]==d]:
            total+=1
            a,b=float(z["from_m"]),float(z["to_m"])
            zone=z["zone"]
            features.append(feature(substring(g,a,b),{"direction":d,"zone":zone,"kind":"source_conflict"}))
            if zone in prior:
                h,n=line(prior[zone]["geometry"]["coordinates"])
                if n:raise ValueError("Invalid prior patch")
                patches.append((a,b,h));features.append(prior[zone])
                continue
            for step,block in ((50,5),(50,8),(25,5)):
                h,m=retry(g,a,b,roads,meta,tree,ways,step,block)
                row={"direction":d,"zone":zone,**m}
                rows.append(row);print(json.dumps(row),flush=True)
                if h is not None:
                    features.append(feature(h,{"direction":d,"zone":zone,"kind":"retry_candidate","step_m":step,"blocksize":block,"status":m["status"]}))
                if m["status"]=="passes_geometry_screen":
                    patches.append((a,b,h));break
        composite=merge_parts(g,patches) if patches else g
        f0,r0=votes(g,roads,meta,tree);f1,r1=votes(composite,roads,meta,tree)
        status="all_zones_screened" if len(patches)==total else "unresolved_zones"
        summary.append({"direction":d,"status":status,"zones":total,"zones_passing":len(patches),"reverse_votes_before":r0,"reverse_votes_after":r1,"forward_votes_after":f1,**compare(g,composite)})
        features.append(feature(composite,{"direction":d,"kind":"composite_research_only","status":status}))
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/"retry_review.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    result={"directions":summary,"attempts":rows,"source_commit":PIN,"limitations":"Previously passing zones retained from prior artifact; retry only failed zones. Same geometry thresholds, no road-name order or stop assignment confirmation. Unresolved segments remain original; no production GTFS changes."}
    (OUT/"summary.json").write_text(json.dumps(result,indent=2))
    (OUT/"review.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features}))
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
