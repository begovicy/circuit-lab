import unittest
from circuit_lab import tolerance_corners
class ToleranceTests(unittest.TestCase):
    def test_divider(self):
        net={"components":[{"name":"V","type":"V","p":"in","n":"0","value":12},{"name":"R1","type":"R","p":"in","n":"out","value":1000},{"name":"R2","type":"R","p":"out","n":"0","value":1000}]}
        r=tolerance_corners(net,{"R1":.1,"R2":.1},"out")
        self.assertEqual(len(r["cases"]),4)
        self.assertAlmostEqual(r["nominal_v"],6)
        self.assertAlmostEqual(r["minimum_v"],5.4)
        self.assertAlmostEqual(r["maximum_v"],6.6)
        self.assertEqual(net["components"][1]["value"],1000)
        for bad in ({"V":.1},{"R1":1},{"R3":.1},{}):
            with self.assertRaises(ValueError):tolerance_corners(net,bad,"out")
