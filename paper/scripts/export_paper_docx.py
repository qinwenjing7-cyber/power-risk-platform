"""
将 paper/学术论文初稿.md 一键导出为符合中文电力核心期刊规范的 Word (.docx)
并自动尝试调用 Microsoft Word / LibreOffice 转换为 PDF。

排版规范:
  · A4 页面，上下左右边距 2.4 cm
  · 中文正文宋体 (SimSun) 五号 (10.5pt)，英文/数字 Times New Roman，1.25 倍行距
  · 标题黑体 (SimHei) 加粗
  · 全部表格自动渲染为标准学术「三线表」（顶/底 1.5pt，表头分隔 0.75pt，无竖线）
  · 嵌入全部 6 张 300 DPI 高清科研配图（居中 14.8 cm 宽）
  · 参考文献采用悬挂缩进 GB/T 7714 格式

用法: python paper/scripts/export_paper_docx.py
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

sys.stdout.reconfigure(encoding='utf-8')

PAPER_DIR = Path(__file__).resolve().parent.parent
MD_PATH = PAPER_DIR / 'EI期刊投稿论文_完整稿.md'
DOCX_PATH = PAPER_DIR / '极端气象下高比例新能源电力系统供需双维风险评估与源网荷储低碳协同策略研究.docx'
PDF_PATH = PAPER_DIR / '极端气象下高比例新能源电力系统供需双维风险评估与源网荷储低碳协同策略研究.pdf'


def set_run_font(run, cn_font='SimSun', en_font='Times New Roman', size_pt=10.5, bold=False, italic=False, color=None):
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


def clean_latex_inline(text: str) -> str:
    """将简单 LaTeX 数学片段转为可读学术 Unicode/纯文本表达"""
    t = text
    # 剥离 \tag{...} 单独处理
    t = re.sub(r'\\text\{([^}]*)\}', r'\1', t)
    t = re.sub(r'\\mathrm\{([^}]*)\}', r'\1', t)
    t = re.sub(r'\\mathbf\{([^}]*)\}', r'\1', t)
    t = re.sub(r'\\left|\\right|\\big|\\Big|\\!|\\quad|\\qquad|\\,', ' ', t)
    repl = [
        (r'\\times', '×'), (r'\\cdot', '·'), (r'\\le', '≤'), (r'\\ge', '≥'),
        (r'\\sim', '~'), (r'\\approx', '≈'), (r'\\sum', '∑'), (r'\\max', 'max'),
        (r'\\min', 'min'), (r'\\exp', 'exp'), (r'\\cos', 'cos'), (r'\\sin', 'sin'),
        (r'\\tanh', 'tanh'), (r'\\in', '∈'), (r'\\circ', '°'), (r'\\alpha', 'α'),
        (r'\\beta', 'β'), (r'\\gamma', 'γ'), (r'\\delta', 'δ'), (r'\\Delta', 'Δ'),
        (r'\\eta', 'η'), (r'\\theta', 'θ'), (r'\\lambda', 'λ'), (r'\\rho', 'ρ'),
        (r'\\tau', 'τ'), (r'\\bar\{P\}_L', 'P̄_L'), (r'\\bar\{v\}', 'v̄'),
        (r'\^\\circ\\text\{C\}', '°C'), (r'\^\\circ', '°'),
        (r'\\dfrac', 'frac'), (r'\\frac', 'frac'),
    ]
    for pat, val in repl:
        t = re.sub(pat, val, t)
    # 简单处理 frac{a}{b} -> (a)/(b)
    for _ in range(3):
        t = re.sub(r'frac\{([^{}]+)\}\{([^{}]+)\}', r'(\1)/(\2)', t)
    t = re.sub(r'\\begin\{cases\}', '{ ', t)
    t = re.sub(r'\\end\{cases\}', ' }', t)
    t = t.replace('\\\\[8pt]', ';  ').replace('\\\\[4pt]', ';  ').replace('\\\\', ';  ')
    t = t.replace('&', ' ')
    t = t.replace('{', '').replace('}', '').replace('\\', '')
    t = re.sub(r'\s{2,}', ' ', t)
    return t.strip()


def add_rich_text(paragraph, text: str, cn_font='SimSun', en_font='Times New Roman', size_pt=10.5, default_bold=False, color=None):
    """解析行内 **粗体** 与 $公式$"""
    tokens = re.split(r'(\*\*.*?\*\*|\$[^$]+\$)', text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**'):
            r = paragraph.add_run(tok[2:-2])
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, bold=True, color=color)
        elif tok.startswith('$') and tok.endswith('$'):
            r = paragraph.add_run(clean_latex_inline(tok[1:-1]))
            set_run_font(r, cn_font=cn_font, en_font='Cambria Math', size_pt=size_pt, bold=default_bold, italic=True, color=color)
        else:
            r = paragraph.add_run(tok)
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, bold=default_bold, color=color)


def apply_three_line_table(table) -> None:
    """应用标准学术三线表样式（顶底 1.5pt，表头下 0.75pt，无竖线）"""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideH w:val="none"/>'
        '<w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    old = tblPr.find(qn('w:tblBorders'))
    if old is not None:
        tblPr.remove(old)
    tblPr.append(borders)

    # 表头底线 0.75pt
    if len(table.rows) > 0:
        for cell in table.rows[0].cells:
            tcPr = cell._tc.get_or_add_tcPr()
            tcBorders = parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                '</w:tcBorders>'
            )
            tcPr.append(tcBorders)
            shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F2F5F9"/>')
            tcPr.append(shading)


def add_markdown_table(doc: Document, table_lines: list[str]) -> None:
    rows = []
    for line in table_lines:
        stripped = line.strip().strip('|')
        cells = [c.strip() for c in stripped.split('|')]
        # 跳过分隔行 |---|---:|
        if all(re.fullmatch(r':?-+:?', c) for c in cells if c):
            continue
        rows.append(cells)
    if not rows:
        return

    ncols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True

    for ri, row in enumerate(rows):
        for ci in range(ncols):
            txt = row[ci] if ci < len(row) else ''
            cell = tbl.cell(ri, ci)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.08
            add_rich_text(p, txt, cn_font='SimSun', en_font='Times New Roman',
                          size_pt=7.8 if ncols >= 9 else 8.6, default_bold=(ri == 0))

    apply_three_line_table(tbl)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def build_docx() -> None:
    md_text = MD_PATH.read_text(encoding='utf-8')
    lines = md_text.splitlines()

    doc = Document()
    # A4 页面设置
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.4)
        sec.bottom_margin = Cm(2.4)
        sec.left_margin = Cm(2.3)
        sec.right_margin = Cm(2.3)

    # 设置默认正文样式
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(10.5)
    normal_style._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')

    # 页眉页脚（页码）
    header = doc.sections[0].header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = hp.add_run('极端气象下高比例新能源电力系统供需双维风险评估与源-网-荷-储低碳协同策略研究')
    set_run_font(hr, cn_font='SimSun', size_pt=8.5, color=(110, 110, 110))

    footer = doc.sections[0].footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fldSimple = OxmlElement('w:fldSimple')
    fldSimple.set(qn('w:instr'), 'PAGE')
    fp._p.append(fldSimple)

    in_refs = False
    i = 0
    while i < len(lines):
        raw = lines[i].rstrip()
        s = raw.strip()

        if not s or s == '---':
            i += 1
            continue

        # 表格块
        if s.startswith('|'):
            tbl_block = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                tbl_block.append(lines[i])
                i += 1
            add_markdown_table(doc, tbl_block)
            continue

        # 图片 ![alt](path)
        m_img = re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)', s)
        if m_img:
            img_rel = m_img.group(2)
            img_path = PAPER_DIR / img_rel
            if img_path.exists():
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(2)
                p.add_run().add_picture(str(img_path), width=Cm(15.2))
            i += 1
            continue

        # 块级公式 $$...$$
        if s.startswith('$$') and s.endswith('$$'):
            inner = s[2:-2].strip()
            m_tag = re.search(r'\\tag\{([^}]+)\}', inner)
            tag = f'({m_tag.group(1)})' if m_tag else ''
            inner = re.sub(r'\\tag\{[^}]+\}', '', inner).strip()
            eq_text = clean_latex_inline(inner)

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            r_eq = p.add_run(f'    {eq_text}')
            set_run_font(r_eq, cn_font='SimSun', en_font='Cambria Math', size_pt=9.6, italic=True)
            if tag:
                r_tag = p.add_run(f'        {tag}')
                set_run_font(r_tag, en_font='Times New Roman', size_pt=9.6, bold=False)
            i += 1
            continue

        # 一级标题（论文大标题）
        if s.startswith('# '):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.25
            r = p.add_run(s[2:].strip())
            set_run_font(r, cn_font='SimHei', en_font='Times New Roman', size_pt=16, bold=True)
            i += 1
            continue

        # 二级标题
        if s.startswith('## '):
            title_txt = s[3:].strip()
            if '参考文献' in title_txt:
                in_refs = True
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(5)
            r = p.add_run(title_txt)
            set_run_font(r, cn_font='SimHei', en_font='Times New Roman', size_pt=12.5, bold=True, color=(20, 50, 90))
            i += 1
            continue

        # 三级标题
        if s.startswith('### '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(s[4:].strip())
            set_run_font(r, cn_font='SimHei', en_font='Times New Roman', size_pt=11, bold=True)
            i += 1
            continue

        # 引用块 > ...
        if s.startswith('> '):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.line_spacing = 1.2
            add_rich_text(p, s[2:].strip(), cn_font='SimSun', size_pt=9.2, color=(70, 70, 70))
            i += 1
            continue

        # 居中图题 / 表题 / 英文标题
        if (s.startswith('**图 ') or s.startswith('**Fig.') or
                s.startswith('**表 ') or s.startswith('**Table ') or
                s.startswith('**Dual-Dimensional')):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            is_en_title = s.startswith('**Dual-Dimensional')
            p.paragraph_format.space_before = Pt(2 if not is_en_title else 0)
            p.paragraph_format.space_after = Pt(6 if s.startswith('**Fig.') else (3 if not is_en_title else 8))
            add_rich_text(
                p, s, cn_font='SimHei' if not is_en_title else 'Times New Roman',
                size_pt=11.0 if is_en_title else 9.0,
            )
            i += 1
            continue

        # 参考文献悬挂缩进
        if in_refs and re.match(r'^\[\d+\]', s):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.line_spacing = 1.15
            add_rich_text(p, s, cn_font='SimSun', size_pt=9.0)
            i += 1
            continue

        # 列表项
        if re.match(r'^(\d+\.|-)\s+', s):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.line_spacing = 1.25
            add_rich_text(p, s, cn_font='SimSun', size_pt=10.0)
            i += 1
            continue

        # 普通正文段落
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.28
        if not s.startswith('**关键词**') and not s.startswith('**Keywords**'):
            p.paragraph_format.first_line_indent = Cm(0.74)
        add_rich_text(p, s, cn_font='SimSun', size_pt=10.0)
        i += 1

    doc.save(DOCX_PATH)
    print(f'已生成 Word 文档: {DOCX_PATH} ({DOCX_PATH.stat().st_size / 1024:.1f} KB)')


def try_convert_pdf() -> bool:
    """尝试使用 LibreOffice 或 Microsoft Word COM 自动转换 PDF"""
    soffice = shutil.which('soffice') or shutil.which('libreoffice')
    if soffice:
        try:
            subprocess.run(
                [soffice, '--headless', '--convert-to', 'pdf', '--outdir', str(PAPER_DIR), str(DOCX_PATH)],
                check=True, timeout=120, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            if PDF_PATH.exists():
                print(f'已通过 LibreOffice 导出 PDF: {PDF_PATH} ({PDF_PATH.stat().st_size / 1024:.1f} KB)')
                return True
        except Exception as e:
            print(f'LibreOffice 转换失败: {e}')

    # 尝试 PowerShell Word COM
    ps_script = (
        f"$word = New-Object -ComObject Word.Application; "
        f"$word.Visible = $false; "
        f"$doc = $word.Documents.Open('{DOCX_PATH}'); "
        f"$doc.SaveAs([ref]'{PDF_PATH}', [ref]17); "
        f"$doc.Close(); $word.Quit()"
    )
    try:
        res = subprocess.run(
            ['powershell', '-NoProfile', '-Command', ps_script],
            timeout=120, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        if res.returncode == 0 and PDF_PATH.exists():
            print(f'已通过 Word COM 导出 PDF: {PDF_PATH} ({PDF_PATH.stat().st_size / 1024:.1f} KB)')
            return True
    except Exception as e:
        print(f'Word COM 转换不可用: {e}')

    print('未检测到可用的 LibreOffice / Word COM 自动转 PDF 工具，Word (.docx) 已就绪，可用 Word/WPS 一键另存为 PDF。')
    return False


if __name__ == '__main__':
    build_docx()
    try_convert_pdf()
