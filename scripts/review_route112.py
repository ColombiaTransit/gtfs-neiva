"""Research-only route 112 proposals and stop-gap triage; never change source shapes."""
import csv, json, math, os
from collections import Counter, defaultdict
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler
from pyproj import Transformer
from shapely.geometry import LineString
from shapely.ops import transform
from compare_shapes import ROOT, PROJ, PIN, fetch, line, compare

OUT=ROOT/"targeted-review"
INV=Transformer.from_crs("EPSG:32618","EPSG:4326",always_xy=True).transform
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def read(path):
    with path.open(encoding="utf-8",newline="") as f:return list(csv.DictReader(f))
def write(name,rows,fields):
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def request(points):
    base=os.environ.get("GRAPHHOPPER_URL","").strip().rstrip("/")
    if urlsplit(base).scheme!="https":raise RuntimeError("GraphHopper HTTPS endpoint not configured")
    url=base if base.endswith("/route") else base+"/route"
    headers={"Content-Type":"application/json","Accept":"application/json",
             "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}
    if not all(os.environ.get(k) for k in ("CF_ACCESS_CLIENT_ID","CF_ACCESS_CLIENT_SECRET")):
        raise RuntimeError("Cloudflare Access service-token credentials are not both configured")
    for k in ("CF_ACCESS_CLIENT_ID","CF_ACCESS_CLIENT_SECRET"):
        if os.environ.get(k):headers[k.replace("_","-")]=os.environ[k]
    payload={"profile":"bus","points":points,"points_encoded":False,"instructions":False,"calc_points":True}
    try:
        req=Request(url,data=json.dumps(payload).encode(),headers=headers,method="POST")
        with build_opener(NoRedirect()).open(req,timeout=240) as r:data=json.load(r)
        p=data["paths"][0]
        if len(p["points"]["coordinates"])<2:raise ValueError("Empty route")
        return p
    except HTTPError as exc:
        # Do not log request headers, response body, redirect URL or credentials.
        cf=bool(exc.headers.get("CF-Ray"))
        challenge=exc.headers.get("cf-mitigated","").lower()=="challenge"
        content_type=exc.headers.get("Content-Type","").split(";")[0]
        content_type=content_type if content_type in ("text/html","application/json","text/plain") else "other"
        raise RuntimeError(f"GraphHopper HTTP {exc.code}; Cloudflare edge={cf}; challenge={challenge}; content_type={content_type}") from None
    except Exception as exc:
        raise RuntimeError(f"GraphHopper request failed: {type(exc).__name__}") from None
def main():
    OUT.mkdir(exist_ok=True)
    rr=read(ROOT/"direction-review/provisional_stop_patterns.csv")
    comparison=read(ROOT/"shape-review/shape_comparison.csv")
    lengths={(r["route_id"],r["movineiva_direction"]):float(r["movineiva_km"])*1000 for r in comparison}
    by=defaultdict(list)
    for r in rr:by[r["route_id"],r["direction_label"]].append(r)
    gaprows=[]
    for (rid,d),rs in sorted(by.items()):
        if rid=="112":continue
        selected=sorted(float(r["travel_along_m"]) for r in rs if r["candidate_class"].startswith("right_side"))
        for a,b in zip([0]+selected,selected+[lengths[rid,d]]):
            if b-a<1000:continue
            cnt=Counter(r["candidate_class"] for r in rs if r["travel_along_m"] and a+1<float(r["travel_along_m"])<b-1)
            side=cnt["left_side_review"]+cnt["side_indeterminate"]
            classification="side_review" if side else ("distance_review" if cnt else "no_interior_candidate")
            gaprows.append({"route_id":rid,"direction_label":d,"from_m":round(a,2),"to_m":round(b,2),"gap_m":round(b-a,2),"classification":classification,"left_candidates":cnt["left_side_review"],"indeterminate_candidates":cnt["side_indeterminate"],"distance_candidates":cnt["distance_review"]})
    write("gap_triage.csv",gaprows,["route_id","direction_label","from_m","to_m","gap_m","classification","left_candidates","indeterminate_candidates","distance_candidates"])
    selected=[r for r in rr if r["route_id"]!="112" and r["candidate_class"].startswith("right_side")]
    print("Gap triage",dict(Counter(r["classification"] for r in gaprows)),flush=True)
    print("Provisional non-112 pairs",len(selected),"distinct stops",len({r["candidate_stop_id"] for r in selected}),flush=True)
    evidence=read(ROOT/"direction-review/oneway_evidence.csv")
    results=[]; features=[]
    for d,reverse in (("Ida",False),("Regreso",True)):
        fs,_=fetch(f"ruta112{d}.geojson")
        if len(fs)!=1 or fs[0]["geometry"]["type"]!="LineString":raise ValueError("Invalid source geometry")
        g,n=line(fs[0]["geometry"]["coordinates"])
        if n:raise ValueError("Skipped source points")
        if reverse:g=LineString(list(g.coords)[::-1])
        bad=[]
        for r in evidence:
            if r["route_id"]!="112" or r["direction_label"]!=d:continue
            # Wrong-way votes relative to official endpoint order, not original digitization.
            if r["vote"]==("forward" if reverse else "reverse"):
                s=float(r["along_m"]);bad.append(g.length-s if reverse else s)
        for spacing in (700,1400):
            chain=[0]+[s for s in range(spacing,int(g.length),spacing) if all(abs(s-x)>100 for x in bad)]+[g.length]
            # Avoid forcing via-points onto a known conflicting carriageway.
            points=[list(INV(p.x,p.y)) for p in (g.interpolate(s) for s in chain)]
            name=f"112-{d}-{spacing}m"
            try:
                p=request(points);h,_=line(p["points"]["coordinates"])
                m=compare(g,h)
                results.append({"proposal":name,"status":"candidate_review_only","anchor_count":len(points),"source_wrong_way_samples":len(bad),"router_distance_m":p.get("distance"),"router_time_ms":p.get("time"),**m})
                features.append({"type":"Feature","geometry":p["points"],"properties":{"proposal":name,"status":"candidate_review_only","source_commit":PIN}})
            except RuntimeError as exc:
                results.append({"proposal":name,"status":"failed","error":str(exc),"anchor_count":len(points)})
            print(json.dumps(results[-1],ensure_ascii=False),flush=True)
    summary={"gap_classes":dict(Counter(r["classification"] for r in gaprows)),"provisional_non112_pairs":len(selected),"provisional_non112_stops":len({r["candidate_stop_id"] for r in selected}),"proposals":results,"limitations":"GraphHopper proposals only, not authorized itineraries. Coarse anchor routing may skip official streets. Endpoint order follows archived descriptions. Compare named street sequence, road direction, terminal gaps and stop coverage before selection. No automatic GTFS or source modification."}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    (OUT/"route112_proposals.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features}))
    if not features:raise RuntimeError("No GraphHopper proposals received")
if __name__=="__main__":main()
