"""Route 112 local corrections, retaining unaffected source geometry. Research only."""
import csv, json, math, re, unicodedata
from collections import Counter
from shapely.geometry import LineString, Point
from shapely.ops import substring
from compare_shapes import ROOT, PIN, fetch, line, compare
from audit_directions import road_index, one_way_votes, vector
from review_route112 import request, INV, read

OUT=ROOT/"local112-review"
STEP=100
def normalize(s):
    s="".join(c for c in unicodedata.normalize("NFKD",s.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+","",s)
def names(t):
    return {normalize(s) for k in ("name","alt_name","official_name") for s in t.get(k,"").split(";") if s.strip()}
def windows(samples,length):
    groups=[]
    for s in sorted(samples):
        if groups and s-groups[-1][-1]<=150:groups[-1].append(s)
        else:groups.append([s])
    out=[]
    for group in groups:
        a,b=max(0,group[0]-75),min(length,group[-1]+75)
        if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
        else:out.append([a,b])
    return out
def matching(g,s,roads,meta,tree,ways):
    p=g.interpolate(s);v=vector(g,s)
    if not v:return None
    opts=[]
    for i in tree.query(p,predicate="dwithin",distance=30):
        i=int(i);road=roads[i];wid,sign,name=meta[i];t=ways[wid]
        u=road.project(p);q=road.interpolate(u);rv=vector(road,u)
        if not rv:continue
        dot=v[0]*rv[0]+v[1]*rv[1]
        if abs(dot)<.8:continue
        restricted=any(t.get(k) in ("no","private") for k in ("bus","psv","motor_vehicle","motorcar","vehicle"))
        complex_access=any("conditional" in k or k.startswith("busway") or k.startswith("lanes:bus") or k.startswith("lanes:psv") for k in t)
        explicit=t.get("oneway:bus",t.get("oneway:psv",t.get("oneway","no")))
        legal=not restricted and not complex_access and explicit not in ("reversible","alternating") and (sign==0 or dot*sign>.8)
        opts.append((p.distance(q),wid,q,names(t),legal,name))
    if not opts:return None
    opts.sort(key=lambda x:(x[0],x[1]))
    closest=opts[0]
    same=[x for x in opts if x[4] and (bool(x[3]&closest[3]) if closest[3] else (x[1]==closest[1] or x[0]<=8))]
    return same[0] if same else None
def votes(g,roads,meta,tree):
    _,_,sv,_,_=one_way_votes(g,roads,meta,tree)
    return sv.get("forward",0),sv.get("reverse",0)
def append_coords(out,coords):
    for p in coords:
        p=tuple(p)
        if not out or p!=out[-1]:out.append(p)
def merge_parts(g,patches):
    out=[];cursor=0
    for a,b,h in patches:
        append_coords(out,substring(g,cursor,a).coords)
        append_coords(out,h.coords)
        cursor=b
    append_coords(out,substring(g,cursor,g.length).coords)
    return LineString(out)
def route_window(g,a,b,roads,meta,tree,ways):
    anchors=[(a,g.interpolate(a),None,"source_boundary",0)]
    missing=[]
    for s in range(math.ceil(a)+STEP,math.floor(b),STEP):
        hit=matching(g,s,roads,meta,tree,ways)
        if hit is None:missing.append(s);continue
        dist,wid,p,_,_,name=hit
        anchors.append((s,p,wid,name,round(dist,2)))
    anchors.append((b,g.interpolate(b),None,"source_boundary",0))
    maxgap=max(y[0]-x[0] for x,y in zip(anchors,anchors[1:]))
    if maxgap>300:return None,anchors,{"status":"anchor_gap","max_anchor_gap_m":round(maxgap,2),"missing_anchor_count":len(missing)}
    merged=[];router_distance=0
    try:
        # Keep requests small, but preserve intermediate carriageway anchors.
        for i in range(0,len(anchors)-1,7):
            block=anchors[i:i+8]
            p=request([list(INV(x[1].x,x[1].y)) for x in block])
            h,n=line(p["points"]["coordinates"])
            if n:raise RuntimeError("Invalid routed geometry")
            if Point(h.coords[0]).distance(block[0][1])>10 or Point(h.coords[-1]).distance(block[-1][1])>10:
                raise RuntimeError("Router endpoint mismatch")
            if merged and Point(merged[-1]).distance(Point(h.coords[0]))>5:
                raise RuntimeError("Adjacent router block mismatch")
            append_coords(merged,h.coords)
            router_distance+=p.get("distance",0)
    except RuntimeError as exc:
        return None,anchors,{"status":"routing_failed","error":str(exc)}
    h=LineString(merged)
    ref=substring(g,a,b);m=compare(ref,h)
    f0,r0=votes(ref,roads,meta,tree);f1,r1=votes(h,roads,meta,tree)
    metrics={"router_distance_m":round(router_distance,2),"forward_before":f0,"reverse_before":r0,"forward_after":f1,"reverse_after":r1,
             "max_anchor_gap_m":round(maxgap,2),"missing_anchor_count":len(missing),**m}
    ok=(max(m["app_to_movi_p95_m"],m["movi_to_app_p95_m"])<=30
        and max(m["app_to_movi_max_m"],m["movi_to_app_max_m"])<=80
        and abs(m["length_diff_pct"])<=15
        and max(m["start_gap_m"],m["end_gap_m"])<=10
        and r1<=max(1,r0*.1) and f1>=5)
    metrics["status"]="passes_geometry_screen" if ok else "fails_geometry_screen"
    return h,anchors,metrics
def feature(g,props):
    return {"type":"Feature","geometry":{"type":"LineString","coordinates":[list(INV(x,y)) for x,y in g.coords]},"properties":props}
def main():
    OUT.mkdir(exist_ok=True)
    osm=json.loads((ROOT/"direction-review/osm.json").read_text())
    ways={e["id"]:e.get("tags",{}) for e in osm["elements"] if e["type"]=="way"}
    roads,meta,tree=road_index(osm["elements"])
    ev=read(ROOT/"direction-review/oneway_evidence.csv")
    archived=json.loads((ROOT/"processed/route_descriptions.json").read_text())
    official=next(r for r in archived if str(r["route_id"])=="112")["directions"]
    records=[];anchorrows=[];features=[];full=[]
    for d,reverse,label in (("Ida",False,"ida"),("Regreso",True,"vuelta")):
        fs,_=fetch(f"ruta112{d}.geojson")
        g,n=line(fs[0]["geometry"]["coordinates"])
        if n:raise ValueError("Invalid source geometry")
        if reverse:g=LineString(list(g.coords)[::-1])
        bad=[g.length-float(r["along_m"]) if reverse else float(r["along_m"])
             for r in ev if r["route_id"]=="112" and r["direction_label"]==d and r["vote"]==("forward" if reverse else "reverse")]
        zones=windows(bad,g.length)
        patches=[];zone_status=[]
        for i,(a,b) in enumerate(zones,1):
            wid=f"{d}-{i}"
            h,anchors,m=route_window(g,a,b,roads,meta,tree,ways)
            row={"direction":d,"zone":wid,"from_m":round(a,2),"to_m":round(b,2),"zone_length_m":round(b-a,2),"anchor_count":len(anchors),**m}
            records.append(row);zone_status.append(m["status"])
            for s,p,way,name,shift in anchors:
                x,y=INV(p.x,p.y);anchorrows.append({"direction":d,"zone":wid,"source_along_m":round(s,2),"osm_way":way,"street":name,"shift_m":shift,"lon":x,"lat":y})
            features.append(feature(substring(g,a,b),{"direction":d,"zone":wid,"kind":"source_conflict"}))
            if h is not None:
                features.append(feature(h,{"direction":d,"zone":wid,"kind":"router_candidate","status":m["status"]}))
                if m["status"]=="passes_geometry_screen":patches.append((a,b,h))
            print(json.dumps(row),flush=True)
        composite=merge_parts(g,patches) if patches else g
        f0,r0=votes(g,roads,meta,tree);f1,r1=votes(composite,roads,meta,tree)
        status="all_zones_screened" if zones and len(patches)==len(zones) else "unresolved_zones"
        full.append({"direction":d,"status":status,"zones":len(zones),"zones_passing":len(patches),"source_forward_votes":f0,"source_reverse_votes":r0,"composite_forward_votes":f1,"composite_reverse_votes":r1,"official_street_description":official[label],**compare(g,composite)})
        features.append(feature(composite,{"direction":d,"kind":"composite_research_only","status":status}))
    for name,rows in (("zone_review.csv",records),("anchor_review.csv",anchorrows)):
        fields=list(dict.fromkeys(k for r in rows for k in r))
        with (OUT/name).open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    summary={"zones":dict(Counter(r["status"] for r in records)),"directions":full,"source_commit":PIN,"limitations":"OSM nearest same-name anchors are spatial candidates, not verified legal street transitions. Router may ignore intended carriageways. Passing screens do not confirm authorized street order, bus exceptions or boarding. Composite retains unresolved zones unchanged; joins may be up to 10m. No production shapes or stop patterns updated."}
    (OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    (OUT/"review.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features},ensure_ascii=False))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
