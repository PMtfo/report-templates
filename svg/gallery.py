"""用四组演练图创建离线索引，只在 --demo 时使用。"""
import html
from theme import BG, BLUE, FONT, GREEN, GRID, INK, MUTED


def write_gallery(base, source):
    items = {
        'ad': ('投放分析','先核对成交与消耗，再定位时段和素材。',[('daily','2.2 日趋势','未投日断线，订单和成本分轴。'),
        ('hours','2.3 分时效率','按支付时段核对消耗、订单和成本。'),
        ('creative','4.2 素材类型','按成交单量排序，对照成本与消耗。')]),
        'qianchuan': ('千川续报','基准和本期使用相同的开课窗口与有效单定义。',[('funnel','1.2 课程履约','每个节点除以该期全部有效单。'),
        ('weights','4.1 维度权重','输入已检验的模型结果，缺少依据时跳过。'),
        ('bridge','5.1 续报率分解','区分完课占比、完课者和未完课者组内变化。')]),
        'tencent': ('腾讯续报','账户和计划分开看。每期先独立分档，再汇总基准。',[('accounts','2.1 广告账户','按账户当期有效单量分档。'),
        ('plans','2.1 广告计划','按账户和计划组合分档，空档不填零。'),
        ('weights','4.1 维度权重','区分两期的权重不等于续报变化的因果份额。'),
        ('bridge','5.1 满完课分解','分别复核结构效应和两组自身变化。')]),
        'loss': ('折损分析','退款可按发生日对齐，其他状态比较须有同账龄快照。',[('trend','1.2 支付日趋势','D0 与 D1 分别标识成熟日期。'),
        ('heat','1.3 支付日热力图','按列比较同一观察窗。D14+ 只计新增。'),
        ('states','核对用 · D1 总折损率','分开列示退款、撞库、待兑换和失败。'),
        ('d0','核对用 · 支付当天退款','三类退款路径都除以当期全部支付单。'),
        ('latency','3.2 兑换到退款','全期已兑退款从兑换时刻起累计。两期 D1 主动兑后退款另列表。'),
        ('chain','3.3 兑换路径','未兑、主动首小时、主动更晚和被动四段合计回到 D1。'),
        ('focus','6.4 重点入口分小时','比较相同小时，再剔除峰值检验方向。'),
        ('contribution','6.6 互斥组贡献','按支付份额和组内退款率拆开，净贡献合计等于项目差值。')])}
    out = ['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>报告模板 · SVG 图册</title>
    <style>*{box-sizing:border-box}
    body{margin:0;color:FOREGROUND;font:16px/1.65 FONT_STACK;background:BORDER}main{max-width:1160px;margin:auto;padding:40px 5%}
    header{border-top:5px solid ACCENT;padding:26px 0 8px}small{color:ACCENT;font-weight:600;letter-spacing:.09em}
    h1{font-size:clamp(28px,5vw,45px);letter-spacing:-.04em;line-height:1.3;margin:12px 0}
    h2{margin:48px 0 4px;font-size:28px}p{margin:4px 0 15px;color:SECONDARY}
    button,a{font:inherit;color:ACCENT;cursor:pointer}
    nav{display:flex;flex-wrap:wrap;gap:7px;position:sticky;top:0;z-index:1;background:BORDER;padding:14px 0}
    button{background:none;padding:6px 16px;border:1px solid ACCENT;border-radius:24px}
    button[aria-pressed=true]{background:ACCENT;color:SURFACE;border-color:ACCENT}
    article,details{margin:18px 0 30px;padding:18px 22px;background:SURFACE;border:1px solid BORDER;border-radius:12px}
    article div{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}
    article p,article a{font-size:14px}
    svg{display:block;width:100%;height:auto;border:1px solid BORDER}
    summary{cursor:pointer;color:ACCENT}
    pre{font-size:14px;overflow:auto;background:BORDER;padding:16px}
    span{color:SERIES;font-variant-numeric:tabular-nums;margin-right:12px}section{scroll-margin-top:96px} @media print{nav,details,article a{display:none}
    article{break-inside:avoid}}@media(max-width:680px){button{padding:4px 9px;font-size:14px}
    article{padding:8px}
    article div{font-size:15px}}</style><main>
    <header><small>报告模板　 /　04 类报告　·　18 张矢量图</small><h1>按业务问题选图</h1><p>这里全部使用合成数据。点图旁的下载链接即可单独保存 SVG。换成正式数据时，请先复核分母、基准和截止日。</p></header><nav><button data-key="all" aria-pressed="true">全部 18</button>''']
    for k, (name, _, charts) in items.items():
        out.append(f'<button data-key="{k}" aria-pressed="false">{name} {len(charts)}</button>')
    out.append('</nav>')
    i = 0
    for k, (name, intro, charts) in items.items():
        out.append(f'<section id="{k}"><h2>{name}</h2><p>{intro}</p><details><summary>查看 {k}.json 样例和复跑命令</summary><p>打开工具包中有 render.py 的目录。将输入和输出路径替换为实际位置，输出使用全新目录。Windows 将 python3 换为 py -3。</p><pre>python3 -B -X utf8 render.py --input examples/{k}.json --output "../../{k}-demo"</pre><pre>'+html.escape((source/f'examples/{k}.json').read_text(encoding="utf-8"))+'</pre></details>')
        for stem, cap, desc in charts:
            i += 1
            out.append(f'<article><div><strong><span>{i:02d}</span>{cap}</strong><a download="{k}-{stem}.svg">下载 SVG ↓</a></div><p>{desc}</p>'+(base/f'{k}/{stem}.svg').read_text(encoding="utf-8")+'</article>')
        out.append('</section>')
    out.append('''</main><script>document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{document.querySelectorAll("button").forEach(n=>n.setAttribute("aria-pressed",String(n===b)));document.querySelectorAll("section").forEach(s=>s.hidden=b.dataset.key!="all"&&s.id!=b.dataset.key);scrollTo(0,0)});document.querySelectorAll("article").forEach(a=>a.querySelector("a").href=URL.createObjectURL(new Blob([a.querySelector("svg").outerHTML],{type:"image/svg+xml;charset=utf-8"})))</script></html>''')
    page = out[0]
    for key, value in dict(FONT_STACK=FONT, FOREGROUND=INK, SECONDARY=MUTED,
                           ACCENT=GREEN, SURFACE=BG, BORDER=GRID, SERIES=BLUE).items():
        page = page.replace(key, value)
    page += "".join(out[1:])
    with (base/"图册.html").open("x", encoding="utf-8") as stream:
        stream.write(page)
