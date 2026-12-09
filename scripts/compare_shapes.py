"""Compare candidate shapes from two sources, without publishing GTFS."""
import csv, json, math, re, hashlib
from pathlib import Path
from urllib.request import urlopen
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import transform, unary_union

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"shape-review"
PIN="cb5fc5c1e3f814f49a4237ddf98b095d4d4dc0f1"
BASE=f"https://raw.githubusercontent.com/walejandrogs/movineiva/{PIN}/assets/routes/"
PROJ=Transformer.from_crs("EPSG:4326","EPSG:32618",always_xy=True).transform
LIMITS=(15,30,50,100)
def fetch(name):
    with urlopen(BASE+name,timeout=30) as r: raw=r.read(5000001)
    if len(raw)>5000000: raise ValueError("Oversized source")
    d=json.loads(raw)
    if d.get("type")!="FeatureCollection": raise ValueError(name)
    return d["features"],hashlib.sha256(raw).hexdigest()
def valid(p):
    return isinstance(p,(list,tuple)) and len(p)>=2 and all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in p[:2]) and -75.8<=p[0]<=-74.8 and 2.5<=p[1]<=3.5
def line(points):
    coords=[p[:2] for p in points if valid(p)]
    if len(coords)<2: raise ValueError("Too few valid coordinates")
    g=transform(PROJ,LineString(coords))
    if not g.length: raise ValueError("Zero-length line")
    return g,len(points)-len(coords)
def samples(g):
    n=max(1,math.ceil(g.length/20))
    return [g.interpolate(i/n,normalized=True) for i in range(n+1)]
def distances(a,b):
    v=sorted(p.distance(b) for p in samples(a))
    return {"p95_m":round(v[math.ceil(.95*len(v))-1],2),"max_m":round(v[-1],2),**{f"within_{t}m_pct":round(100*sum(x<=t for x in v)/len(v),2) for t in LIMITS}}
def compare(a,b):
    ab=distances(a,b); ba=distances(b,a)
    a0,a1,b0,b1=[Point(g.coords[i]) for g,i in ((a,0),(a,-1),(b,0),(b,-1))]
    same=[a0.distance(b0),a1.distance(b1)]
    rev=[a0.distance(b1),a1.distance(b0)]
    return {"app_km":round(a.length/1000,3),"movineiva_km":round(b.length/1000,3),
            "length_diff_pct":round(100*(b.length-a.length)/a.length,2),
            **{"app_to_movi_"+k:v for k,v in ab.items()},**{"movi_to_app_"+k:v for k,v in ba.items()},
            "start_gap_m":round(same[0],2),"end_gap_m":round(same[1],2),
            "reverse_start_gap_m":round(rev[0],2),"reverse_end_gap_m":round(rev[1],2),
            "endpoint_order_hint":"same" if sum(same)<=sum(rev) else "reversed"}
