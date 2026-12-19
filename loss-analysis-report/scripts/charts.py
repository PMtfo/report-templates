"""自包含的 SVG，逐格标签保留为文字。"""
from xml.etree import ElementTree as ET
from metrics import STEPS, rate


def make(width,height):
    return ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                      width=str(width), height=str(height), viewBox=f"0 0 {width} {height}")


def text(svg,x,y,label,size=16,color="#1B3040"):
    t=ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,
                    attrib={"font-family":"Noto Sans SC, sans-serif","font-size":str(size)})
    t.text=str(label)


def heat(series):
    h=170+len(series)*36
    svg=make(1210,h)
    text(svg,20,35,"按支付日观察退款率",25)
    text(svg,20,68,"D0–D14 为累计，D14+ 仅为第 15 天起至快照的新增。灰格为观察期未满或无支付。",18)
    text(svg,20,105,"支付日")
    text(svg,135,105,"单量")
    for j,s in enumerate(STEPS):
        text(svg,224+j*90,105,"D14+" if s is None else f"D{s}")
    for i,(d,n,vals) in enumerate(series):
        y=136+i*36
        text(svg,20,y,d)
        text(svg,135,y,n)
        for j,r in enumerate(vals):
            k=0 if r is None else (1 if r/n<.2 else 2 if r/n<.4 else 3)
            x=205+j*90
            ET.SubElement(svg,"rect",x=str(x),y=str(y-22),width="87",height="32",
                          fill=("#EEF0F3","#D9EFEB","#8EC9BA","#246A5B")[k])
            text(svg,x+10,y,rate(r,n) if r is not None else "—",16,"white" if k==3 else "#183238")
    text(svg,20,h-24,"颜色由浅到深对应 <20%、20% 至不足 40%、≥40%。每格分母为当日支付行数。")
    return ET.tostring(svg,encoding="unicode")


def trend(series):
    w=160+max(1,len(series))*90
    svg=make(max(830,w),490)
    text(svg,20,36,"支付至次日累计退款率",25)
    text(svg,20,72,f"{series[0][0]} 至 {series[-1][0]}   ·   未满次日或无支付的日期不连线",18)
    for pct in range(0,101,20):
        y=421-pct*3
        text(svg,10,y+5,f"{pct}%")
        ET.SubElement(svg,"line",x1="68",x2=str(w-42),y1=str(y),y2=str(y),stroke="#DDE4EB")
    prev=None
    for i,(d,n,vals) in enumerate(series):
        x=108+90*i
        text(svg,x-22,461,d[5:])
        if vals[1] is None:
            text(svg,x-20,391,"未完" if n else "无单",16,"#565F6A")
            prev=None
            continue
        y=round(421-300*vals[1]/n,2)
        if prev:
            ET.SubElement(svg,"line",x1=prev[0],y1=prev[1],x2=str(x),y2=str(y),
                          stroke="#346397",attrib={"stroke-width":"3"})
        ET.SubElement(svg,"circle",cx=str(x),cy=str(y),r="5",fill="#346397")
        text(svg,x-29,y-13,rate(vals[1],n),16)
        prev=(str(x),str(y))
    return ET.tostring(svg,encoding="unicode")
