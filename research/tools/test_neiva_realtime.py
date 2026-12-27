import unittest
from audit_neiva_realtime import route_number, point_count, audit


class Tests(unittest.TestCase):
    def test_route_label_not_internal_index(self):
        self.assertEqual(route_number({"nameRoute": "Ruta 949", "numRuta": [5]}), "949")
        self.assertIsNone(route_number({"nameRoute": "Route 949"}))

    def test_point_count(self):
        self.assertEqual(point_count([[-75, 2], [-75, 2, 42], None, ["x", 2], [181, 2], [1]]), 2)

    def test_duplicate_rejected(self):
        r = {"nameRoute": "Ruta 949", "numRuta": [5], "enabled": True}
        x = audit([r, r], [{"route_id": "949"}], [], [], [], [], [])
        self.assertEqual(x["crosswalk"], [])
        self.assertEqual(x["static_routes_unmatched"], ["949"])

    def test_static_mapping_not_direction_assignment(self):
        r = {"nameRoute": "Ruta 949", "numRuta": [5], "enabled": True}
        x = audit([r], [{"route_id": "949"}], [{"route_id": "949", "shape_id": "949-0"},
                  {"route_id": "949", "shape_id": "949-1"}], [], [], [], [])
        self.assertEqual(x["crosswalk"][0]["gtfs_route_id"], "949")
        self.assertEqual(x["crosswalk"][0]["candidate_shape_ids"], ["949-0", "949-1"])


if __name__ == "__main__":
    unittest.main()
