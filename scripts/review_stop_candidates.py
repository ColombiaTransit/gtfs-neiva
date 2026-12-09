"""Produce reviewable stop-to-route candidates; never assign boarding automatically."""
import csv, json, math, re, hashlib
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import Point
from shapely.ops import transform
from compare_shapes import ROOT, PIN, PROJ, fetch, line, valid

OUT=ROOT/"stop-review"
INV=Transformer.from_crs("EPSG:32618","EPSG:4326",always_xy=True).transform
def write_csv(name, rows):
    if not rows:return
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def projection(point,g):
    s=g.project(point)
    q=g.interpolate(s)
    a=g.interpolate(max(0,s-3))
    b=g.interpolate(min(g.length,s+3))
    cross=(b.x-a.x)*(point.y-q.y)-(b.y-a.y)*(point.x-q.x)
    d=point.distance(q)
    side="on_or_indeterminate" if d<1 or abs(cross)<1e-8 else ("left" if cross>0 else "right")
    return d,s,q,side

def main():
    OUT.mkdir(exist_ok=True)
    raw=(ROOT/"infobusetas-research/routes.raw.json").read_bytes()
    data=json.loads(raw)
    app={}
    for r in (data.values() if isinstance(data,dict) else data):
        if not isinstance(r,dict):continue
        m=re.fullmatch(r"Ruta\s+(\d+)",str(r.get("nameRoute","")).strip(),re.I)
        if not m or m[1] in app:raise ValueError("Invalid/duplicate route label")
        app[m[1]]=r
    with (ROOT/"research/setpmigo/maps.csv").open() as f:
        expected={r["route_id"] for r in csv.DictReader(f)}-{"stops"}
    if set(app)!=expected:raise ValueError("Route mismatch")
    sf,h=fetch("paraderos.geojson")
    stops={}
    for i,f in enumerate(sf):
        g=f.get("geometry",{})
        if g.get("type")!="Point" or not valid(g.get("coordinates")):raise ValueError("Invalid stop feature")
        key=tuple(g["coordinates"][:2])
        stops.setdefault(key,[]).append(i+1)
    routes={};sources={"paraderos.geojson":h}
    for rid in sorted(expected):
        for d,k in (("Ida","salida"),("Regreso","llegada")):
            name=f"ruta{rid}{d}.geojson";fs,h=fetch(name);sources[name]=h
            if len(fs)!=1 or fs[0]["geometry"]["type"]!="LineString":raise ValueError(name)
            g,n=line(fs[0]["geometry"]["coordinates"])
            if n:raise ValueError("Invalid MoviNeiva shape coordinates")
            a,skipped=line(app[rid][k])
            routes[rid,d]=(g,a,skipped)
    all_stops=[]; candidates=[]; outliers=[]
    for (lon,lat),indices in sorted(stops.items()):
        stop_id="movi-"+hashlib.sha256(f"{lon:.9f},{lat:.9f}".encode()).hexdigest()[:12]
        p=transform(PROJ,Point(lon,lat))
        matches=[]
        for (rid,d),(g,a,skipped) in routes.items():
            dist,s,q,side=projection(p,g)
            ad=p.distance(a)
            matches.append((dist,ad,rid,d,s,q,side,skipped))
        matches.sort(key=lambda m:(m[0],m[2],m[3]))
        nearest=matches[0]
        closest_app=min(matches,key=lambda m:m[1])
        count30=sum(m[0]<=30 for m in matches)
        count100=sum(m[0]<=100 for m in matches)
        base={"candidate_stop_id":stop_id,"lon":lon,"lat":lat,"source_feature_indices":"|".join(map(str,indices))}
        row={**base,"nearest_movi_route":nearest[2],"nearest_movi_direction":nearest[3],"nearest_movi_m":round(nearest[0],2),
             "nearest_app_route":closest_app[2],"nearest_app_direction":closest_app[3],"nearest_app_m":round(closest_app[1],2),
             "movi_direction_candidates_30m":count30,"movi_direction_candidates_100m":count100}
        all_stops.append(row)
        if nearest[0]>100 and closest_app[1]>100:outliers.append(row)
        for dist,ad,rid,d,s,q,side,skipped in matches:
            if min(dist,ad)>100:continue
            lon2,lat2=INV(q.x,q.y)
            candidates.append({**base,"route_id":rid,"direction_label":d,"movi_distance_m":round(dist,2),
                               "app_distance_m":round(ad,2),"movi_along_m":round(s,2),
                               "projection_lon":round(lon2,8),"projection_lat":round(lat2,8),
                               "side_relative_to_movi_coordinate_order":side,
                               "app_skipped_items":skipped,
                               "review_class":"both_within_30m" if max(dist,ad)<=30 else "geometry_review",
                               "boarding_status":"unverified"})
    candidates.sort(key=lambda r:(r["route_id"],r["direction_label"],r["movi_along_m"],r["candidate_stop_id"]))
    outliers.sort(key=lambda r:r["nearest_movi_m"],reverse=True)
    write_csv("stop_inventory_review.csv",all_stops)
    write_csv("route_stop_candidates.csv",candidates)
    write_csv("outliers_over_100m.csv",outliers)
    coverage=[]
    for rid,d in sorted(routes):
        rr=[r for r in candidates if r["route_id"]==rid and r["direction_label"]==d]
        strong=[r for r in rr if r["review_class"]=="both_within_30m"]
        g=routes[rid,d][0]
        ss=sorted(r["movi_along_m"] for r in strong)
        gaps=[b-a for a,b in zip([0]+ss,ss+[g.length])]
        coverage.append({"route_id":rid,"direction_label":d,"both_within_30m":len(strong),
                         "candidate_pairs_within_100m_either":len(rr),"largest_uncovered_interval_m":round(max(gaps),2),
                         "start_gap_m":round(ss[0],2) if ss else None,
                         "end_gap_m":round(g.length-ss[-1],2) if ss else None})
    write_csv("direction_coverage.csv",coverage)
    summary={"unique_points":len(stops),"source_points":len(sf),"both_networks_over_100m":len(outliers),
             "points_multiple_movi_directions_within_30m":sum(r["movi_direction_candidates_30m"]>1 for r in all_stops),
             "candidate_pairs":len(candidates),"both_within_30m_pairs":sum(r["review_class"]=="both_within_30m" for r in candidates),
             "direction_coverage":coverage,"movineiva_commit":PIN,"movineiva_sha256":sources,
             "infobusetas_sha256":hashlib.sha256(raw).hexdigest(),
             "limitations":"Research only. Distances are geometric; side and order relative to unverified source digitization; nearest projection can be ambiguous on loops. No stop names, official IDs, travel direction, boarding assignments or reuse rights verified."}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k!="movineiva_sha256"},indent=2))
if __name__=="__main__":main()
