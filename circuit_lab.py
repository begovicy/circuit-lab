"""Linear DC circuit analysis using modified nodal analysis."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

VERSION="0.1.0"
NAME=re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,47}\Z")
MAX_NODES=128
MAX_COMPONENTS=512
MAX_BYTES=2_000_000


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("duplicate JSON key")
        result[key]=value
    return result


def number(value,low,high):
    if type(value) not in (float,int) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError("component value outside finite supported range")
    return float(value)


def validate(net):
    if not isinstance(net,dict) or set(net)!={"components"} or not isinstance(net["components"],list):
        raise ValueError("expected object containing components")
    if not 1<=len(net["components"])<=MAX_COMPONENTS:
        raise ValueError("invalid component count")
    names=set();nodes=set();out=[]
    for c in net["components"]:
        if not isinstance(c,dict) or set(c)!={"name","type","p","n","value"}:
            raise ValueError("expected name,type,p,n,value per component")
        name,typ,p,n=c["name"],c["type"],c["p"],c["n"]
        if not all(isinstance(x,str) and NAME.fullmatch(x) for x in (name,p,n)):
            raise ValueError("invalid identifier")
        if name in names or p==n:raise ValueError("duplicate name or identical terminals")
        if typ=="R":v=number(c["value"],1e-6,1e12)
        elif typ in ("I","V"):v=number(c["value"],-1e6,1e6)
        else:raise ValueError("unknown component type")
        names.add(name);nodes.update((p,n));out.append({**c,"value":v})
    if "0" not in nodes or len(nodes)-1>MAX_NODES:
        raise ValueError("ground 0 required; node limit exceeded")
    return out,sorted(nodes-{"0"})


def analyze(net):
    components,nodes=validate(net)
    sources=[c for c in components if c["type"]=="V"]
    dim=len(nodes)+len(sources)
    if dim>256:raise ValueError("matrix dimension limit exceeded")
    ids={name:i for i,name in enumerate(nodes)}
    vi={c["name"]:len(nodes)+i for i,c in enumerate(sources)}
    a=np.zeros((dim,dim));b=np.zeros(dim)
    def terminal_vector(c):
        v=np.zeros(len(nodes))
        if c["p"]!="0":v[ids[c["p"]]]=1
        if c["n"]!="0":v[ids[c["n"]]]=-1
        return v
    for c in components:
        v=terminal_vector(c)
        typ,val=c["type"],c["value"]
        if typ=="R":a[:len(nodes),:len(nodes)]+=np.outer(v,v)/val
        elif typ=="I":b[:len(nodes)]-=val*v
        else:
            k=vi[c["name"]];a[:len(nodes),k]=v;a[k,:len(nodes)]=v;b[k]=val
    # Equilibrate rows and columns before solving; do not hide singularity.
    row_scale=np.max(np.abs(a),axis=1)
    if np.any(row_scale==0):raise ValueError("singular circuit (unconstrained node)")
    ar=a/row_scale[:,None];br=b/row_scale
    col_scale=np.max(np.abs(ar),axis=0)
    if np.any(col_scale==0):raise ValueError("singular circuit")
    ae=ar/col_scale[None,:]
    cond=float(np.linalg.cond(ae))
    if not math.isfinite(cond) or cond>1e12:
        raise ValueError("singular or excessively ill-conditioned circuit")
    try:x=np.linalg.solve(ae,br)/col_scale
    except np.linalg.LinAlgError as exc:raise ValueError("singular circuit") from exc
    if not np.all(np.isfinite(x)):raise ValueError("nonfinite solution")
    volts={"0":0.0,**{n:float(x[i]) for n,i in ids.items()}}
    kcl=defaultdict(list);flows=[];constraint=0.0
    for c in components:
        dv=volts[c["p"]]-volts[c["n"]]
        typ,val=c["type"],c["value"]
        if typ=="R":current=dv/val
        elif typ=="I":current=val
        else:
            current=float(x[vi[c["name"]]])
            constraint=max(constraint,abs(dv-val)/max(1.,abs(dv),abs(val)))
        power=dv*current
        if not all(math.isfinite(v) for v in (dv,current,power)):raise ValueError("nonfinite component result")
        kcl[c["p"]].append(current);kcl[c["n"]].append(-current)
        flows.append({**c,"voltage_v":dv,"current_a":current,"power_w":power})
    residuals={n:math.fsum(values) for n,values in kcl.items()}
    relative=max(abs(residuals[n])/max(1e-12,math.fsum(abs(v) for v in values)) for n,values in kcl.items())
    balance=math.fsum(c["power_w"] for c in flows)
    power_relative=abs(balance)/max(1e-12,math.fsum(abs(c["power_w"]) for c in flows))
    if max(relative,power_relative,constraint)>1e-7:
        raise ValueError("solution failed independent conservation checks")
    delivered=math.fsum(-c["power_w"] for c in flows if c["type"]!="R" and c["power_w"]<0)
    absorbed=math.fsum(c["power_w"] for c in flows if c["type"]!="R" and c["power_w"]>0)
    dissipated=math.fsum(c["power_w"] for c in flows if c["type"]=="R")
    return {"node_voltage_v":volts,"components":flows,
            "power_summary_w":{"source_delivered":delivered,"source_absorbed":absorbed,
                               "resistor_dissipation":dissipated,"residual":math.fsum([delivered,-absorbed,-dissipated])},
            "checks":{"node_kcl_residual_a":residuals,"max_relative_kcl":relative,
                      "relative_voltage_constraint":constraint,"net_power_w":balance,
                      "relative_power_balance":power_relative,
                      "equilibrated_condition_number":cond}}


def sweep(net,component,values):
    validated,_=validate(net)
    values=list(values)
    if not 1<=len(values)<=101:raise ValueError("sweep supports 1-101 values")
    if not any(c["name"]==component for c in validated):raise ValueError("unknown sweep component")
    result=[]
    for v in values:
        case={"components":[{**c,"value":v} if c["name"]==component else c for c in validated]}
        result.append({"value":v,"solution":analyze(case)})
    return result


def tolerance_corners(net,tolerances,node):
    """Evaluate endpoint combinations, not certified continuous extrema."""
    from itertools import product
    components,nodes=validate(net)
    if not isinstance(tolerances,dict) or not 1<=len(tolerances)<=6 or node not in nodes+["0"]:
        raise ValueError("choose 1-6 resistor tolerances and a known node")
    resistors={c["name"]:c["value"] for c in components if c["type"]=="R"}
    keys=sorted(tolerances)
    for k in keys:
        if k not in resistors:raise ValueError("unknown resistor")
        number(tolerances[k],1e-9,.99)
    nominal=analyze(net)["node_voltage_v"][node]
    cases=[]
    for signs in product((-1,1),repeat=len(keys)):
        values={k:resistors[k]*(1+sign*tolerances[k]) for k,sign in zip(keys,signs)}
        case={"components":[{**c,"value":values.get(c["name"],c["value"])} for c in components]}
        cases.append({"resistance_ohm":values,"voltage_v":analyze(case)["node_voltage_v"][node]})
    return {"node":node,"nominal_v":nominal,"minimum_v":min(c["voltage_v"] for c in cases),
            "maximum_v":max(c["voltage_v"] for c in cases),"cases":cases,
            "interpretation":"evaluated corners only; not a certified bound over continuous tolerances"}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--sweep",metavar="COMPONENT")
    p.add_argument("--values",type=float,nargs="+")
    p.add_argument("--output",type=Path)
    p.add_argument("--tolerance",action="append",default=[],metavar="RESISTOR=FRACTION")
    p.add_argument("--node")
    args=p.parse_args(argv)
    try:
        with args.input.open("rb") as stream:raw=stream.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError("input too large")
        net=json.loads(raw,object_pairs_hook=unique)
        if bool(args.sweep)!=bool(args.values):raise ValueError("sweep and values must be used together")
        report={"schema":1,"version":VERSION,"numpy_version":np.__version__,"input_sha256":hashlib.sha256(raw).hexdigest()}
        if args.tolerance or args.node is not None:
            if args.sweep or not args.tolerance or args.node is None:raise ValueError("choose tolerances and node instead of sweep")
            tolerances={}
            for value in args.tolerance:
                key,sep,fraction=value.partition("=")
                if not sep or key in tolerances:raise ValueError("invalid tolerance")
                tolerances[key]=float(fraction)
            report["tolerance"]=tolerance_corners(net,tolerances,args.node)
        elif args.sweep:report.update(sweep_component=args.sweep,cases=sweep(net,args.sweep,args.values))
        else:report["solution"]=analyze(net)
        data=json.dumps(report,indent=2,allow_nan=False)+"\n"
        if args.output:
            with args.output.open("x",encoding="utf-8",newline="\n") as f:f.write(data)
        else:print(data,end="")
        return 0
    except (ValueError,TypeError,OSError,OverflowError,np.linalg.LinAlgError) as exc:
        print(f"circuit-lab: {exc}",file=sys.stderr);return 2

if __name__=="__main__":sys.exit(main())
