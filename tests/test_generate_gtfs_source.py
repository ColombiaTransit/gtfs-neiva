import hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import generate_gtfs

class SourceTests(unittest.TestCase):
    def test_import_source_path(self):
        self.assertIsInstance(generate_gtfs.SOURCE,Path)
    def test_archived_shape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"movineiva").mkdir()
            name="ruta106Ida.geojson"
            payload=b'{"type":"FeatureCollection","features":[]}'
            (root/"movineiva"/name).write_bytes(payload)
            digest=hashlib.sha256(payload).hexdigest()
            (root/"baseline-summary.json").write_text(json.dumps({"shape_source_sha256":{name:digest}}))
            with patch.object(generate_gtfs,"SOURCE",root),patch.object(generate_gtfs,"fetch",side_effect=AssertionError("Unexpected network access")):
                self.assertEqual(generate_gtfs.source_shape(name),([],digest))
                (root/"movineiva"/name).write_bytes(b"corrupted")
                with self.assertRaisesRegex(ValueError,"checksum mismatch"):
                    generate_gtfs.source_shape(name)

if __name__=="__main__":unittest.main()
