"""Shared vocabulary for discovery, verified role classification and local search."""
import re

GROUPS = {
    '数字前端': ['数字逻辑','前端开发','逻辑电路设计','RTL Design','RTL设计','数字IC前端','Verilog','SystemVerilog'],
    'CPU': ['微架构','流水线','缓存','一致性协议','处理器核','RISC-V','Microarchitecture','Cache Coherence'],
    'SoC': ['总线互联','总线互连','NoC','AMBA','AXI','SoC Integration','片上系统','SoC集成'],
    'AI芯片': ['NPU','DPU','GPGPU','AI Accelerator','计算架构','AI加速器','张量处理器'],
    'IP设计': ['DDR','PCIe','USB','MIPI','接口控制器','存储控制器','IP核设计'],
    '芯片验证': ['UVM','Design Verification','DV','形式验证','Formal Verification','芯片验证','数字验证'],
    '芯片架构': ['ESL','SystemC','性能建模','体系结构','Architecture Modeling'],
    '其他相关': ['FPGA原型验证','硬件仿真','低功耗设计','硬件加速仿真','Low Power Design']
}
WORDS=list(dict.fromkeys(w for group in GROUPS.values() for w in group))
def expression(word):
    part=re.escape(word).replace(r'\ ',r'\s+')
    return re.compile(r'(?<![a-zA-Z])'+part+r'(?![a-zA-Z])' if word.isascii() else part,re.I)

PATTERNS={word:expression(word) for word in WORDS}
def tags(text):
    return [word for word,rx in PATTERNS.items() if rx.search(text)]

CONTEXT=re.compile(r'芯片|处理器|集成电路|数字电路|数字逻辑|片上|微架构|逻辑电路|硬件设计|(?<![a-z])(?:RTL|ASIC|SoC|CPU|GPU|NPU|DPU|GPGPU|FPGA|UVM|AMBA|RISC-V|IC|SystemVerilog|Verilog|Silicon)(?![a-z])',re.I)
AVOID=re.compile(r'网页|前端页面|浏览器|小程序|仓库|物流|网络运维|生产线|模拟芯片|模拟电路|JavaScript|TypeScript|Vue\.?js|React\b|Redis|DevOps|Web\s*前端|UI设计',re.I)
RELATED=re.compile(r'验证|仿真|建模|UVM|(?<![a-z])DV(?![a-z])|SystemC|ESL|Verification|Modeling',re.I)
SPECIFIC=re.compile(r'总线互[联连]|AI Accelerator|AI加速器|片上系统|IP核设计|硬件仿真|张量处理器|SystemC|接口控制器设计|存储控制器设计',re.I)

def expanded(title,body):
    if AVOID.search(title): return ''
    header=title+' '+body[:2000]
    if not (CONTEXT.search(header) or SPECIFIC.search(title)): return ''
    if not CONTEXT.search(title) and not SPECIFIC.search(title) and not re.search(r'RTL|ASIC|UVM|Verilog|数字电路|芯片设计',body,re.I):
        return ''
    if '前端开发' in title and not CONTEXT.search(title) and not re.search('RTL|Verilog|ASIC',body,re.I): return ''
    if not tags(title):
        if not re.search('硬件|逻辑|验证|架构|芯片设计|建模',title) or not re.search('RTL|Verilog|ASIC|UVM',body,re.I): return ''
        return '相关方向'
    return '相关方向' if RELATED.search(title) else '核心设计'

def candidate(title):
    return not AVOID.search(title) and bool(tags(title))
