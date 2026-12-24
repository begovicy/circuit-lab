"""Regenerate the numerical report and figure from the example netlist."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit_lab import main as cli

def main():
    output=ROOT/"examples/sweep.json"
    output.unlink(missing_ok=True)
    values=[100,250,500,1000,2000,3000,4000,5000]
    if cli([str(ROOT/"examples/divider.json"),"--sweep","R2","--values",*map(str,values),"--output",str(output)]):
        raise RuntimeError("sweep failed")
    rows=json.loads(output.read_text())["cases"]
    def x(r):return 76+720*r/5000
    def y(v):return 346-270*v/12
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="414" viewBox="0 0 840 414" role="img" aria-labelledby="title"><title id="title">Calculated voltage divider output</title><rect width="840" height="414" fill="#fff"/><g font-family="Arial,sans-serif" fill="#222"><text x="24" y="29" font-size="20" font-weight="bold">Voltage divider sensitivity</text><text x="24" y="50" font-size="12" fill="#555">12 V source, R1 = 1,000 ohms. Computed DC solutions, not measurements.</text>']
    for v in range(0,13,2):
        yy=y(v);svg.append(f'<path d="M76 {yy}H796" stroke="#e1e5e6"/><text x="65" y="{yy+4}" text-anchor="end" font-size="12">{v}</text>')
    for r in range(0,5001,1000):
        xx=x(r);svg.append(f'<path d="M{xx} 76V346" stroke="#e1e5e6"/><text x="{xx}" y="365" text-anchor="middle" font-size="12">{r}</text>')
    coords=[(x(row["value"]),y(row["solution"]["node_voltage_v"]["out"])) for row in rows]
    svg.append('<polyline fill="none" stroke="#245f85" stroke-width="3" points="'+' '.join(f"{a:.2f},{b:.2f}" for a,b in coords)+'"/>')
    for a,b in coords:svg.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="4" fill="#245f85"/>')
    svg.append('<text x="436" y="392" text-anchor="middle" font-size="13">R2 (ohms)</text><text x="21" y="210" transform="rotate(-90 21 210)" text-anchor="middle" font-size="13">Output (V)</text></g></svg>')
    (ROOT/"docs/divider.svg").write_text("\n".join(svg),encoding="utf-8")
    print("Generated eight computed sweep points.")
if __name__=="__main__":main()
