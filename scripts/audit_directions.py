"""Audit shape orientation using OSM one-way evidence and prepare provisional stop sequences."""
import csv, json, math, os, re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from shapely.geometry import LineString, Point
from shapely.ops import transform
from shapely.strtree import STRtree
from pyproj import Transformer
from compare_shapes import ROOT, PIN, PROJ, fetch, line

OUT=ROOT/"direction-review"
BBOX="2.84,-75.34,3.06,-75.17"
INV=Transformer.from_crs("EPSG:32618","EPSG:4326",always_xy=True).transform
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def query_osm():
    base=os.environ.get("API_OVERPASS","").strip().rstrip("/")
    if not base or urlsplit(base).scheme!="https":
        raise RuntimeError("API_OVERPASS HTTPS endpoint not configured")
    url=base if base.endswith("/interpreter") else base+"/interpreter"
    query=f"""[out:json][timeout:180];
(
 way["highway"]({BBOX});
 nwr["highway"="bus_stop"]({BBOX});
 nwr["public_transport"~"^(platform|stop_position)$"]({BBOX});
 nwr["amenity"="bus_station"]({BBOX});
 rel["public_transport"="stop_area"]({BBOX});
 rel["type"="route"]["route"="bus"]({BBOX});
);
out geom;"""
    (OUT/"query.overpass").write_text(query)
    headers={"Accept":"application/json","Content-Type":"application/x-www-form-urlencoded","User-Agent":"ColombiaTransit-Neiva-Research/1.0"}
    for key in ("CF_ACCESS_CLIENT_ID","CF_ACCESS_CLIENT_SECRET"):
        if os.environ.get(key): headers[key.replace("_","-")]=os.environ[key]
    try:
        req=Request(url,data=urlencode({"data":query}).encode(),headers=headers,method="POST")
        with build_opener(NoRedirect()).open(req,timeout=240) as r:
            raw=r.read(100_000_001)
        if len(raw)>100_000_000:raise ValueError("OSM response exceeds limit")
        data=json.loads(raw)
        if data.get("remark") or not isinstance(data.get("elements"),list) or not data["elements"]:
            raise ValueError("Incomplete OSM response")
    except Exception as exc:
        raise RuntimeError(f"Overpass request failed: {type(exc).__name__} HTTP {getattr(exc,'code','n/a')}") from None
    (OUT/"osm.json").write_bytes(raw)
    return data

def write(name,rows,fields=None):
    if fields is None:
        if not rows:return
        fields=list(rows[0])
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def coords(el):
    return [(v["lon"],v["lat"]) for v in el.get("geometry",[]) if v and "lon" in v and "lat" in v]
def road_index(elements):
    gs=[];meta=[]
    exclude={"footway","path","cycleway","steps","pedestrian","bridleway","construction","proposed","corridor","platform"}
    for e in elements:
        t=e.get("tags",{})
        if e["type"]!="way" or "highway" not in t or t["highway"] in exclude:continue
        if t.get("access") in ("no","private") and t.get("bus") not in ("yes","designated","permissive"):continue
        p=coords(e)
        if len(p)<2:continue
        g=transform(PROJ,LineString(p))
        if g.length<2:continue
        one=t.get("oneway:bus",t.get("oneway:psv",t.get("oneway")))
        if one is None and (t.get("junction")=="roundabout" or t.get("highway")=="motorway"):one="yes"
        sign=1 if one in ("yes","1","true") else -1 if one=="-1" else 0
        # Contraflow, conditional and reversible lanes require manual review.
        if any("conditional" in k or k.startswith("busway") or k.startswith("lanes:bus") or k.startswith("lanes:psv") for k in t):
            sign=0
        gs.append(g);meta.append((e["id"],sign,t.get("name","")))
    if not gs:raise ValueError("No roads")
    return gs,meta,STRtree(gs)

def vector(g,s,delta=4):
    a=g.interpolate(max(0,s-delta));b=g.interpolate(min(g.length,s+delta))
    x,y=b.x-a.x,b.y-a.y
    h=math.hypot(x,y)
    return (x/h,y/h) if h>0.1 else None
