"""Render computed results, not simulated product screenshots."""
from pathlib import Path
import sys,json,subprocess,tempfile
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
W,H=1200,700
BG="#0d1b27"; PANEL="#152a39"; INK="#e6f3f6"; MUTED="#94b3bd"; GRID="#28414f"; TEAL="#52d6b1"; GOLD="#ffc879"
def font(size,bold=False):
    try:return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",size)
    except OSError:return ImageFont.load_default(size=size)
def canvas(title,subtitle):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    d.text((48,26),"BEGOVIC  /  NUMERICAL WORKBENCH",font=font(16,True),fill=TEAL)
    d.text((48,58),title,font=font(34,True),fill=INK)
    d.text((48,107),subtitle,font=font(17),fill=MUTED)
    return im,d
def panel(d,xy,title):
    d.rounded_rectangle(xy,radius=16,fill=PANEL)
    d.text((xy[0]+22,xy[1]+15),title,font=font(18,True),fill=INK)
def metric(d,x,y,label,value):
    d.text((x,y),label,font=font(15),fill=MUTED)
    d.text((x,y+24),value,font=font(26,True),fill=INK)
def plot(d,xy,series,ymax,upto,ylabel,xlabel):
    x0,y0,x1,y1=xy
    for i in range(5):
        y=y1-(y1-y0)*i/4
        d.line((x0,y,x1,y),fill=GRID,width=1)
        d.text((x0-12,y),f"{ymax*i/4:g}",anchor="rm",font=font(14),fill=MUTED)
    d.text((x0,y0-24),ylabel,font=font(13),fill=MUTED)
    d.text((x1,y1+22),xlabel,anchor="ra",font=font(13),fill=MUTED)
    for vals,color in series:
        pts=[(x0+(x1-x0)*i/(len(vals)-1),y1-(y1-y0)*v/ymax) for i,v in enumerate(vals)]
        d.line(pts,fill=GRID,width=2)
        if upto>0:d.line(pts[:upto+1],fill=color,width=4)
        x,y=pts[upto];d.ellipse((x-5,y-5,x+5,y+5),fill=color)
def record(draw,count):
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for i in range(count):
            im=draw(i);im.save(tmp/f"{i:04d}.png")
        im.save(ROOT/"docs/analysis.png")
        base=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(tmp/"%04d.png")]
        subprocess.run(base+["-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(ROOT/"docs/analysis.mp4")],check=True)
        subprocess.run(base+["-filter_complex","scale=960:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer","-loop","0",str(ROOT/"docs/analysis.gif")],check=True)
    print("Generated",count,"frames from actual solver results.")

from circuit_lab import sweep
def main():
    net=json.loads((ROOT/"examples/divider.json").read_text(encoding="utf-8"))
    rows=sweep(net,"R2",[100+100*i for i in range(50)])
    volt=[r["solution"]["node_voltage_v"]["out"] for r in rows]
    power=[r["solution"]["power_summary_w"]["resistor_dissipation"]*1000 for r in rows]
    def draw(i):
        r=rows[i];im,d=canvas("DC circuit  /  load sensitivity","Ideal 12 V source, R1 = 1,000 ohms; R2 sweep. Computed values, not physical measurements.")
        panel(d,(48,150,1152,260),"Operating point")
        metric(d,70,191,"R2 resistance",f'{r["value"]:,} ohm')
        metric(d,420,191,"Output voltage",f"{volt[i]:.3f} V")
        metric(d,780,191,"Dissipated power",f"{power[i]:.2f} mW")
        panel(d,(48,278,592,646),"Output voltage")
        panel(d,(608,278,1152,646),"Total resistor dissipation")
        plot(d,(108,352,560,585),[(volt,TEAL)],12,i,"V","R2: 100 to 5,000 ohm")
        plot(d,(668,352,1120,585),[(power,GOLD)],150,i,"mW","R2: 100 to 5,000 ohm")
        d.text((48,665),"Ideal linear DC model. Not electrical safety validation.",font=font(14),fill=MUTED)
        return im
    record(draw,len(rows))
if __name__=="__main__":main()