def csv_write(name,rows):
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    OUT.mkdir(exist_ok=True)
    raw=(ROOT/"infobusetas-research/routes.raw.json").read_bytes()
    data=json.loads(raw)
    apps={}
    for r in (data.values() if isinstance(data,dict) else data):
        if not isinstance(r,dict):continue
        m=re.fullmatch(r"Ruta\s+(\d+)",str(r.get("nameRoute","")).strip(),re.I)
        if not m:raise ValueError(f"Unknown route label {r.get('nameRoute')!r}")
        if m[1] in apps:raise ValueError("Duplicate route label")
        apps[m[1]]=r
    with (ROOT/"research/setpmigo/maps.csv").open() as f:
        expected={r["route_id"] for r in csv.DictReader(f)}-{"stops"}
    if set(apps)!=expected:raise ValueError(f"Route mismatch {set(apps)^expected}")
    sf,h=fetch("paraderos.geojson")
    coords={tuple(f["geometry"]["coordinates"][:2]) for f in sf if f.get("geometry",{}).get("type")=="Point" and valid(f["geometry"]["coordinates"])}
    valid_count=sum(f.get("geometry",{}).get("type")=="Point" and valid(f["geometry"]["coordinates"]) for f in sf)
    stops=[transform(PROJ,Point(p)) for p in sorted(coords)]
    if not stops:raise ValueError("No stops")
    all_a=[];all_b=[];matrix_rows=[];paired=[];hashes={"paraderos.geojson":h}
    for rid in sorted(expected):
        aa={k:line(apps[rid][k]) for k in ("salida","llegada")}
        bb={}
        for d in ("Ida","Regreso"):
            name=f"ruta{rid}{d}.geojson"; fs,h=fetch(name);hashes[name]=h
            if len(fs)!=1 or fs[0]["geometry"]["type"]!="LineString":raise ValueError(name)
            bb[d]=line(fs[0]["geometry"]["coordinates"])
        mat={(k,d):compare(a,b) for k,(a,_) in aa.items() for d,(b,_) in bb.items()}
        for (k,d),m in mat.items():matrix_rows.append({"route_id":rid,"app_direction":k,"movineiva_direction":d,**m})
        options=[(("salida","Ida"),("llegada","Regreso")),(("salida","Regreso"),("llegada","Ida"))]
        def score(opt):
            return sum(mat[k]["app_to_movi_p95_m"]+mat[k]["movi_to_app_p95_m"]+min(mat[k]["start_gap_m"]+mat[k]["end_gap_m"],mat[k]["reverse_start_gap_m"]+mat[k]["reverse_end_gap_m"]) for k in opt)
        ranked=sorted(options,key=score)
        for k,d in ranked[0]:
            a,n=aa[k];b,nn=bb[d];m=mat[k,d]
            da=[p.distance(a) for p in stops];db=[p.distance(b) for p in stops]
            rec={"route_id":rid,"app_direction":k,"movineiva_direction":d,"pairing_score_margin_m":round(score(ranked[1])-score(ranked[0]),2),"app_skipped_items":n,"movi_skipped_items":nn,**m}
            for t in LIMITS:
                rec[f"stops_near_app_{t}m"]=sum(v<=t for v in da)
                rec[f"stops_near_movi_{t}m"]=sum(v<=t for v in db)
                rec[f"stops_near_both_{t}m"]=sum(x<=t and y<=t for x,y in zip(da,db))
            rec["review_priority"]="high" if max(m["app_to_movi_p95_m"],m["movi_to_app_p95_m"])>50 or max(m["start_gap_m"],m["end_gap_m"])>100 or m["endpoint_order_hint"]=="reversed" or n or nn else "normal"
            paired.append(rec);all_a.append(a);all_b.append(b)
        print(rid,[(k,d,mat[k,d]["app_to_movi_p95_m"],mat[k,d]["movi_to_app_p95_m"]) for k,d in ranked[0]],flush=True)
    csv_write("direction_matrix.csv",matrix_rows);csv_write("shape_comparison.csv",paired)
    ua,ub=unary_union(all_a),unary_union(all_b)
    da=[p.distance(ua) for p in stops];db=[p.distance(ub) for p in stops]
    summary={"route_count":len(expected),"direction_pairs":len(paired),"source_stop_features":len(sf),"invalid_stop_features":len(sf)-valid_count,"unique_valid_stop_points":len(stops),"duplicate_valid_points":valid_count-len(stops),
             "network_stop_proximity":{str(t):{"app":sum(v<=t for v in da),"movineiva":sum(v<=t for v in db),"both":sum(x<=t and y<=t for x,y in zip(da,db))} for t in LIMITS},
             "high_priority_directions":sum(r["review_priority"]=="high" for r in paired),"movineiva_commit":PIN,"movineiva_sha256":hashes,"infobusetas_sha256":hashlib.sha256(raw).hexdigest(),
             "limitations":"20m samples, UTM 18N; gaps after skipped items may be artificial; direction pairing is candidate only; proximity does not imply boarding; sources may share provenance. Thresholds are screening choices, not acceptance criteria."}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k!="movineiva_sha256"},indent=2))
if __name__=="__main__":main()