def one_way_votes(g,roads,meta,tree):
    votes=[];counts=Counter()
    for s in range(20,int(g.length)-20,25):
        p=g.interpolate(s);v=vector(g,s)
        if not v:continue
        choices=[]
        for i in tree.query(p,predicate="dwithin",distance=12):
            i=int(i);road=roads[i];dist=p.distance(road)
            rv=vector(road,road.project(p))
            if not rv:continue
            dot=v[0]*rv[0]+v[1]*rv[1]
            if abs(dot)<.85:continue
            wid,sign,name=meta[i]
            direction=0 if not sign else (1 if dot*sign>0 else -1)
            choices.append((dist,wid,direction,name))
        if not choices:counts["no_match"]+=1;continue
        choices.sort()
        best=choices[0]
        if best[0]>8 or not best[2]:counts["not_oneway"]+=1;continue
        # Competing parallel or two-way roads within 4m of best are ambiguous.
        if any(c[0]<=best[0]+4 and c[2]!=best[2] for c in choices[1:]):
            counts["ambiguous"]+=1;continue
        votes.append({"along_m":s,"osm_way":best[1],"vote":"forward" if best[2]>0 else "reverse","distance_m":round(best[0],2)})
    byway=defaultdict(Counter)
    for x in votes:byway[x["osm_way"]][x["vote"]]+=1
    w=Counter()
    for v in byway.values():
        n=sum(v.values())
        if n>=2 and max(v.values())/n>=.8:w[v.most_common(1)[0][0]]+=1
    n=sum(w.values())
    sv=Counter(x["vote"] for x in votes)
    winner=w.most_common(1)[0][0] if n else ""
    orient=winner if n>=5 and w[winner]/n>=.8 and sum(sv.values())>=15 and sv[winner]/sum(sv.values())>=.8 else "unresolved"
    return orient,dict(w),dict(sv),counts,votes

