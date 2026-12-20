"""四份报告共用的静态 SVG 规范。颜色、字体、线条和页眉页脚在这里改。"""
import xml.etree.ElementTree as ET

WIDTH = 1480
INK, MUTED, GRID, BG = "#1A1A1A", "#5C5F66", "#F1F2F5", "#FCFCFB"
ORANGE, BLUE, GREEN = "#C87941", "#4A6FA5", "#2E6B4F"
UP, DOWN = "#3E7C6A", "#C0563F"
SCALE = ("#9FB4C5", "#7B98B2", "#5A7C9C", "#3F6288", "#28455F")
FONT = "-apple-system, SF Pro Text, Helvetica Neue, PingFang SC, Hiragino Sans GB, Microsoft YaHei, Noto Sans CJK SC, Noto Sans SC, sans-serif"
NAMES = dict(ad="千川投放", qianchuan="千川续报", tencent="腾讯续报", loss="折损分析")

MARGIN, RULE, STROKE, MARK, BAR = 32, 2, 4, 6, 18
TITLE, SUMMARY, BODY, CAPTION, AXIS = 30, 23, 20, 18, 16
PALETTE = {INK, MUTED, GRID, BG, ORANGE, BLUE, GREEN, UP, DOWN, *SCALE}


class Figure:
    def __init__(self, data, h, title, summary):
        self.height = h
        self.root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(WIDTH),
                               height=str(h), viewBox=f"0 0 {WIDTH} {h}")
        self.rect(0, 0, WIDTH, h, BG)
        self.text(MARGIN, 51, title, TITLE, INK, 600)
        self.text(WIDTH-142, 49, NAMES[data["type"]], BODY, MUTED, 600)
        self.text(MARGIN, 96, summary, SUMMARY)
        self.rule(120)
        self.text(MARGIN, h-24, f"{data['period']}   ·   来源  {data['source']}", CAPTION, MUTED)

    def rule(self, y):
        self.rect(MARGIN, y, WIDTH-2*MARGIN, RULE, GRID)

    def bar(self, x, y, length, color):
        self.rect(x, y-BAR+2, length, BAR, color)

    def node(self, tag, **attrs):
        return ET.SubElement(self.root, tag, {k.replace("_", "-"): str(round(v, 2) if
                             isinstance(v, float) else v) for k, v in attrs.items()})

    def text(self, x, y, value, size=BODY, color=INK, weight=400):
        attrs = {"letter_spacing": "-.01em"} if size == TITLE else {}
        self.node("text", **attrs, font_style="normal", x=x, y=y, fill=color,
                  style="font-synthesis:none;font-variant-numeric:tabular-nums",
                  font_size=size, font_weight=weight,
                  font_family=FONT, font_variant_numeric="tabular-nums").text = str(value)

    def rect(self, x, y, w, h, color):
        if w > 0 and h > 0:
            self.node("rect", x=x, y=y, width=max(0.1, w), height=h, fill=color)

    def line(self, points, color, squares=False):
        part = []
        for p in points + [None]:
            if p is not None:
                part.append(p)
                continue
            if len(part) > 1:
                self.node("polyline", points=" ".join(f"{x:.2f},{y:.2f}" for x, y in part),
                          fill="none", stroke=color, stroke_width=STROKE, stroke_linecap="round",
                          stroke_linejoin="round")
            for x, y in part:
                if squares:
                    self.rect(x-MARK, y-MARK, 2*MARK, 2*MARK, color)
                else:
                    self.node("circle", cx=x, cy=y, r=MARK, fill=color)
            part = []

    def finish(self, note):
        self.rule(self.height-99)
        self.text(MARGIN, self.height-58, note, CAPTION, MUTED)
        return ET.tostring(self.root, encoding="unicode")
