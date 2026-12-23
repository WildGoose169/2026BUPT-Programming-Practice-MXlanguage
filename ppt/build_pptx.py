# -*- coding: utf-8 -*-
import re
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ---- palette ----
INK   = RGBColor(0x1F, 0x2D, 0x3D)
BLUE  = RGBColor(0x2C, 0x5F, 0x8A)
BLUE2 = RGBColor(0x40, 0x70, 0xA0)
SOFT  = RGBColor(0xEE, 0xF3, 0xF7)
LINE  = RGBColor(0xD7, 0xE0, 0xE8)
RED   = RGBColor(0xB2, 0x3A, 0x3A)
DARK  = RGBColor(0x16, 0x32, 0x4D)
DARK2 = RGBColor(0x1D, 0x3C, 0x5C)
CODE  = RGBColor(0x23, 0x42, 0x5F)
MUTED = RGBColor(0x54, 0x67, 0x7B)
PAGE  = RGBColor(0x8A, 0xA0, 0xB4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
COVER_META = RGBColor(0xC4, 0xD7, 0xE8)
COVER_SUB  = RGBColor(0xD7, 0xE6, 0xF2)
HEADER_COLOR = RGBColor(0x23, 0x42, 0x5F)

BODY = "Microsoft YaHei"
MONO = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def slide():
    return prs.slides.add_slide(BLANK)

def rect(s, x, y, w, h, fill=None, line=None, line_w=1.0, rounded=False):
    shp = s.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(line_w)
    return shp

def _set_run_font(run, name, size, color, bold=False, italic=False, ea=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    ea_name = ea or name
    el = rPr.find(qn('a:ea'))
    if el is None:
        el = rPr.makeelement(qn('a:ea'), {})
        rPr.append(el)
    el.set('typeface', ea_name)

def rich_runs(text, size, color, font=BODY):
    tokens = re.split(r'(\*\*.*?\*\*|`[^`]*`)', text)
    runs = []
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**') and len(tok) >= 4:
            runs.append((tok[2:-2], dict(font=font, ea=font, size=size, color=color, bold=True)))
        elif tok.startswith('`') and tok.endswith('`') and len(tok) >= 2:
            runs.append((tok[1:-1], dict(font=MONO, ea=BODY, size=size, color=CODE, bold=False)))
        else:
            runs.append((tok, dict(font=font, ea=font, size=size, color=color, bold=False)))
    return runs

def add_text(s, x, y, w, h, paras, default_size=14, default_color=INK, default_font=BODY, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0); tf.margin_right = Inches(0)
    tf.margin_top = Inches(0); tf.margin_bottom = Inches(0)
    for i, pa in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if isinstance(pa, str):
            pa = {'text': pa}
        p.alignment = pa.get('align', PP_ALIGN.LEFT)
        p.space_after = Pt(pa.get('after', 2))
        p.space_before = Pt(pa.get('before', 0))
        p.line_spacing = pa.get('line_spacing', 1.12)
        if pa.get('level'):
            p.level = pa['level']
        runs = pa.get('runs')
        if runs is None:
            text = pa.get('text', '')
            if pa.get('bullet'):
                text = '•  ' + text
            size = pa.get('size', default_size)
            color = pa.get('color', default_color)
            font = pa.get('font', default_font)
            runs = rich_runs(text, size, color, font)
        for text, opts in runs:
            run = p.add_run()
            run.text = text
            _set_run_font(run,
                          opts.get('font', default_font),
                          opts.get('size', default_size),
                          opts.get('color', default_color),
                          opts.get('bold', False),
                          opts.get('italic', False),
                          opts.get('ea', opts.get('font', default_font)))
    return tb

def add_code(s, x, y, w, h, code, size=12.5):
    rect(s, x, y, w, h, RGBColor(0xF2, 0xF6, 0xF9), LINE, 1.0)
    rect(s, x, y, 0.06, h, BLUE2)
    tb = s.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.09), Inches(w - 0.34), Inches(h - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    lines = code.split('\n')
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.14
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line if line else ' '
        _set_run_font(run, MONO, size, RGBColor(0x18, 0x31, 0x49), ea=BODY)
    return tb

def add_table(s, x, y, w, h, data, col_widths, font_size=12, header=True, mono_cols=(), hl_cols=None):
    rows = len(data); cols = len(data[0])
    gf = s.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    t = gf.table
    t.first_row = False
    t.horz_banding = False
    for i, cw in enumerate(col_widths):
        t.columns[i].width = Inches(cw)
    for r in range(rows):
        for c in range(cols):
            cell = t.cell(r, c)
            cell.margin_left = Inches(0.07); cell.margin_right = Inches(0.07)
            cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            run = p.add_run()
            run.text = str(data[r][c])
            if header and r == 0:
                _set_run_font(run, BODY, font_size, HEADER_COLOR, bold=True, ea=BODY)
                cell.fill.fore_color.rgb = SOFT
            else:
                is_mono = c in mono_cols
                is_hl = bool(hl_cols and c in hl_cols)
                fname = MONO if is_mono else BODY
                fcolor = hl_cols[c] if is_hl else INK
                _set_run_font(run, fname, font_size, fcolor, bold=is_hl, ea=BODY)
                cell.fill.fore_color.rgb = WHITE
    return t

def card(s, x, y, w, h, title=None, title_color=BLUE, body=None, title_size=15, body_size=12.5, accent=None, body_color=INK, title_font=BODY):
    rect(s, x, y, w, h, WHITE, LINE, 1.0, rounded=True)
    if accent:
        rect(s, x + 0.06, y + 0.01, w - 0.12, 0.05, accent)
    ty = y + 0.14
    if title:
        add_text(s, x + 0.18, ty, w - 0.36, 0.4,
                 [{'text': title, 'size': title_size, 'bold': True, 'color': title_color, 'font': title_font}])
        ty = y + 0.66
    if body:
        paras = body if isinstance(body, list) else [body]
        add_text(s, x + 0.18, ty, w - 0.36, h - (ty - y) - 0.14,
                 paras, default_size=body_size, default_color=body_color)

def header(s, kicker, title, title_color=DARK2):
    add_text(s, 0.55, 0.30, 12.2, 0.3,
             [{'text': kicker, 'size': 12, 'color': BLUE2, 'bold': True}])
    add_text(s, 0.55, 0.60, 12.2, 0.75,
             [{'text': title, 'size': 28, 'color': title_color, 'bold': True}])
    rect(s, 0.55, 1.44, 12.23, Pt(2.0), LINE)

def page_no(s, n):
    add_text(s, 12.35, 0.34, 0.7, 0.3,
             [{'text': str(n), 'size': 12, 'color': PAGE, 'align': PP_ALIGN.RIGHT}])

# ================= SLIDE 1 : cover =================
s = slide()
rect(s, 0, 0, 13.333, 7.5, DARK)
rect(s, 0, 0, 0.22, 7.5, BLUE2)
add_text(s, 1.0, 2.02, 11.3, 0.35,
         [{'text': '程序设计实践 · 系统介绍', 'size': 14, 'color': COVER_META, 'bold': True}])
add_text(s, 1.0, 2.44, 11.3, 1.15,
         [{'text': 'MX 语言', 'size': 60, 'color': WHITE, 'bold': True}])
add_text(s, 1.02, 3.62, 11.3, 0.5,
         [{'text': '以矩阵为第一公民的解释型脚本语言', 'size': 22, 'color': COVER_SUB}])
rect(s, 1.02, 4.36, 2.2, 0.05, BLUE2)
add_text(s, 1.02, 4.62, 11.3, 1.8,
         [{'text': '汇报人：________________（学号：________________）', 'size': 15, 'color': COVER_META, 'line_spacing': 1.15},
          {'text': '课程：程序设计实践 · 2026 年秋季学期', 'size': 15, 'color': COVER_META, 'line_spacing': 1.15},
          {'text': '领域：矩阵数值计算 · 图像处理', 'size': 15, 'color': COVER_META, 'line_spacing': 1.15}])

# ================= SLIDE 2 : agenda =================
s = slide()
header(s, 'Agenda', '内容提纲')
page_no(s, 2)
agenda = [
    ('01 · 设计定位', '为什么做 MX，回应什么痛点'),
    ('02 · 特色亮点', '矩阵一等类型、向量化性能、自举测试'),
    ('03 · 语法规则', '类型、控制流、函数、矩阵语法'),
    ('04 · 语言对比', '与 Python / MATLAB / WMX / GB 的差异'),
    ('05 · 实现流程', 'lexer → parser → interpreter → builtins'),
    ('06 · 难点攻坚', '矩阵词法、广播、真值、性能测量'),
    ('07 · 应用展示', '256 行图像处理小工具'),
    ('08 · 总结展望', '成果、局限与后续方向'),
    ('核心问题', '“在一个小领域内，一定要有独特优势”'),
]
cw = 3.91; gapx = 0.25; x0 = 0.55
ch = 1.62; gapy = 0.20; y0 = 1.58
for i, (t, d) in enumerate(agenda):
    cx = x0 + (i % 3) * (cw + gapx)
    cy = y0 + (i // 3) * (ch + gapy)
    accent = RED if i == 8 else BLUE
    tcolor = RED if i == 8 else BLUE
    card(s, cx, cy, cw, ch, title=t, title_color=tcolor, body=d, accent=accent, body_size=12.5)

# ================= SLIDE 3 : positioning =================
s = slide()
header(s, 'Positioning', '设计定位：做“小领域内的强者”')
page_no(s, 3)
cw = 5.99; ch = 3.72; y = 1.58
card(s, 0.55, y, cw, ch, title='老师反馈的问题', title_color=RED, accent=RED, body=[
    {'text': '纯拼凑现有语言语法，**没有自己独特的地方**。', 'bullet': True, 'size': 14, 'after': 8},
    {'text': '应该能 **定义矩阵等新数据类型**。', 'bullet': True, 'size': 14, 'after': 8},
    {'text': '甚至在某些运算上，**比现有语言更快**。', 'bullet': True, 'size': 14, 'after': 0},
])
card(s, 6.79, y, cw, ch, title='MX 的回答', title_color=BLUE, accent=BLUE, body=[
    {'text': '把 **矩阵** 做成一等内建类型，而非“数组的数组”。', 'bullet': True, 'size': 14, 'after': 8},
    {'text': '矩阵运算下沉到 NumPy，**向量化执行**。', 'bullet': True, 'size': 14, 'after': 8},
    {'text': '定位：**矩阵数值计算 + 图像处理** 的小型专用语言。', 'bullet': True, 'size': 14, 'after': 0},
])
add_text(s, 0.55, 5.62, 12.23, 0.6,
         [{'text': '原则：不追求“大而全”，而是在矩阵这个小领域做到**表达力强、性能突出、语义一致**。',
           'size': 15, 'color': DARK2, 'bold': False}])

# ================= SLIDE 4 : matrix first-class =================
s = slide()
header(s, 'Highlights · 1', '特色亮点：矩阵是“一等公民”')
page_no(s, 4)
card(s, 0.55, 1.58, 5.6, 5.35, title='专门语法，不靠库', accent=BLUE)
add_code(s, 0.73, 2.32, 5.24, 3.2,
"""let A = |1, 2, 3;
         4, 5, 6|;   // 矩阵字面量
let B = |1, 0; 0, 1; 1, 1|;
print(A * B);        // 矩阵乘法
print(A');           // 转置
print(A .* A);       // 逐元素乘法""")
card(s, 6.35, 1.58, 6.43, 5.35, title='矩阵运算一览', accent=None)
add_table(s, 6.53, 2.34, 6.07, 4.3,
    [["运算符", "语义"],
     ["A * B", "矩阵乘法"],
     ["A .* B", "逐元素乘法（Hadamard）"],
     ["A'", "转置"],
     ["A + B", "逐元素，支持广播"],
     ["A[0:1, 1:2]", "闭区间子矩阵"],
     ["solve / inv / det", "解方程、逆、行列式"]],
    [2.2, 3.87], font_size=12.5, mono_cols=(0,))

# ================= SLIDE 5 : performance & bootstrap =================
s = slide()
header(s, 'Highlights · 2', '特色亮点：性能优势与自举测试')
page_no(s, 5)
card(s, 0.55, 1.58, 7.0, 5.35, title='向量化后端', accent=BLUE, body=[
    {'text': '矩阵运算直接调用 NumPy，避免逐元素 AST 分派。', 'size': 13.5, 'after': 6},
])
add_table(s, 0.73, 2.62, 6.64, 2.55,
    [["基准", "MX", "Python 循环", "结论"],
     ["150×150 矩阵乘", "0.28 ms", "127 ms", "快约 455×"],
     ["300×300 逐元素", "0.53 ms", "3.87 ms", "快约 7.4×"],
     ["标量累加", "151 ms", "2.40 ms", "慢约 63×"]],
    [2.05, 1.4, 1.65, 1.54], font_size=12)
add_text(s, 0.73, 5.45, 6.64, 1.1,
         [{'text': '结论：矩阵密集场景有优势，标量循环如实记录为慢。', 'size': 12.5, 'color': DARK2}])
card(s, 7.75, 1.58, 5.03, 5.35, title='语言自身的自举测试', accent=None)
add_code(s, 7.93, 2.32, 4.67, 1.75,
"""let r = run_mx("print(1 + 1);");
print(r.stdout == "2\\n");   // true
print(r.exit_code);         // 0""")
add_text(s, 7.93, 4.3, 4.67, 2.4,
         [{'text': '`run_mx` 在独立进程执行 MX 源码并返回 stdout / stderr / exit_code，因此黑盒测试可以用 MX 语言本身编写。',
           'size': 13, 'line_spacing': 1.25}])

# ================= SLIDE 6 : syntax overview =================
s = slide()
header(s, 'Syntax · Overview', '语法规则总览')
page_no(s, 6)
card(s, 0.55, 1.58, 5.99, 2.75, title='基础类型与结构', accent=BLUE, body=[
    {'text': '基本类型：`int / float / bool / string / null`', 'bullet': True, 'size': 13.5, 'after': 4},
    {'text': '复合类型：`array`、`struct`、**matrix**', 'bullet': True, 'size': 13.5, 'after': 4},
    {'text': '声明：`let x = 1;`、`const PI = 3.14;`', 'bullet': True, 'size': 13.5, 'after': 4},
    {'text': '输入输出：`print / write / input`', 'bullet': True, 'size': 13.5, 'after': 0},
])
card(s, 6.79, 1.58, 5.99, 2.75, title='控制流与函数', accent=BLUE, body=[
    {'text': '`if / elseif / else`', 'bullet': True, 'size': 13.5, 'after': 4},
    {'text': '`while`、`for...in`（闭区间 / 数组 / 矩阵行）', 'bullet': True, 'size': 13.5, 'after': 4},
    {'text': '`break / continue`', 'bullet': True, 'size': 13.5, 'after': 4},
    {'text': '`fn f(a, b = 10) { return a + b; }`', 'bullet': True, 'size': 13.5, 'after': 4},
    {'text': '函数是一等值，支持递归与闭包', 'bullet': True, 'size': 13.5, 'after': 0},
])
add_code(s, 0.55, 4.55, 12.23, 2.4,
"""struct Student { id, name, score }
fn passed(s) { return s.score >= 60; }

let A = |85, 92; 78, 88|;
print("平均分：", mean(A));
print("及格矩阵：", A >= 60);
print("全部及格：", all(A >= 60));""")

# ================= SLIDE 7 : matrix syntax =================
s = slide()
header(s, 'Syntax · Matrix', '矩阵语法详解')
page_no(s, 7)
card(s, 0.55, 1.58, 6.0, 4.75, title='字面量与索引（0 起，闭区间）', accent=BLUE)
add_table(s, 0.73, 2.36, 5.64, 3.7,
    [["写法", "含义"],
     ["|1,2; 3,4|", "2×2 矩阵，行用 ;"],
     ["A[i, j]", "元素"],
     ["A[i]", "第 i 行（1×n）"],
     ["A[:, j]", "第 j 列（n×1）"],
     ["A[a:b, c:d]", "闭区间子矩阵"]],
    [2.0, 3.64], font_size=12.5, mono_cols=(0,))
card(s, 6.75, 1.58, 6.03, 4.75, title='广播与逻辑', accent=None)
add_code(s, 6.93, 2.36, 5.67, 3.05,
"""let A = |1, 2, 3;
         4, 5, 6|;
print(A + 10);      // 标量广播
print(A .* |10; 100|); // 列广播
print(A > 2);       // 布尔矩阵
print(any(A == 5)); // 归约为 true""")
add_text(s, 0.55, 6.55, 12.23, 0.5,
         [{'text': '矩阵没有标量真值，不能直接用于 `if`；需用 `all / any / isequal` 归约。',
           'size': 14, 'color': DARK2}])

# ================= SLIDE 8 : comparison =================
s = slide()
header(s, 'Comparison', '与其它语言的区别')
page_no(s, 8)
add_table(s, 0.55, 1.58, 12.23, 4.95,
    [["维度", "MX", "Python + NumPy", "MATLAB", "WMX / GB（课程语言）"],
     ["矩阵身份", "内建一等类型，有专门字面量", "库提供的 ndarray，无专门字面量", "内建数组，但整体语言以数值计算为核心", "无矩阵类型，用“数组的数组”模拟"],
     ["写法", "A * B 即矩阵乘", "需 import numpy，A @ B", "A * B 即矩阵乘", "无对应语义"],
     ["区间", "a:b 闭区间，三处一致", "range(a,b) 左闭右开", "a:b 闭区间", "WMX 用 a..=b，GB 用四区间"],
     ["逻辑", "and/or/not 对布尔矩阵逐元素", "& | ~ 逐元素", "& | ~ 逐元素", "仅标量布尔"],
     ["定位", "矩阵小领域专用", "通用编程 + 数值库", "数值计算平台", "通用教学脚本语言"]],
    [1.55, 2.85, 2.75, 2.45, 2.63], font_size=11.5, hl_cols={1: BLUE})
add_text(s, 0.55, 6.72, 12.23, 0.5,
         [{'text': '核心差异：MX 把“矩阵”从**库能力**提升为**语言能力**，同时保留通用脚本的必备功能。',
           'size': 14, 'color': DARK2}])

# ================= SLIDE 9 : pipeline =================
s = slide()
header(s, 'Pipeline', '解释器实现流程')
page_no(s, 9)
stages = [
    ('lexer.py', '源文件 → Token', '矩阵模式保留空白'),
    ('parser.py', 'Token → 元组 AST', '递归下降 + EBNF'),
    ('interpreter.py', '遍历求值', '作用域 / 矩阵运算'),
    ('builtins.py', '内建函数', 'NumPy / PIL'),
]
sw = 2.7; sh = 1.7; sy = 1.62
positions = [0.55, 3.65, 6.75, 9.85]
for (name, sub1, sub2), px in zip(stages, positions):
    rect(s, px, sy, sw, sh, SOFT, LINE, 1.0, rounded=True)
    add_text(s, px + 0.14, sy + 0.14, sw - 0.28, 0.4,
             [{'text': name, 'size': 15, 'bold': True, 'color': BLUE, 'font': MONO}])
    add_text(s, px + 0.14, sy + 0.62, sw - 0.28, sh - 0.75,
             [{'text': sub1, 'size': 11.5, 'color': MUTED, 'after': 2},
              {'text': sub2, 'size': 11.5, 'color': MUTED, 'after': 0}])
for ax in (3.25, 6.35, 9.45):
    add_text(s, ax, sy + 0.5, 0.4, 0.6,
             [{'text': '→', 'size': 24, 'color': BLUE2, 'bold': True, 'align': PP_ALIGN.CENTER}])
card(s, 0.55, 3.75, 5.99, 3.2, title='执行模型', accent=BLUE, body=[
    {'text': '树遍历解释器，无字节码、无 JIT。', 'bullet': True, 'size': 13, 'after': 6},
    {'text': '解析阶段与运行阶段分离，错误带行列号。', 'bullet': True, 'size': 13, 'after': 6},
    {'text': '函数 / struct 声明提升，支持递归与相互递归。', 'bullet': True, 'size': 13, 'after': 0},
])
card(s, 6.79, 3.75, 5.99, 3.2, title='工程流程', accent=BLUE, body=[
    {'text': '先写语法规范与 AI 指南，再实现解释器。', 'bullet': True, 'size': 13, 'after': 6},
    {'text': '黄金文件测试 + 自举测试驱动修复。', 'bullet': True, 'size': 13, 'after': 6},
    {'text': '性能基准先比对校验和，再比时间。', 'bullet': True, 'size': 13, 'after': 6},
    {'text': 'Git 分阶段提交。', 'bullet': True, 'size': 13, 'after': 0},
])

# ================= SLIDE 10 : challenges =================
s = slide()
header(s, 'Challenges', '难点攻坚')
page_no(s, 10)
challenges = [
    ('1 · 矩阵字面量的词法上下文', '`|...|` 内部空格 / 换行是行列分隔符，外部却是空白。词法器需要“矩阵模式”状态机，分别产出列分隔与行分隔 Token。'),
    ('2 · 闭区间与切片', '索引、切片、`for` 统一为 `a:b` 闭区间，需在解释器中把闭区间转换为 Python 的半开 `slice(start, stop+1)`。'),
    ('3 · 广播与形状检查', '标量、行向量、列向量的广播规则要明确；形状不兼容时给出清晰的运行时错误。'),
    ('4 · 矩阵真值', '矩阵不能直接作条件，比较运算返回布尔矩阵；`and/or/not` 对标量归约、对矩阵逐元素，语义要分清。'),
    ('5 · 字符串插值转义', '`"#{expr}"` 在测试字符串里会提前求值，需用 `\\x23` 等方式转义 `#`。'),
    ('6 · 性能测量', '矩阵计算是亚毫秒级，需用斜率法（跑 1 次与 4 次求差）扣除解析开销，否则数字失真。'),
]
cw = 5.99; ch = 1.72; gapx = 0.25; gapy = 0.18; x0 = 0.55; y0 = 1.56
for i, (t, d) in enumerate(challenges):
    cx = x0 + (i % 2) * (cw + gapx)
    cy = y0 + (i // 2) * (ch + gapy)
    card(s, cx, cy, cw, ch, title=t, title_color=RED, accent=RED, body=[
        {'text': d, 'size': 11.5, 'line_spacing': 1.18, 'after': 0}], title_size=13.5)

# ================= SLIDE 11 : application =================
s = slide()
header(s, 'Application', '应用：256 行图像处理小工具')
page_no(s, 11)
card(s, 0.55, 1.58, 6.2, 4.9, title='灰度图像 = 矩阵', accent=BLUE)
add_code(s, 0.73, 2.34, 5.84, 2.7,
"""let img = imread("in.png");   // 0..255 矩阵
let bright = img + 30;         // 提亮
let binary = (img >= 128) .* 255; // 阈值
let edge = edges(img);         // 梯度边缘
imwrite(edge, "out.png");""")
card(s, 6.95, 1.58, 5.83, 4.9, title='功能清单', accent=None)
features_l = ['读取/保存', '信息统计', '提亮', '对比度', '反相', '阈值二值化', '转置']
features_r = ['水平翻转', '垂直翻转', '裁剪', '梯度边缘检测', '归一化', '灰度直方图']
add_text(s, 7.13, 2.34, 2.5, 3.0,
         [{'text': f, 'bullet': True, 'size': 12.5, 'after': 5} for f in features_l])
add_text(s, 9.75, 2.34, 2.9, 3.0,
         [{'text': f, 'bullet': True, 'size': 12.5, 'after': 5} for f in features_r])
add_text(s, 7.13, 5.35, 5.47, 0.9,
         [{'text': '菜单式交互，端到端测试用脚本化标准输入驱动，验证输出 PNG 文件生成。',
           'size': 11.5, 'color': MUTED, 'line_spacing': 1.2}])
add_text(s, 0.55, 6.66, 12.23, 0.5,
         [{'text': '图像场景直观展示了 MX 的定位：矩阵即数据、运算即图像处理、向量化即性能。',
           'size': 14, 'color': DARK2}])

# ================= SLIDE 12 : testing & engineering =================
s = slide()
header(s, 'Engineering', '测试与工程记录')
page_no(s, 12)
cw = 3.91; x0 = 0.55
card(s, x0, 1.58, cw, 2.35, title='黑盒测试', accent=BLUE, body=[
    {'text': '**37** 个黄金文件用例', 'size': 13, 'after': 5},
    {'text': '覆盖全功能 + 错误路径', 'size': 13, 'after': 5},
    {'text': '`python -m mx test`', 'size': 13, 'after': 0}])
card(s, x0 + cw + 0.25, 1.58, cw, 2.35, title='自举测试', accent=BLUE, body=[
    {'text': '**14** 个 `run_mx` 用例', 'size': 13, 'after': 5},
    {'text': '测试脚本用 MX 语言自身编写', 'size': 13, 'after': 0}])
card(s, x0 + 2 * (cw + 0.25), 1.58, cw, 2.35, title='Git 历史', accent=BLUE, body=[
    {'text': '5 次分阶段提交', 'size': 13, 'after': 5},
    {'text': '文档 → 解释器 → 测试 → 性能 → 应用', 'size': 13, 'after': 0}])
card(s, 0.55, 4.15, 5.99, 2.3, title='性能报告', accent=BLUE, body=[
    {'text': '先校验和、后比时间；记录环境与测量口径，如实呈现标量慢、矩阵快。', 'size': 13, 'line_spacing': 1.25, 'after': 0}])
card(s, 6.79, 4.15, 5.99, 2.3, title='Agent 开发记录', accent=BLUE, body=[
    {'text': '记录需求 → AI 指南 → 实现 → 端到端测试 → 修复的完整过程。', 'size': 13, 'line_spacing': 1.25, 'after': 0}])

# ================= SLIDE 13 : summary =================
s = slide()
header(s, 'Summary', '总结与展望')
page_no(s, 13)
card(s, 0.55, 1.58, 5.99, 4.35, title='已完成', title_color=BLUE, accent=BLUE, body=[
    {'text': '矩阵一等类型 + 向量化性能，回应老师建议。', 'bullet': True, 'size': 13.5, 'after': 6},
    {'text': '完整解释器、37 黄金用例、14 自举用例。', 'bullet': True, 'size': 13.5, 'after': 6},
    {'text': '性能报告、开发指南、AI 指南、设计记录。', 'bullet': True, 'size': 13.5, 'after': 6},
    {'text': '256 行图像处理小工具 + 端到端测试。', 'bullet': True, 'size': 13.5, 'after': 6},
    {'text': 'Git 分阶段历史。', 'bullet': True, 'size': 13.5, 'after': 0}])
card(s, 6.79, 1.58, 5.99, 4.35, title='后续方向', title_color=RED, accent=RED, body=[
    {'text': '补函数调用栈诊断。', 'bullet': True, 'size': 13.5, 'after': 6},
    {'text': '增加 `conv` 卷积、`eigen` 特征值。', 'bullet': True, 'size': 13.5, 'after': 6},
    {'text': '支持彩色图像的三通道表示。', 'bullet': True, 'size': 13.5, 'after': 0}])
add_text(s, 0.55, 6.28, 12.23, 0.7,
         [{'text': 'MX 不求“大而全”，只做 **矩阵这个小领域里最顺手的那把工具**。',
           'size': 18, 'color': DARK2}])

out = r'D:\kechengwenjian\31\程序设计\MX语言\ppt\MX系统介绍.pptx'
prs.save(out)
print('saved', out)
print('slides', len(prs.slides.__iter__.__self__._sldIdLst))
