import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from verify_reproduced_gtfs import compare

class ReproductionTests(unittest.TestCase):
    def setUp(self):
        self.tables={"agency.txt":b"agency_id\nA\n",
                     "routes.txt":b"route_id\nR\n",
                     "stops.txt":b"stop_id\nS\n",
                     "shapes.txt":b"shape_id,shape_pt_lat\nX,2.9\n",
                     "trips.txt":b"trip_id,shape_id\nT,X\n",
                     "stop_times.txt":b"trip_id,stop_sequence,stop_id,shape_dist_traveled,arrival_time\nT,1,S,1.00,00:00:00\n",
                     "frequencies.txt":b"trip_id,headway_secs\nT,600\n"}
        self.summary={k:1 for k in ("routes","shapes","stops","used_stops","unused_stops","original_stop_pattern_pairs","source_commit","shape_source_sha256","corrected_geometry_sha256")}
        self.summary["assumptions"]={"headway":10}
    def test_exact(self):
        r=compare(self.tables,self.tables,self.summary,self.summary)
        self.assertEqual(r["status"],"pass")
        self.assertTrue(r["all_csv_tables_byte_identical"])
    def test_unexpected_schedule_change(self):
        t={**self.tables,"frequencies.txt":b"trip_id,headway_secs\nT,900\n"}
        self.assertEqual(compare(self.tables,t,self.summary,self.summary)["status"],"fail")
    def test_deliberate_profile_change(self):
        t={**self.tables,"frequencies.txt":b"trip_id,headway_secs\nT,900\n"}
        s={**self.summary,"assumptions":{"headway":15}}
        self.assertEqual(compare(self.tables,t,self.summary,s)["status"],"pass")
    def test_frozen_shape_change(self):
        t={**self.tables,"shapes.txt":b"shape_id,shape_pt_lat\nX,3.0\n"}
        s={**self.summary,"assumptions":{"headway":15}}
        self.assertIn("shapes.txt",compare(self.tables,t,self.summary,s)["unexpected_differences"])
    def test_stop_pattern_change(self):
        t={**self.tables,"stop_times.txt":self.tables["stop_times.txt"].replace(b"T,1,S,",b"T,1,Q,")}
        s={**self.summary,"assumptions":{"headway":15}}
        self.assertIn("stop_pattern_sequences",compare(self.tables,t,self.summary,s)["unexpected_differences"])

if __name__=="__main__":unittest.main()
