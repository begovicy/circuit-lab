"""Reproduce scientific demonstration media from bundled synthetic model inputs."""
from pathlib import Path
import sys, tempfile, subprocess, math
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/"docs"
def font(n,bold=False):
    for p in (Path("C:/Windows/Fonts/"+("segoeuib.ttf" if bold else "segoeui.ttf")),Path("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))):
        if p.exists():return ImageFont.truetype(str(p),n)
    return ImageFont.load_default()
def canvas(title,subtitle,footer):
    im=Image.new("RGB",(1440,900),"#101c25");d=ImageDraw.Draw(im)
    def text(x,y,s,n=23,c="#dce9ed",bold=False):
        d.text((x,y),str(s),font=font(n,bold),fill=c)
    d.rectangle((0,0,1440,8),fill="#60d1b6")
    text(40,30,"BEGOVIC / NUMERICAL EXPERIMENT",19,"#80a9b2",True)
    text(40,70,title,43,bold=True)
    text(42,135,subtitle,22,"#a7bcc6")
    text(42,852,footer,18,"#a7bcc6")
    return im,d,text
def axes(d,text,rect,xlim,ylim,xlabel,ylabel):
    l,t,r,b=rect
    d.rounded_rectangle((l-72,t-56,r+25,b+66),12,fill="#192d38",outline="#3c5662")
    text(l-56,t-42,ylabel,20,"#aac5cb",True)
    def xy(x,y):
        return (l+(r-l)*(x-xlim[0])/(xlim[1]-xlim[0]), b-(b-t)*(y-ylim[0])/(ylim[1]-ylim[0]))
    for i in range(5):
        v=ylim[0]+(ylim[1]-ylim[0])*i/4
        _,y=xy(xlim[0],v);d.line((l,y,r,y),fill="#304854",width=1)
        text(l-65,y-11,f"{v:.3g}",17,"#aac5cb")
        v=xlim[0]+(xlim[1]-xlim[0])*i/4
        x,_=xy(v,ylim[0]);text(x-12,b+8,f"{v:.3g}",17,"#aac5cb")
    text((l+r)//2-65,b+36,xlabel,17,"#aac5cb")
    return xy
def line(d,xy,points,color,width=4):
    points=[xy(x,y) for x,y in points]
    if len(points)>1:d.line(points,fill=color,width=width)
def card(d,text,x,y,label,value,width=306):
    d.rounded_rectangle((x,y,x+width,y+92),10,fill="#1a303b",outline="#3c5662")
    text(x+16,y+12,label,18,"#aac5cb")
    text(x+16,y+43,value,27,"#eaf5f4",True)
def media(images,stem):
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);count=0
        for im in images:
            for _ in range(12):
                im.save(td/f"{count:04d}.png");count+=1
        images[-1].save(OUT/(stem+".png"))
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(td/"%04d.png")]
        subprocess.run(cmd+["-vf","scale=1200:-2","-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(OUT/(stem+".mp4"))],check=True)
        subprocess.run(cmd+["-filter_complex","scale=1000:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer","-loop","0",str(OUT/(stem+".gif"))],check=True)
        print("Generated",count,"frames from computed model results.")


def main():
    import json
    from circuit_lab import tolerance_corners
    net=json.loads((ROOT/"examples/divider.json").read_text())
    r=tolerance_corners(net,{"R1":.05,"R2":.05},"out")
    images=[]
    for i,c in enumerate(r["cases"]):
        im,d,tx=canvas("Resistor tolerance laboratory","Two 5% resistor tolerances / four evaluated endpoint combinations","Ideal linear DC model; evaluated corners are not guaranteed continuous extrema.")
        xy=axes(d,tx,(115,270,1025,650),(0,5),(0,12),"Corner index","Output voltage (V)")
        line(d,xy,[(0,r["nominal_v"]),(5,r["nominal_v"])],"#a9c3ce",2)
        for j,case in enumerate(r["cases"][:i+1],1):
            x,y=xy(j,case["voltage_v"]);_,bottom=xy(j,0)
            d.rectangle((x-40,y,x+40,bottom),fill="#62d3b7" if j==i+1 else "#3c8278")
            tx(x-32,y-30,f"{case['voltage_v']:.3f}",18)
        card(d,tx,1090,210,"R1 (ohm)",f"{c['resistance_ohm']['R1']:.0f}")
        card(d,tx,1090,319,"R2 (ohm)",f"{c['resistance_ohm']['R2']:.0f}")
        card(d,tx,1090,428,"Nominal voltage",f"{r['nominal_v']:.3f} V")
        card(d,tx,1090,537,"Corner voltage",f"{c['voltage_v']:.3f} V")
        tx(115,766,f"Evaluated range: {r['minimum_v']:.3f} to {r['maximum_v']:.3f} V",26,bold=True)
        images.append(im)
    media(images,"diagnostics")
if __name__=="__main__":main()
