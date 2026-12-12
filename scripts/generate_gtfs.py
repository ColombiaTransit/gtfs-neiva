"""Build the estimated Neiva GTFS for editor review, not public distribution."""
import csv, json, math, hashlib, zipfile, os
from collections import defaultdict
from datetime import date
from pathlib import Path
import holidays
from shapely.geometry import LineString
from compare_shapes import ROOT, PIN, fetch, line
from review_route112 import INV, read

OUT=ROOT/"build"
SOURCE=Path(os.environ.get("NEIVA_SOURCE_DIR",str(ROOT)))

def source_shape(name):
    if SOURCE==ROOT:
        return fetch(name)
    raw=(SOURCE/"movineiva"/name).read_bytes()
    summary=json.loads((SOURCE/"baseline-summary.json").read_text())
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=summary["shape_source_sha256"][name]:raise ValueError(f"Archived source checksum mismatch: {name}")
    data=json.loads(raw)
    if data.get("type")!="FeatureCollection":raise ValueError(name)
    return data["features"],digest
def timecode(s):
    s=int(s)
    return f"{s//3600:02d}:{s//60%60:02d}:{s%60:02d}"
def parse_time(t):
    h,m=map(int,t.split(":"));return h*3600+m*60
def datecode(d):return d.replace("-","")
def write_csv(path,rows):
    if not rows:raise ValueError(f"No records: {path}")
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    OUT.mkdir(exist_ok=True)
    folder=OUT/"gtfs";folder.mkdir(exist_ok=True)
    cfg=json.loads((ROOT/"data/service-profile.json").read_text())
    start=date.fromisoformat(cfg["calendar_start"]);end=date.fromisoformat(cfg["calendar_end"])
    profiles=cfg["service_profiles"];speed=cfg["commercial_speed_kmh"]/3.6
    if speed<=0 or end<start:raise ValueError("Invalid service parameters")
    patterns=defaultdict(list)
    for r in read(SOURCE/"patterns-review/provisional_stop_patterns.csv"):
        patterns[r["route_id"],r["direction_label"]].append(r)
    routes=sorted({r for r,d in patterns},key=int)
    if len(routes)!=17 or len(patterns)!=34 or sum(map(len,patterns.values()))!=1479:raise ValueError("Unexpected pattern snapshot")
    inventory=read(SOURCE/"stop-review/stop_inventory_review.csv")
    stops={r["candidate_stop_id"]:r for r in inventory}
    used={r["candidate_stop_id"] for rs in patterns.values() for r in rs}
    if len(stops)!=578 or len(used)!=492 or not used<=stops.keys():raise ValueError("Unexpected stop snapshot")
    decision=json.loads((SOURCE/"local112-final-review/summary.json").read_text())
    if decision["ida_status"]!="all_zones_screened" or decision["ida_reverse_votes_after"]!=0 or decision["regreso_status"]!="all_zones_screened":raise ValueError("Unaccepted 112 geometry")
    geompath=SOURCE/"local112-final-review/review.geojson"
    corrected={f["properties"]["direction"]:f["geometry"]["coordinates"] for f in json.loads(geompath.read_text())["features"] if f["properties"].get("kind")=="composite_research_only"}
    if set(corrected)!={"Ida","Regreso"}:raise ValueError("Missing corrected geometry")
    agency=[{"agency_id":"MIGO","agency_name":"MIGO - SETP Neiva (borrador)","agency_url":"https://www.setpneiva.gov.co/","agency_timezone":cfg["timezone"],"agency_lang":"es"}]
    stop_rows=[]
    for sid,r in sorted(stops.items()):
        index=int(r["source_feature_indices"].split("|")[0])
        stop_rows.append({"stop_id":sid,"stop_name":f"Paradero provisional {index:03d}","stop_lat":r["lat"],"stop_lon":r["lon"],"location_type":0})
    route_rows=[{"route_id":rid,"agency_id":"MIGO","route_short_name":rid,"route_long_name":"","route_type":3,"route_desc":"Borrador para revisión; horario y paraderos estimados."} for rid in routes]
    days=["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]
    calendar=[];exceptions=[]
    for service,p in profiles.items():
        calendar.append({"service_id":service,**dict(zip(days,p["days"])),"start_date":datecode(cfg["calendar_start"]),"end_date":datecode(cfg["calendar_end"])})
        last_end=None
        for a,b,h in p["bands"]:
            aa,bb=parse_time(a),parse_time(b)
            if aa>=bb or h<=0 or (last_end is not None and aa<last_end):raise ValueError("Invalid frequency band")
            last_end=bb
    co=holidays.country_holidays(cfg["calendar_holidays"],years=range(start.year,end.year+1))
    holiday_report=[]
    for day in sorted(co):
        if not start<=day<=end:continue
        holiday_report.append({"date":day.isoformat(),"name":co[day]})
        if day.weekday()==6:continue
        normal="saturday" if day.weekday()==5 else "weekday"
        exceptions.extend([{"service_id":normal,"date":day.strftime("%Y%m%d"),"exception_type":2},{"service_id":"sunday_holiday","date":day.strftime("%Y%m%d"),"exception_type":1}])
    shapes=[];trips=[];times=[];freq=[];qa=[];hashes={}
    for (rid,d),rs in sorted(patterns.items(),key=lambda x:(int(x[0][0]),x[0][1])):
        rs.sort(key=lambda r:int(r["provisional_sequence"]))
        if len(rs)<2 or [int(r["provisional_sequence"]) for r in rs]!=list(range(1,len(rs)+1)):raise ValueError("Invalid stop order")
        hints={r["orientation_hint"] for r in rs}
        if len(hints)!=1:raise ValueError("Mixed orientation")
        hint=next(iter(hints))
        if rid=="112":
            if hint!="accepted_composite":raise ValueError("Wrong 112 orientation")
            g,n=line(corrected[d])
        else:
            name=f"ruta{rid}{d}.geojson";fs,h=source_shape(name);hashes[name]=h
            if len(fs)!=1 or fs[0]["geometry"]["type"]!="LineString":raise ValueError("Unexpected geometry")
            g,n=line(fs[0]["geometry"]["coordinates"])
            if hint=="reverse":g=LineString(list(g.coords)[::-1])
            elif hint!="forward":raise ValueError("Unresolved direction")
        if n:raise ValueError("Invalid source geometry")
        direction=0 if d=="Ida" else 1;shape_id=f"{rid}-{direction}"
        distance=0.;last=None;seq=0
        for x,y in g.coords:
            if last is not None:
                step=math.hypot(x-last[0],y-last[1])
                if step<.01:continue
                distance+=step
            last=(x,y);seq+=1
            lon,lat=INV(x,y)
            shapes.append({"shape_id":shape_id,"shape_pt_lat":f"{lat:.9f}","shape_pt_lon":f"{lon:.9f}","shape_pt_sequence":seq,"shape_dist_traveled":f"{distance:.3f}"})
        chain=[float(r["travel_along_m"]) for r in rs]
        if chain[0]<0 or chain[-1]>distance+.1 or any(a>=b for a,b in zip(chain,chain[1:])):raise ValueError(f"Invalid chainage {shape_id}")
        offsets=[]
        for s in chain:
            t=round((s-chain[0])/speed)
            offsets.append(max(t,offsets[-1]+1) if offsets else 0)
        qa.append({"route_id":rid,"direction":d,"orientation":hint,"stops":len(rs),"shape_m":round(distance,2),"first_stop_offset_m":round(chain[0],2),"last_stop_gap_m":round(distance-chain[-1],2),"estimated_trip_minutes":round(offsets[-1]/60,2)})
        for service,p in profiles.items():
            tid=f"{shape_id}-{service}"
            trips.append({"route_id":rid,"service_id":service,"trip_id":tid,"direction_id":direction,"shape_id":shape_id})
            for i,(r,s,t) in enumerate(zip(rs,chain,offsets),1):
                times.append({"trip_id":tid,"arrival_time":timecode(t),"departure_time":timecode(t),"stop_id":r["candidate_stop_id"],"stop_sequence":i,"shape_dist_traveled":f"{s:.2f}","timepoint":0})
            for a,b,h in p["bands"]:
                freq.append({"trip_id":tid,"start_time":timecode(parse_time(a)),"end_time":timecode(parse_time(b)),"headway_secs":h*60,"exact_times":0})
    info=[{"feed_publisher_name":"ColombiaTransit - borrador","feed_publisher_url":"https://github.com/ColombiaTransit/gtfs-neiva","feed_lang":"es","feed_start_date":datecode(cfg["calendar_start"]),"feed_end_date":datecode(cfg["calendar_end"]),"feed_version":"editor-draft-20261210"}]
    tables={"agency.txt":agency,"stops.txt":stop_rows,"routes.txt":route_rows,"calendar.txt":calendar,"calendar_dates.txt":exceptions,"trips.txt":trips,"stop_times.txt":times,"frequencies.txt":freq,"shapes.txt":shapes,"feed_info.txt":info}
    if len(trips)!=102 or len(times)!=4437 or len(freq)!=238:raise ValueError("Unexpected generated counts")
    for name,rows in tables.items():write_csv(folder/name,rows)
    with zipfile.ZipFile(OUT/"gtfs-neiva-editor-draft.zip","w",zipfile.ZIP_DEFLATED) as z:
        for name in sorted(tables):z.write(folder/name,name)
    write_csv(OUT/"pattern-timing-review.csv",qa)
    write_csv(OUT/"colombian-holidays.csv",holiday_report)
    summary={"status":cfg["status"],"routes":len(routes),"shapes":len(patterns),"stops":len(stops),"used_stops":len(used),"unused_stops":len(stops)-len(used),"original_stop_pattern_pairs":1479,"table_counts":{k:len(v) for k,v in tables.items()},"holiday_count":len(holiday_report),"holiday_library_version":holidays.__version__,"source_commit":PIN,"source_snapshot":"source-editor-20261210" if SOURCE!=ROOT else "legacy_artifacts","shape_source_sha256":hashes,"corrected_geometry_sha256":hashlib.sha256(geompath.read_bytes()).hexdigest(),"assumptions":cfg,"limitations":"Editor test only. Source reuse confirmed by maintainer; official names, agency/operator assignments and actual service are unverified. All stops preserved; no new stop assignments or geometry changes. Distances in meters; estimated frequency departures refer to first mapped stop. No production release."}
    (OUT/"build-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k not in ("shape_source_sha256","assumptions")},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