def main():
    OUT.mkdir(exist_ok=True)
    osm=query_osm();elements=osm["elements"]
    roads,meta,tree=road_index(elements)
    with (ROOT/"research/setpmigo/maps.csv").open() as f:
        expected=sorted({r["route_id"] for r in csv.DictReader(f)}-{"stops"})
    with (ROOT/"stop-review/route_stop_candidates.csv").open() as f:
        rows=list(csv.DictReader(f))
    with (ROOT/"stop-review/stop_inventory_review.csv").open() as f:
        stoprows=list(csv.DictReader(f))
    osm_stops=[]
    for e in elements:
        t=e.get("tags",{})
        if e["type"]!="node" or not ("lat" in e and "lon" in e):continue
        if t.get("highway")!="bus_stop" and t.get("public_transport") not in ("platform","stop_position") and t.get("amenity")!="bus_station":continue
        osm_stops.append((e,transform(PROJ,Point(e["lon"],e["lat"]))))
    stop_tree=STRtree([p for _,p in osm_stops]) if osm_stops else None
    osm_matches=[]
    for r in stoprows:
        p=transform(PROJ,Point(float(r["lon"]),float(r["lat"])))
        hits=sorted((p.distance(osm_stops[int(i)][1]),int(i)) for i in stop_tree.query(p,predicate="dwithin",distance=50)) if stop_tree is not None else []
        for dist,i in hits:
            e=osm_stops[i][0];t=e["tags"]
            osm_matches.append({"candidate_stop_id":r["candidate_stop_id"],"osm_node_id":e["id"],"distance_m":round(dist,2),"name":t.get("name",""),"ref":t.get("ref",""),"highway":t.get("highway",""),"public_transport":t.get("public_transport","")})
    write("osm_stop_matches.csv",osm_matches,["candidate_stop_id","osm_node_id","distance_m","name","ref","highway","public_transport"])
    orientations=[];votes=[];candidates=[];coverage=[];gaps=[]
    for rid in expected:
        for d in ("Ida","Regreso"):
            fs,_=fetch(f"ruta{rid}{d}.geojson")
            if len(fs)!=1 or fs[0]["geometry"]["type"]!="LineString":raise ValueError("Unexpected geometry")
            g,n=line(fs[0]["geometry"]["coordinates"])
            if n:raise ValueError("Invalid source geometry")
            orient,w,sv,counts,v=one_way_votes(g,roads,meta,tree)
            props=fs[0].get("properties",{})
            first,last=[INV(*g.coords[i]) for i in (0,-1)]
            orientations.append({"route_id":rid,"direction_label":d,"orientation_hint":orient,"forward_ways":w.get("forward",0),"reverse_ways":w.get("reverse",0),"forward_samples":sv.get("forward",0),"reverse_samples":sv.get("reverse",0),"source_start_lon":first[0],"source_start_lat":first[1],"source_end_lon":last[0],"source_end_lat":last[1],"source_description":props.get("description",""),"status":"candidate_requires_itinerary_review"})
            votes.extend({"route_id":rid,"direction_label":d,**x} for x in v)
            rr=[r for r in rows if r["route_id"]==rid and r["direction_label"]==d]
            selected=[]
            for r in rr:
                side=r["side_relative_to_movi_coordinate_order"]
                s=float(r["movi_along_m"])
                if orient=="reverse":
                    s=g.length-s
                    side={"left":"right","right":"left"}.get(side,side)
                dist=float(r["movi_distance_m"]);ad=float(r["app_distance_m"])
                if orient=="unresolved":cls="orientation_unresolved"
                elif max(dist,ad)<=15 and side=="right":cls="right_side_candidate"
                elif max(dist,ad)<=30 and side=="right":cls="right_side_review"
                elif max(dist,ad)<=30 and side=="left":cls="left_side_review"
                elif max(dist,ad)<=30:cls="side_indeterminate"
                else:cls="distance_review"
                result={**r,"orientation_hint":orient,"travel_side_hint":side if orient!="unresolved" else "unknown","travel_along_m":round(s,2) if orient!="unresolved" else "", "candidate_class":cls}
                candidates.append(result)
                if cls in ("right_side_candidate","right_side_review"):selected.append((s,result))
            selected.sort(key=lambda x:x[0])
            for seq,(_,r) in enumerate(selected,1):r["provisional_sequence"]=seq
            # Only compute provisional right-side gaps for resolved orientations.
            largest=None
            if orient!="unresolved":
                vals=[0]+[s for s,_ in selected]+[g.length]
                intervals=[(a,b) for a,b in zip(vals,vals[1:])]
                largest=round(max(b-a for a,b in intervals),2)
                for a,b in intervals:
                    if b-a<1000:continue
                    a0,b0=(g.length-a,g.length-b) if orient=="reverse" else (a,b)
                    p,q=g.interpolate(a0),g.interpolate(b0)
                    x,y=INV(p.x,p.y);xx,yy=INV(q.x,q.y)
                    gaps.append({"route_id":rid,"direction_label":d,"gap_m":round(b-a,2),"start_lon":x,"start_lat":y,"end_lon":xx,"end_lat":yy,"status":"review_not_missing_stop_proof"})
            coverage.append({"route_id":rid,"direction_label":d,"orientation_hint":orient,"right_side_candidates":len(selected),"largest_provisional_gap_m":largest})
            print(rid,d,orient,w,sv,len(selected),flush=True)
    for r in candidates:r.setdefault("provisional_sequence","")
    write("orientation_review.csv",orientations)
    write("oneway_evidence.csv",votes,["route_id","direction_label","along_m","osm_way","vote","distance_m"])
    write("provisional_stop_patterns.csv",candidates)
    write("coverage.csv",coverage)
    write("gaps_over_1km.csv",gaps,["route_id","direction_label","gap_m","start_lon","start_lat","end_lon","end_lat","status"])
    summary={"osm_roads":len(roads),"osm_stop_nodes":len(osm_stops),"osm_stop_matches_50m":len({r["candidate_stop_id"] for r in osm_matches}),"osm_stop_matches_15m":len({r["candidate_stop_id"] for r in osm_matches if r["distance_m"]<=15}),"orientation_hints":dict(Counter(r["orientation_hint"] for r in orientations)),"candidate_classes":dict(Counter(r["candidate_class"] for r in candidates)),"gaps_over_1km":len(gaps),"osm_timestamp":osm.get("osm3s",{}).get("timestamp_osm_base"),"source":"OpenStreetMap contributors (ODbL); MoviNeiva pinned "+PIN,"limits":"One-way evidence is a heuristic, not verified legal bus direction. OSM node-only stop comparison; way platforms excluded. Side is relative to geometry and not confirmed curb or boarding side. No stop deletions, name assignment or GTFS generation. Confirm official itineraries, repeated passes, stop permissions and source rights."}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
