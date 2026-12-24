import random
import unittest
from circuit_lab import analyze,sweep

def component(name,t,p,n,value):
    return {"name":name,"type":t,"p":p,"n":n,"value":value}

def network(*components):return {"components":list(components)}

class CircuitTests(unittest.TestCase):
    def test_divider(self):
        r=analyze(network(component("V1","V","in","0",12),component("R1","R","in","out",1000),component("R2","R","out","0",2000)))
        self.assertAlmostEqual(r["node_voltage_v"]["out"],8)
        self.assertAlmostEqual(r["components"][0]["current_a"],-.004)
        self.assertAlmostEqual(r["checks"]["net_power_w"],0)
    def test_current_source(self):
        r=analyze(network(component("I1","I","0","a",.002),component("R1","R","a","0",1500)))
        self.assertAlmostEqual(r["node_voltage_v"]["a"],3)
    def test_floating_voltage_source(self):
        r=analyze(network(component("V1","V","a","b",6),component("R1","R","a","0",1000),component("R2","R","b","0",2000)))
        self.assertAlmostEqual(r["node_voltage_v"]["a"],2)
        self.assertAlmostEqual(r["node_voltage_v"]["b"],-4)
    def test_negative_source(self):
        r=analyze(network(component("V","V","a","0",-3),component("R","R","a","0",100)))
        self.assertAlmostEqual(r["components"][1]["current_a"],-.03)
    def test_parallel_resistors(self):
        r=analyze(network(component("V","V","a","0",10),component("R1","R","a","0",100),component("R2","R","a","0",200)))
        self.assertAlmostEqual(r["components"][0]["current_a"],-.15)
    def test_random_dividers_against_formula(self):
        rng=random.Random(817)
        for i in range(200):
            a,b=rng.uniform(1,1e6),rng.uniform(1,1e6);v=rng.uniform(-100,100)
            result=analyze(network(component("V","V","a","0",v),component("R1","R","a","b",a),component("R2","R","b","0",b)))
            self.assertAlmostEqual(result["node_voltage_v"]["b"],v*b/(a+b),places=9)
            self.assertLess(result["checks"]["max_relative_kcl"],1e-7)
    def test_singular(self):
        for net in (network(component("I","I","a","0",1)),
                    network(component("V1","V","a","0",1),component("V2","V","a","0",2)),
                    network(component("R1","R","a","0",1),component("R2","R","b","c",1))):
            with self.assertRaises(ValueError):analyze(net)
    def test_invalid(self):
        for net in (network(component("R","R","a","0",0)),network(component("R","R","a","a",1)),network(component("R","R","a","b",1)),network(component("R","R","a","0",True))):
            with self.assertRaises(ValueError):analyze(net)
    def test_sweep(self):
        net=network(component("V","V","a","0",10),component("R","R","a","0",100))
        r=sweep(net,"R",[100,200,400])
        self.assertEqual([round(x["solution"]["components"][1]["current_a"],3) for x in r],[.1,.05,.025])
        self.assertEqual(net["components"][1]["value"],100)

    def test_power_accounting(self):
        r=analyze(network(component("V1","V","a","0",10),component("V2","V","b","0",5),component("R","R","a","b",100)))
        p=r["power_summary_w"]
        self.assertAlmostEqual(p["source_delivered"],.5)
        self.assertAlmostEqual(p["source_absorbed"],.25)
        self.assertAlmostEqual(p["resistor_dissipation"],.25)
        self.assertAlmostEqual(p["residual"],0)
