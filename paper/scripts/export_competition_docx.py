"""
将 paper/节能减排竞赛_科技作品说明书.md 导出为符合全国大学生节能减排社会实践与科技竞赛
常规排版规范的 Word (.docx) 设计说明书。

排版特色:
  · 专属 A4 官方风格封面页（竞赛横眉 + 黑体二号主标题 + 副标题 + 规范参赛信息表 + 分页符）
  · 正文 A4 边距 2.5 cm，页脚居中页码（封面不显示页码）
  · 中文正文宋体 (SimSun) 10.5pt，英文/数字 Times New Roman，1.3 倍行距
  · 分级标题黑体 (SimHei) 加粗（章标题深蓝小三号）
  · 全部表格自动渲染为清爽学术「三线表」（顶/底 1.5pt，表头浅蓝底纹 #EEF3F8 + 下线 0.75pt）
  · 居中嵌入 7 张 300+ DPI 科研配图 + 4 张 1440×900 平台实机高清截图（共 11 张）
  · 参考文献悬挂缩进 GB/T 7714-2015

用法: python paper/scripts/export_competition_docx.py
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

sys.stdout.reconfigure(encoding='utf-8')

PAPER_DIR = Path(__file__).resolve().parent.parent
MD_PATH = PAPER_DIR / '第十九届节能减排国赛_科技作品说明书_盲审稿.md'
DOCX_PATH = PAPER_DIR / '全国大学生节能减排竞赛_科技作品说明书.docx'

NAVY = (20, 56, 100)
TEAL = (22, 130, 100)
DARK = (30, 35, 42)
GRAY = (90, 96, 108)


def set_run_font(run, cn_font='SimSun', en_font='Times New Roman', size_pt=10.5, bold=False, italic=False, color=DARK):
    run.font.name = en_font
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:ascii'), en_font)
    rFonts.set(qn('w:hAnsi'), en_font)
    rFonts.set(qn('w:eastAsia'), cn_font)
    rFonts.set(qn('w:cs'), en_font)
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    old = tcPr.find(qn('w:shd'))
    if old is not None:
        tcPr.remove(old)
    tcPr.append(shd)


def set_cell_borders(cell, top=None, bottom=None, left=None, right=None) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    parts = []
    for side, spec in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        if spec is None:
            parts.append(f'<w:{side} w:val="none"/>')
        else:
            sz, color = spec
            parts.append(f'<w:{side} w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>')
    tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}>{"".join(parts)}</w:tcBorders>')
    old = tcPr.find(qn('w:tcBorders'))
    if old is not None:
        tcPr.remove(old)
    tcPr.append(tcBorders)


def set_cell_margins(cell, top=70, bottom=70, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        '</w:tcMar>'
    )
    old = tcPr.find(qn('w:tcMar'))
    if old is not None:
        tcPr.remove(old)
    tcPr.append(tcMar)


def add_page_number_field(paragraph) -> None:
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), '18')
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '555555')
    rPr.append(sz)
    rPr.append(color)
    r.append(rPr)
    t = OxmlElement('w:t')
    t.text = '1'
    r.append(t)
    fld.append(r)
    paragraph._p.append(fld)


def add_rich_text(paragraph, text: str, cn_font='SimSun', en_font='Times New Roman', size_pt=10.5, default_bold=False, color=DARK):
    tokens = re.split(r'(\*\*.*?\*\*|`[^`]+`)', text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**'):
            r = paragraph.add_run(tok[2:-2])
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, bold=True, color=color)
        elif tok.startswith('`') and tok.endswith('`'):
            r = paragraph.add_run(tok[1:-1])
            set_run_font(r, cn_font='SimSun', en_font='Consolas', size_pt=size_pt - 0.8, bold=default_bold, color=(35, 65, 100))
        else:
            r = paragraph.add_run(tok)
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, bold=default_bold, color=color)


def add_cover_page(doc: Document) -> None:
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(28)

    p_banner = doc.add_paragraph()
    p_banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_banner.paragraph_format.space_after = Pt(6)
    r = p_banner.add_run('全国大学生节能减排社会实践与科技竞赛')
    set_run_font(r, cn_font='SimHei', size_pt=18, bold=True, color=NAVY)

    p_sub_banner = doc.add_paragraph()
    p_sub_banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub_banner.paragraph_format.space_after = Pt(42)
    r = p_sub_banner.add_run('科 技 作 品 设 计 说 明 书')
    set_run_font(r, cn_font='SimHei', size_pt=15, bold=True, color=TEAL)

    # 装饰线
    p_line = doc.add_paragraph()
    p_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_line.paragraph_format.space_after = Pt(36)
    r_line = p_line.add_run('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━')
    set_run_font(r_line, cn_font='SimSun', size_pt=10, color=NAVY)

    # 主标题
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.4
    p_title.paragraph_format.space_after = Pt(14)
    r_t = p_title.add_run('极端气象耦合的新型电力系统\n供需双维风险预警与源-网-荷-储低碳协同决策平台')
    set_run_font(r_t, cn_font='SimHei', size_pt=21, bold=True, color=(17, 24, 39))

    # 英文副标题
    p_en = doc.add_paragraph()
    p_en.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_en.paragraph_format.line_spacing = 1.25
    p_en.paragraph_format.space_after = Pt(58)
    r_e = p_en.add_run(
        'Extreme-Weather-Coupled Dual-Dimensional Supply-Demand Risk Early-Warning\n'
        'and Low-Carbon Source-Grid-Load-Storage Coordination Platform'
    )
    set_run_font(r_e, en_font='Times New Roman', size_pt=10.5, italic=True, color=GRAY)

    # 参赛信息表
    info_rows = [
        ('参赛类别', '科技作品类（本科生组）'),
        ('参赛学校', '[学校全称]'),
        ('团队成员', '[第一作者姓名]、[成员 2]、[成员 3]、[成员 4]、[成员 5]'),
        ('指导教师', '[导师姓名]（[职称]）'),
        ('作品编号', '[组委会分配编号]'),
        ('提交日期', '2026 年 12 月'),
    ]
    tbl = doc.add_table(rows=len(info_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for r_idx, (k, v) in enumerate(info_rows):
        row = tbl.rows[r_idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Cm(3.6)
        c1.width = Cm(9.8)
        for c in (c0, c1):
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(c, top=110, bottom=110, left=140, right=140)
        set_cell_borders(c0, bottom=(6, 'CBD5E1'))
        set_cell_borders(c1, bottom=(6, 'CBD5E1'))
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rk = p0.add_run(f'{k}：')
        set_run_font(rk, cn_font='SimHei', size_pt=12, bold=True, color=NAVY)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        rv = p1.add_run(v)
        set_run_font(rv, cn_font='SimSun', size_pt=12, color=DARK)

    # 底部标识
    p_ft = doc.add_paragraph()
    p_ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ft.paragraph_format.space_before = Pt(76)
    r_f = p_ft.add_run('节能减排 · 绿色能源 · 双碳赋能')
    set_run_font(r_f, cn_font='SimHei', size_pt=11, bold=True, color=TEAL)


def render_three_line_table(doc: Document, table_lines: list[str]) -> None:
    parsed = []
    for ln in table_lines:
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        if all(re.match(r'^:?-{2,}:?$', c) for c in cells):
            continue
        parsed.append(cells)
    if not parsed:
        return

    n_rows = len(parsed)
    n_cols = max(len(r) for r in parsed)
    tbl = doc.add_table(rows=n_rows, cols=n_cols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True

    tblPr = tbl._tbl.tblPr
    tblBorders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="143864"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="143864"/>'
        '<w:left w:val="none"/><w:right w:val="none"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    old = tblPr.find(qn('w:tblBorders'))
    if old is not None:
        tblPr.remove(old)
    tblPr.append(tblBorders)

    for r_idx, row_vals in enumerate(parsed):
        row = tbl.rows[r_idx]
        for c_idx in range(n_cols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ''
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=65, bottom=65, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx > 0 or r_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            if r_idx == 0:
                set_cell_shading(cell, 'EEF3F8')
                set_cell_borders(cell, top=(12, '143864'), bottom=(8, '143864'))
                add_rich_text(p, val, cn_font='SimHei', size_pt=8.8, default_bold=True, color=NAVY)
            else:
                if r_idx == n_rows - 1:
                    set_cell_borders(cell, bottom=(12, '143864'))
                elif r_idx % 2 == 0:
                    set_cell_shading(cell, 'F8FAFC')
                add_rich_text(p, val, cn_font='SimSun', size_pt=8.5, color=DARK)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def build_docx() -> None:
    doc = Document()

    # 封面节 (无页眉页脚)
    sec0 = doc.sections[0]
    sec0.page_width = Cm(21.0)
    sec0.page_height = Cm(29.7)
    sec0.top_margin = Cm(2.4)
    sec0.bottom_margin = Cm(2.4)
    sec0.left_margin = Cm(2.4)
    sec0.right_margin = Cm(2.4)
    sec0.different_first_page_header_footer = True
    add_cover_page(doc)

    # 正文节 (带居中页码)
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.4)
    sec.bottom_margin = Cm(2.3)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)
    sec.different_first_page_header_footer = False

    hdr = sec.header
    hdr.is_linked_to_previous = False
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = hp.add_run('全国大学生节能减排社会实践与科技竞赛 · 科技作品设计说明书')
    set_run_font(hr, cn_font='SimSun', size_pt=8.5, color=(120, 128, 140))

    ftr = sec.footer
    ftr.is_linked_to_previous = False
    fp = ftr.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(fp)

    lines = MD_PATH.read_text(encoding='utf-8').splitlines()
    # 跳过封面元数据块，从 "## 摘要" 开始排版正文
    start_idx = 0
    for idx, ln in enumerate(lines):
        if ln.strip() == '## 摘要':
            start_idx = idx
            break

    i = start_idx
    in_refs = False
    img_count = 0
    tbl_count = 0

    while i < len(lines):
        s = lines[i].strip()
        if not s or s == '---':
            i += 1
            continue

        # 表格块
        if s.startswith('|'):
            t_lines = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                t_lines.append(lines[i])
                i += 1
            render_three_line_table(doc, t_lines)
            tbl_count += 1
            continue

        # 图片 ![alt](path)
        m_img = re.match(r'^!\[[^\]]*\]\(([^)]+)\)$', s)
        if m_img:
            rel_path = m_img.group(1)
            img_path = PAPER_DIR / rel_path
            if img_path.exists():
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(2)
                w_cm = 15.2 if 'screenshots' in rel_path else 14.8
                p.add_run().add_picture(str(img_path), width=Cm(w_cm))
                img_count += 1
            else:
                print(f'警告: 未找到图片 {img_path}')
            i += 1
            continue

        # 二级标题 (章标题 / 摘要 / 参考文献 / 附录)
        if s.startswith('## '):
            txt = s[3:].strip()
            in_refs = '参考文献' in txt
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            if txt.startswith('第 ') or txt in ('参考文献（GB/T 7714-2015）', '附录：自动化验证证明与成果清单'):
                p.paragraph_format.keep_with_next = True
            r = p.add_run(txt)
            set_run_font(r, cn_font='SimHei', size_pt=14, bold=True, color=NAVY)
            i += 1
            continue

        # 三级标题 (节标题)
        if s.startswith('### '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(9)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(s[4:].strip())
            set_run_font(r, cn_font='SimHei', size_pt=11.5, bold=True, color=DARK)
            i += 1
            continue

        # 四级标题 (子节标题)
        if s.startswith('#### '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(s[5:].strip())
            set_run_font(r, cn_font='SimHei', size_pt=10.5, bold=True, color=TEAL)
            i += 1
            continue

        # 居中图题 / 表题
        if s.startswith('**图 ') or s.startswith('**表 '):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2 if s.startswith('**图 ') else 5)
            p.paragraph_format.space_after = Pt(6 if s.startswith('**图 ') else 3)
            if s.startswith('**表 '):
                p.paragraph_format.keep_with_next = True
            add_rich_text(p, s, cn_font='SimHei', size_pt=9.2, color=NAVY if s.startswith('**表 ') else DARK)
            i += 1
            continue

        # 引用块 > ...
        if s.startswith('> '):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.25
            add_rich_text(p, s[2:].strip(), cn_font='SimSun', size_pt=9.3, color=GRAY)
            i += 1
            continue

        # 参考文献悬挂缩进
        if in_refs and re.match(r'^\[\d+\]', s):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1.8)
            p.paragraph_format.line_spacing = 1.2
            add_rich_text(p, s, cn_font='SimSun', size_pt=9.2, color=DARK)
            i += 1
            continue

        # 列表项
        if re.match(r'^(\d+\.|-)\s+', s):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.28
            add_rich_text(p, s, cn_font='SimSun', size_pt=10.2, color=DARK)
            i += 1
            continue

        # 普通正文段落
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(3.5)
        p.paragraph_format.line_spacing = 1.3
        if not s.startswith('**关键词**') and not s.startswith('**Keywords**') and not s.startswith('*('):
            p.paragraph_format.first_line_indent = Cm(0.74)
        add_rich_text(p, s, cn_font='SimSun', size_pt=10.2 if not s.startswith('*(') else 9.0, color=GRAY if s.startswith('*(') else DARK)
        i += 1

    doc.save(DOCX_PATH)
    print(f'已生成竞赛说明书 Word: {DOCX_PATH} ({DOCX_PATH.stat().st_size / 1024:.1f} KB)')
    print(f'  段落数: {len(doc.paragraphs)} | 三线表: {tbl_count} | 嵌入图片: {img_count}')


if __name__ == '__main__':
    build_docx()
