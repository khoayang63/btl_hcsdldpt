r"""
scripts/build_report2_docx.py — Tạo file Word Báo cáo lần 2 (Yêu cầu 3, 4, 5)
chuẩn mẫu bìa PTIT từ Báo cáo lần 1, lề Trái 3 cm · Trên/Dưới/Phải 2 cm,
nhúng sơ đồ ERD & Sơ đồ khối kiến trúc (300 DPI), công thức STIX sắc nét,
khung mã nguồn và bảng biểu chuẩn học thuật.

Chạy: .\venv\Scripts\python.exe scripts\build_report2_docx.py
"""

import glob
import os
import re
import sys
import zipfile

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Rectangle

import docx
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
from scripts.omml_math import latex_to_omath

REPORT_DIR = os.path.join(PROJECT_ROOT, "report")
MD_PATH = os.path.join(REPORT_DIR, "BAO_CAO_LAN_2_YEU_CAU_3_4_5.md")
OUT_DOCX = os.path.join(REPORT_DIR, "Báo_cáo_CSDL_ĐPT_yêu_cầu_3_4_lop2_nhom1.docx")
DIAG_DIR = os.path.join(PROJECT_ROOT, "temp", "report2_assets")
os.makedirs(DIAG_DIR, exist_ok=True)

plt.rcParams["font.family"] = "Times New Roman"


# =========================================================================
# 1. VẼ 2 SƠ ĐỒ PUBLICATION-GRADE (300 DPI): ERD & SƠ ĐỒ KHỐI HỆ THỐNG
# =========================================================================

def generate_erd_diagram(out_path):
    """Vẽ Sơ đồ quan hệ thực thể (ERD) 3 bảng SQLite 3NF."""
    fig, ax = plt.subplots(figsize=(11.5, 5.8), dpi=300)
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0, 5.8)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    def draw_entity(x, y, w, h, title, subtitle, fields, header_bg="#1E3A5F"):
        # Outer box
        box = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.10",
            facecolor="#FFFFFF", edgecolor="#334155", linewidth=1.3,
        )
        ax.add_patch(box)
        # Header bar
        hdr_h = 0.62
        hdr = FancyBboxPatch(
            (x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.04,rounding_size=0.10",
            facecolor=header_bg, edgecolor="#334155", linewidth=1.2,
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="center",
                fontsize=10.5, fontweight="bold", color="white")
        ax.text(x + w / 2, y + h - 0.46, subtitle, ha="center", va="center",
                fontsize=7.5, color="#CBD5E1")
        # Fields
        cur_y = y + h - hdr_h - 0.22
        step = (h - hdr_h - 0.18) / max(len(fields), 1)
        for key_tag, fname, ftype in fields:
            tag_color = "#B45309" if "PK" in key_tag else ("#1D4ED8" if "FK" in key_tag else "#64748B")
            if key_tag:
                ax.text(x + 0.12, cur_y, key_tag, ha="left", va="center",
                        fontsize=7.2, fontweight="bold", color=tag_color)
            ax.text(x + 0.62, cur_y, fname, ha="left", va="center",
                    fontsize=8.0, fontweight=("bold" if key_tag else "normal"), color="#0F172A")
            ax.text(x + w - 0.12, cur_y, ftype, ha="right", va="center",
                    fontsize=7.3, color="#475569", family="monospace")
            cur_y -= step

    draw_entity(
        0.2, 1.35, 3.1, 3.65, "SPECIES", "Danh mục 8 loài (3NF)",
        [
            ("PK", "code", "TEXT"),
            ("", "name_vi", "TEXT"),
            ("", "name_en", "TEXT"),
            ("", "scientific_name", "TEXT"),
            ("", "family", "TEXT"),
            ("", "leaf_shape", "TEXT"),
            ("", "margin_type", "TEXT"),
            ("", "venation_type", "TEXT"),
        ],
        header_bg="#1E3A5F",
    )

    draw_entity(
        3.95, 0.70, 3.35, 4.75, "LEAVES", "1.200 Đối tượng Ảnh lá",
        [
            ("PK", "leaf_id", "TEXT"),
            ("", "new_name", "TEXT"),
            ("", "original_name", "TEXT"),
            ("FK", "species_code", "TEXT [IDX]"),
            ("", "source", "TEXT"),
            ("", "width_px", "INTEGER (256)"),
            ("", "height_px", "INTEGER (256)"),
            ("", "file_format", "TEXT (JPEG)"),
            ("", "image_path", "TEXT"),
            ("", "mask_path", "TEXT"),
            ("", "created_at", "TEXT (UTC)"),
        ],
        header_bg="#0F5132",
    )

    draw_entity(
        7.95, 0.35, 3.35, 5.20, "LEAF_FEATURES", "5 BLOB · 5 JSON · 17 REAL",
        [
            ("PK/FK", "leaf_id", "CASCADE"),
            ("", "core_16d_blob / json", "16D (64B)"),
            ("", "lbp_59d_blob / json", "59D (236B)"),
            ("", "hog_1764d_blob / stats", "1764D (7KB)"),
            ("", "hue_hist_180d_blob/json", "180D (720B)"),
            ("", "rgb_hist_96d_blob/json", "96D (384B)"),
            ("", "pca_x, pca_y, pca_z", "REAL (3D)"),
            ("", "color_h/s/v_mean, std", "6 REAL [IDX]"),
            ("", "aspect, circ, sol, ext", "4 REAL [IDX]"),
            ("", "eccentricity", "REAL"),
            ("", "glcm (6 chỉ số)", "6 REAL"),
        ],
        header_bg="#3B1D60",
    )

    # Connector 1: SPECIES (1) -> (N) LEAVES
    arr1 = FancyArrowPatch((3.34, 3.45), (3.91, 3.45), arrowstyle="-|>",
                           mutation_scale=13, linewidth=1.6, color="#334155")
    ax.add_patch(arr1)
    ax.text(3.62, 3.72, "1 : N", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1E3A5F")
    ax.text(3.62, 3.22, "has", ha="center", va="center", fontsize=7.5, style="italic", color="#475569")

    # Connector 2: LEAVES (1) -> (1) LEAF_FEATURES
    arr2 = FancyArrowPatch((7.34, 3.45), (7.91, 3.45), arrowstyle="-|>",
                           mutation_scale=13, linewidth=1.6, color="#334155")
    ax.add_patch(arr2)
    ax.text(7.62, 3.72, "1 : 1", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#0F5132")
    ax.text(7.62, 3.22, "CASCADE", ha="center", va="center", fontsize=7.0, style="italic", color="#475569")

    ax.text(5.75, 0.08, "Chỉ mục B-Tree: idx_leaves_species(species_code) · idx_features_circ(circularity) · idx_features_hue(color_h_mean)",
            ha="center", va="center", fontsize=8.0, color="#334155",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#F1F5F9", edgecolor="#CBD5E1"))

    plt.tight_layout(pad=0.2)
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def generate_architecture_diagram(out_path):
    """Vẽ Sơ đồ khối (Flowchart chuẩn ISO/ANSI: Terminal, Input/Output, Process, Decision)."""
    fig, ax = plt.subplots(figsize=(10.5, 13.4), dpi=300)
    ax.set_xlim(0.0, 12.0)
    ax.set_ylim(0.0, 16.6)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    FILL = "#4472C4"
    EDGE = "#2F5597"
    ARROW_C = "#4472C4"
    FONT = "Times New Roman"

    def draw_terminal(cx, cy, w, h, text):
        box = FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle="round,pad=0.02,rounding_size=0.28",
            facecolor=FILL, edgecolor=EDGE, linewidth=1.5,
        )
        ax.add_patch(box)
        ax.text(cx, cy, text, ha="center", va="center", fontsize=11.0,
                fontweight="bold", color="white", family=FONT)

    def draw_io(cx, cy, w, h, text, slant=0.38):
        x0, x1 = cx - w / 2, cx + w / 2
        y0, y1 = cy - h / 2, cy + h / 2
        pts = [(x0 + slant, y1), (x1 + slant, y1), (x1 - slant, y0), (x0 - slant, y0)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=FILL, edgecolor=EDGE, linewidth=1.5))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=9.8,
                color="white", family=FONT, linespacing=1.28)

    def draw_process(cx, cy, w, h, text, fontsize=9.6):
        ax.add_patch(Rectangle(
            (cx - w / 2, cy - h / 2), w, h,
            facecolor=FILL, edgecolor=EDGE, linewidth=1.5,
        ))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=fontsize,
                color="white", family=FONT, linespacing=1.28)

    def draw_decision(cx, cy, w, h, text):
        pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=FILL, edgecolor=EDGE, linewidth=1.5))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=9.6,
                color="white", family=FONT, linespacing=1.25)

    def draw_arrow(pts):
        """Vẽ đường gấp khúc vuông góc theo danh sách điểm [(x,y), ...] có mũi tên ở đoạn cuối."""
        if len(pts) > 2:
            xs = [p[0] for p in pts[:-1]]
            ys = [p[1] for p in pts[:-1]]
            ax.plot(xs, ys, color=ARROW_C, linewidth=1.5, solid_capstyle="butt")
        p1, p2 = pts[-2], pts[-1]
        ax.add_patch(FancyArrowPatch(
            p1, p2, arrowstyle="-|>", mutation_scale=13,
            linewidth=1.5, color=ARROW_C, shrinkA=0, shrinkB=0,
        ))

    def branch_label(x, y, text):
        ax.text(x, y, text, ha="center", va="center", fontsize=9.8,
                fontweight="bold", color="#0F172A", family=FONT)

    cx = 5.8

    # 1. Bắt đầu
    draw_terminal(cx, 15.95, 3.0, 0.72, "Bắt đầu")

    # 2. Nhập ảnh & tham số
    draw_io(cx, 14.62, 5.4, 0.96, "Nhập ảnh lá truy vấn & tham số\n(Bộ đặc trưng, Độ đo khoảng cách, Top-K)")
    draw_arrow([(cx, 15.59), (cx, 15.10)])

    # 3. Chuẩn hóa 256x256 & Tách nền
    draw_process(cx, 13.12, 6.2, 0.96, "Chuẩn hóa ảnh 256×256 (bảo toàn tỷ lệ, đệm nền trung vị)\n& Tách nền tạo mặt nạ nhị phân (BiRefNet_lite / Otsu)")
    draw_arrow([(cx, 14.14), (cx, 13.60)])

    # 4. Trích rút 7 đặc trưng
    draw_process(cx, 11.62, 6.4, 0.96, "Trích rút 7 đặc trưng thị giác (HSV 6D, Hue 180D, RGB 96D,\nShape 4D, HOG 1764D, GLCM 6D, Uniform LBP 59D)")
    draw_arrow([(cx, 12.64), (cx, 12.10)])

    # 5. Decision 1: Bộ Vector hay Histogram?
    draw_decision(cx, 9.95, 4.3, 1.32, "Chọn bộ Vector\n(không phải Histogram)?")
    draw_arrow([(cx, 11.14), (cx, 10.61)])

    # Nhánh Đúng (xuống): Z-Score + Block L2 (+ PCA)
    draw_process(cx, 8.22, 6.2, 0.96, "Chuẩn hóa Z-Score (μ, σ) & Cân bằng khối Block L2-Norm\n(Chiếu giảm chiều PCA 225D nếu chọn Bộ 2C)")
    draw_arrow([(cx, 9.29), (cx, 8.70)])
    branch_label(cx - 0.55, 8.98, "Đúng")

    # Nhánh Sai (phải): Giữ phân bố Histogram
    draw_process(10.25, 9.95, 2.7, 0.92, "Dùng phân bố chuẩn hóa\nHue 180D / RGB 96D", fontsize=9.1)
    draw_arrow([(cx + 2.15, 9.95), (8.90, 9.95)])
    branch_label(8.42, 10.22, "Sai")

    # 6. Nạp CSDL & Tính khoảng cách Top-K
    draw_process(cx, 6.72, 6.2, 0.96, "Nạp chỉ mục 1.200 ảnh (SQLite + feature_cache.npz),\ntính khoảng cách & xếp hạng Top-K giảm dần")
    draw_arrow([(cx, 7.74), (cx, 7.20)])
    # Hợp nhánh Histogram vào Khối 6
    draw_arrow([(10.25, 9.49), (10.25, 6.72), (cx + 3.10, 6.72)])

    # 7. Decision 2: Kiểm định OOD (khớp chính xác _assess_ood trong src/search_engine.py)
    draw_decision(cx, 5.05, 4.5, 1.32, "r > 1.25 hoặc\n(r > 1.0 & đồng thuận ≤ 40%)?")
    draw_arrow([(cx, 6.24), (cx, 5.71)])

    # Nhánh Đúng (phải): Gắn nhãn OOD
    draw_process(10.35, 5.05, 2.6, 0.90, "Gắn nhãn OOD\n(Loài ngoài CSDL)", fontsize=9.2)
    draw_arrow([(cx + 2.25, 5.05), (9.05, 5.05)])
    branch_label(8.52, 5.32, "Đúng")

    # 8. Decision 3: Kiểm định độ tin cậy (r <= 0.90 & đồng thuận > 40%?)
    draw_decision(cx, 3.30, 4.2, 1.26, "r ≤ 0.90 và\nđồng thuận > 40%?")
    draw_arrow([(cx, 4.39), (cx, 3.93)])
    branch_label(cx - 0.45, 4.18, "Sai")

    # Nhánh Đúng (trái): Khớp tin cậy
    draw_process(1.55, 3.30, 2.7, 0.90, "Gắn nhãn Khớp tin cậy\n(known)", fontsize=9.3)
    draw_arrow([(cx - 2.10, 3.30), (2.90, 3.30)])
    branch_label(3.32, 3.57, "Đúng")

    # 9. Hiển thị kết quả (Output)
    draw_io(cx, 1.70, 5.4, 0.94, "Hiển thị Top-K ảnh tương đồng,\nkết quả trung gian & trạng thái OOD")
    # Nhánh Sai từ Decision 3 (xuống thẳng Output với nhãn Cần kiểm chứng)
    draw_arrow([(cx, 2.67), (cx, 2.17)])
    branch_label(cx + 1.38, 2.43, "Sai (Cần kiểm chứng)")

    # Hợp nhánh OOD (phải) và Khớp tin cậy (trái) vào Output
    draw_arrow([(10.35, 4.60), (10.35, 1.70), (cx + 2.70, 1.70)])
    draw_arrow([(1.55, 2.85), (1.55, 1.70), (cx - 2.70, 1.70)])

    # 10. Kết thúc
    draw_terminal(cx, 0.55, 3.0, 0.72, "Kết thúc")
    draw_arrow([(cx, 1.23), (cx, 0.91)])

    plt.tight_layout(pad=0.15)
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# =========================================================================
# 2. HELPER ĐỊNH DẠNG WORD (NATIVE OMML, BORDERS, SMART TABLE WIDTHS)
# =========================================================================

def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def set_table_borders(table, color="888888", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_row_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))


def add_formatted_runs(paragraph, text, base_size=13, base_font="Times New Roman", force_bold=False, force_italic=False):
    """Phân tích **bold**, *italic*, `code`, $inline math$ và ghi run sạch vào đoạn văn."""
    text = text.replace("<br/>", "\n").replace("<br>", "\n")
    token_re = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\$[^$]+\$)")
    pos = 0
    for m in token_re.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            r.font.name = base_font
            r.font.size = Pt(base_size)
            if force_bold:
                r.bold = True
            if force_italic:
                r.italic = True
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            add_formatted_runs(paragraph, tok[2:-2], base_size=base_size, base_font=base_font, force_bold=True, force_italic=force_italic)
        elif tok.startswith("*") and tok.endswith("*"):
            add_formatted_runs(paragraph, tok[1:-1], base_size=base_size, base_font=base_font, force_bold=force_bold, force_italic=True)
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Times New Roman"
            r.font.size = Pt(max(base_size - 0.5, 10))
            r.font.color.rgb = RGBColor(30, 58, 138)
            if force_bold:
                r.bold = True
            if force_italic:
                r.italic = True
        elif tok.startswith("$") and tok.endswith("$"):
            omath_el = latex_to_omath(tok[1:-1], display=False, size_pt=base_size)
            paragraph._p.append(omath_el)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.name = base_font
        r.font.size = Pt(base_size)
        if force_bold:
            r.bold = True
        if force_italic:
            r.italic = True


def add_code_box(doc, code_lines, lang="python"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="CBD5E1", sz="6", val="single")
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(16.0)
    set_cell_shading(cell, "F8FAFC")
    set_cell_margins(cell, top=80, bottom=80, left=140, right=120)
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run("\n".join(code_lines))
    r.font.name = "Consolas"
    r.font.size = Pt(9.0)
    r.font.color.rgb = RGBColor(15, 23, 42)
    rPr = r._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), "Consolas")

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_placeholder_box(doc, label_text):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="94A3B8", sz="8", val="dashed")
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(15.6)
    set_cell_shading(cell, "F8FAFC")
    set_cell_margins(cell, top=220, bottom=220, left=180, right=180)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(label_text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)
    r.italic = True
    r.font.color.rgb = RGBColor(71, 85, 105)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)


def _strip_md_len(text):
    s = re.sub(r"\$[^$]+\$", "MATH", text)
    s = s.replace("**", "").replace("*", "").replace("`", "").replace("<br/>", " ").replace("<br>", " ")
    return len(s.strip())


def _compute_col_widths_cm(parsed, total_cm=16.0):
    """Tính độ rộng từng cột (cm) hợp lý, tổng đúng 16.0 cm, không để cột nào bị co dúm chữ."""
    ncols = len(parsed[0])
    headers = [h.replace("**", "").replace("`", "").strip().lower() for h in parsed[0]]

    # Ưu tiên đặt độ rộng tối thiểu theo ngữ nghĩa tiêu đề cột
    min_w = []
    weights = []
    for c_idx in range(ncols):
        hdr = headers[c_idx]
        col_texts = [r[c_idx] if c_idx < len(r) else "" for r in parsed]
        max_len = max((_strip_md_len(t) for t in col_texts), default=4)
        avg_len = sum(_strip_md_len(t) for t in col_texts[1:]) / max(len(col_texts) - 1, 1)

        if hdr in ("stt", "#", "hạng"):
            mw, wt = 1.15, 0.5
        elif hdr in ("mã",):
            mw, wt = 1.35, 0.6
        elif hdr in ("p@1", "p@3", "p@5", "map@5", "nhóm"):
            mw, wt = 1.45, 0.8
        elif "khối / module" in hdr or "thành phần" in hdr or "phân hệ" in hdr:
            mw, wt = 2.70, 2.2
        elif "tệp mã nguồn" in hdr or "api phục vụ" in hdr or "công cụ" in hdr:
            mw, wt = 3.05, 2.4
        elif "quy đổi" in hdr or "công thức" in hdr:
            mw, wt = 4.65, 3.6
        elif hdr in ("độ đo", "leaf_id", "loài cây", "loài lá cây", "đặc trưng"):
            mw, wt = 2.20, 1.5
        elif "phạm vi" in hdr:
            mw, wt = 2.65, 1.0
        elif hdr.startswith("d_") or "dist" in hdr or "tương đồng" in hdr or "raw" in hdr or "z-score" in hdr or "mean" in hdr or "std" in hdr:
            mw, wt = 1.38, 0.9
        else:
            mw = max(1.4, min(2.6, max_len * 0.12))
            wt = max(1.0, min(6.0, (avg_len ** 0.72) * 0.45))
        min_w.append(mw)
        weights.append(wt)

    sum_min = sum(min_w)
    if sum_min >= total_cm:
        scale = total_cm / sum_min
        return [round(w * scale, 2) for w in min_w]

    rem = total_cm - sum_min
    sum_wt = sum(weights) or 1.0
    widths = [min_w[i] + rem * (weights[i] / sum_wt) for i in range(ncols)]
    # Hiệu chỉnh làm tròn sao cho tổng khớp đúng total_cm
    widths = [round(w, 2) for w in widths]
    diff = round(total_cm - sum(widths), 2)
    widths[-1] = round(widths[-1] + diff, 2)
    return widths


def _set_table_fixed_widths(tbl, widths_cm):
    """Ép Word tuân thủ đúng độ rộng từng cột (tblLayout=fixed + tblW + tblGrid + tcW)."""
    total_dxa = int(round(sum(widths_cm) * 567))
    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    tblGrid = tbl._tbl.find(qn("w:tblGrid"))
    if tblGrid is not None:
        tbl._tbl.remove(tblGrid)
    new_grid = OxmlElement("w:tblGrid")
    for w_cm in widths_cm:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(round(w_cm * 567))))
        new_grid.append(gc)
    tblPr.addnext(new_grid)

    for row in tbl.rows:
        for c_idx, w_cm in enumerate(widths_cm):
            cell = row.cells[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(round(w_cm * 567))}" w:type="dxa"/>'))


def _split_md_table_row(line):
    """Tách cột bảng Markdown theo '|', KHÔNG cắt nhầm dấu '|' hoặc '\\|' bên trong công thức $...$."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells = []
    buf = []
    in_math = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "$" and (i == 0 or s[i - 1] != "\\"):
            in_math = not in_math
            buf.append(ch)
        elif ch == "|" and not in_math and (i == 0 or s[i - 1] != "\\"):
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def add_md_table(doc, rows_raw):
    """Chuyển bảng Markdown thành bảng Word chuẩn PTIT (header #D9D9D9, cột rộng chuẩn 16cm)."""
    parsed = []
    alignments = []
    for idx, line in enumerate(rows_raw):
        cells = _split_md_table_row(line)
        if idx == 1 and all(re.match(r"^:?-{1,}:?$", c) for c in cells):
            for c in cells:
                if c.startswith(":") and c.endswith(":"):
                    alignments.append(WD_ALIGN_PARAGRAPH.CENTER)
                elif c.endswith(":"):
                    alignments.append(WD_ALIGN_PARAGRAPH.RIGHT)
                else:
                    alignments.append(WD_ALIGN_PARAGRAPH.LEFT)
            continue
        parsed.append(cells)

    if not parsed:
        return
    ncols = len(parsed[0])
    widths_cm = _compute_col_widths_cm(parsed, total_cm=16.0)

    tbl = doc.add_table(rows=len(parsed), cols=ncols)
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, color="888888", sz="4", val="single")

    has_math = any("$" in cell for row in parsed for cell in row)
    font_sz = 9.0 if ncols >= 9 else (10.0 if (ncols >= 6 or has_math) else 11.0)
    for r_idx, row_vals in enumerate(parsed):
        row = tbl.rows[r_idx]
        if r_idx == 0:
            set_row_header(row)
        else:
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_idx in range(ncols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=55, bottom=55, left=65, right=65)
            if r_idx == 0:
                set_cell_shading(cell, "D9D9D9")
            elif r_idx % 2 == 0:
                set_cell_shading(cell, "FAFAFA")
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            if r_idx == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif c_idx < len(alignments):
                p.alignment = alignments[c_idx]
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_formatted_runs(p, val, base_size=font_sz, force_bold=(r_idx == 0))

    _set_table_fixed_widths(tbl, widths_cm)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)


# =========================================================================
# 5. CLONE BÌA BÁO CÁO 1 & XÂY DỰNG TOÀN BỘ FILE WORD BÁO CÁO 2
# =========================================================================

def find_report1_template():
    candidates = [x for x in glob.glob(os.path.join(REPORT_DIR, "*lop2_nhom1.docx"))
                  if "~$" not in x and "3_4_5" not in x]
    if not candidates:
        raise FileNotFoundError("Không tìm thấy tệp Báo cáo lần 1 (*lop2_nhom1.docx) làm mẫu bìa.")
    return candidates[0]


def update_cover_and_tasks(doc):
    """Cập nhật 'Báo cáo lần 1' -> 'Báo cáo lần 2' và bảng phân công nhiệm vụ cho Yêu cầu 3, 4, 5."""
    for p in doc.paragraphs[:15]:
        if "Báo cáo lần 1" in p.text:
            for r in p.runs:
                if "1" in r.text:
                    r.text = r.text.replace("Báo cáo lần 1", "Báo cáo lần 2").replace("1", "2")
            break

    # Cập nhật Bảng 1 (index 1): PHÂN CÔNG NHIỆM VỤ NHÓM THỰC HIỆN (Yêu cầu 3, 4, 5)
    if len(doc.tables) >= 2:
        t1 = doc.tables[1]
        tasks_r2 = [
            ("1", "Triển khai tiền xử lý chuẩn hóa 256×256 & tách nền (BiRefNet_lite + Otsu Morphology)", "Dương Đăng Khoa", "15/11/2026"),
            ("2", "Cài đặt trích rút 7 đặc trưng thị giác (HSV, Hue, RGB, Morphology, HOG, GLCM, LBP)", "Ngô Thanh Hải", "18/11/2026"),
            ("3", "Thiết kế và xây dựng hệ CSDL SQLite 3NF (species, leaves, leaf_features) & CRUD", "Dương Đăng Khoa", "21/11/2026"),
            ("4", "Xây dựng chuẩn hóa Z-Score, cân bằng khối Block L2-Norm, chiếu PCA 95% & ngưỡng P95 OOD", "Ngô Thanh Hải", "24/11/2026"),
            ("5", "Triển khai bộ máy tìm kiếm tương đồng Top-K (6 bộ đặc trưng × 6 độ đo khoảng cách)", "Dương Đăng Khoa", "26/11/2026"),
            ("6", "Xây dựng giao diện trực quan minh họa kết quả trung gian (6 tab), đối chiếu 4 tầng & Pipeline Debugger", "Dương Đăng Khoa, Ngô Thanh Hải", "29/11/2026"),
            ("7", "Thực nghiệm đánh giá đầy đủ 23 cấu hình trên 40 ảnh kiểm thử độc lập & kiểm thử tự động 9 nhóm", "Ngô Thanh Hải", "30/11/2026"),
            ("8", "Tổng hợp số liệu trung gian, đánh giá kết quả và hoàn thiện Báo cáo lần 2 (Yêu cầu 3 & 4)", "Dương Đăng Khoa, Ngô Thanh Hải", "01/12/2026"),
        ]
        # Giữ lại dòng header (row 0), xóa các dòng dữ liệu cũ
        while len(t1.rows) > 1:
            t1._tbl.remove(t1.rows[-1]._tr)
        for stt, desc, member, due in tasks_r2:
            row = t1.add_row()
            vals = [stt, desc, member, due]
            for ci, v in enumerate(vals):
                cell = row.cells[ci]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 3) else WD_ALIGN_PARAGRAPH.LEFT
                r = p.add_run(v)
                r.font.name = "Times New Roman"
                r.font.size = Pt(11)


def strip_body_after_toc(doc):
    """Giữ nguyên Bìa (0..10), Phân công & Đánh giá (11..24), Mục lục tự động (25) và sectPr cuối."""
    body = doc.element.body
    children = list(body)
    toc_idx = None
    for idx, ch in enumerate(children):
        if ch.tag.endswith("sdt"):
            toc_idx = idx
            break
    cut_from = (toc_idx + 1) if toc_idx is not None else 26
    for ch in children[cut_from:]:
        if ch.tag.endswith("sectPr"):
            continue
        body.remove(ch)


def enforce_margins_and_auto_toc(doc):
    """Áp dụng chuẩn lề Trái 3 cm · Trên 2 cm · Dưới 2 cm · Phải 2 cm và bật tự cập nhật Mục lục."""
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.0)
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)

    # Gỡ w:updateFields để Microsoft Word không bật hộp thoại cảnh báo khi mở file
    settings_el = doc.settings.element
    for uf in list(settings_el.findall(qn("w:updateFields"))):
        settings_el.remove(uf)


def build_docx():
    erd_png = os.path.join(DIAG_DIR, "diagram_erd.png")
    arch_png = os.path.join(DIAG_DIR, "diagram_architecture.png")
    print("[1/4] Rendering high-DPI ERD and System Architecture diagrams...")
    generate_erd_diagram(erd_png)
    generate_architecture_diagram(arch_png)

    tpl_path = find_report1_template()
    print(f"[2/4] Cloning PTIT template & cover page from: {os.path.basename(tpl_path)}")
    doc = docx.Document(tpl_path)
    update_cover_and_tasks(doc)
    strip_body_after_toc(doc)
    enforce_margins_and_auto_toc(doc)

    # Thêm trang Lời nói đầu ngắn gọn (nối tiếp Báo cáo 1)
    doc.add_page_break()
    p_intro_h = doc.add_paragraph("Lời nói đầu", style="Heading 1")
    p_intro_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    intro_paras = [
        "Tiếp nối Báo cáo lần 1 đã hoàn thành việc xây dựng bộ dữ liệu chuẩn hóa 1.200 ảnh lá cây thuộc 8 loài (kích thước 256 × 256 px, hệ số cân bằng IR = 1.0) cùng thiết kế 7 đặc trưng thị giác thuộc 3 nhóm Màu sắc, Hình dạng và Kết cấu, Báo cáo lần 2 trình bày quá trình triển khai hệ thống Cơ sở dữ liệu và Tìm kiếm ảnh lá cây dựa trên nội dung (CBLIR) ứng với Yêu cầu 3 và Yêu cầu 4 (4a, 4b, 4c) của đề tài.",
        "Nội dung báo cáo trình bày công thức toán học và mã nguồn thực tế (OpenCV, scikit-image, SQLite3) cho từng bước trích rút đặc trưng và quản trị CSDL chuẩn hóa 3NF; kiến trúc tổng thể cùng dữ liệu vào/ra từng khối; minh họa số liệu trung gian của quá trình truy vấn (cả trường hợp lá thuộc 8 loài đã có lẫn ảnh ngoài CSDL — OOD); và kết quả đánh giá thực nghiệm 23 cấu hình trên 40 ảnh kiểm thử độc lập.",
    ]
    for txt in intro_paras:
        p = doc.add_paragraph(style="Body Text Indent")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.25
        add_formatted_runs(p, txt, base_size=13)

    print(f"[3/4] Parsing Markdown content from: {os.path.basename(MD_PATH)}")
    with open(MD_PATH, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    # Bỏ phần tiêu đề/mục lục đầu file MD (bắt đầu từ '# PHẦN I')
    start_idx = 0
    for idx, ln in enumerate(lines):
        if ln.startswith("# PHẦN I"):
            start_idx = idx
            break
    lines = lines[start_idx:]

    eq_counter = 0
    fig_counter = 0
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # Code block or Mermaid diagram
        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            block_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                block_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```

            if lang == "mermaid":
                is_erd = any("erDiagram" in b for b in block_lines)
                img_file = erd_png if is_erd else arch_png
                cap_txt = (
                    "Hình 2. Sơ đồ quan hệ thực thể (ERD) của hệ CSDL SQLite 3NF (species, leaves, leaf_features)"
                    if is_erd
                    else "Hình 3. Sơ đồ khối (Flowchart) quy trình truy vấn ảnh lá tương đồng Top-K & kiểm định OOD"
                )
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(6)
                p_img.paragraph_format.space_after = Pt(2)
                p_img.paragraph_format.keep_with_next = True
                p_img.add_run().add_picture(img_file, width=Cm(15.8 if is_erd else 14.5))
                p_cap = doc.add_paragraph(cap_txt, style="Caption")
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                add_code_box(doc, block_lines, lang=lang)
            continue

        # Display math equation ($$...$$) -> Native Word OMML (<m:oMathPara>)
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            eq_counter += 1
            p_eq = doc.add_paragraph()
            p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_eq.paragraph_format.space_before = Pt(4)
            p_eq.paragraph_format.space_after = Pt(4)
            p_eq._p.append(latex_to_omath(stripped[2:-2], display=True, size_pt=12.5))
            i += 1
            continue

        # Markdown Image embed: ![Caption](relative/or/abs/path.png)
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if m_img:
            caption = m_img.group(1).strip()
            rel_path = m_img.group(2).strip()
            img_abs = os.path.normpath(os.path.join(REPORT_DIR, rel_path)) if not os.path.isabs(rel_path) else rel_path
            if os.path.exists(img_abs):
                from PIL import Image as _PILImage
                with _PILImage.open(img_abs) as _im:
                    iw, ih = _im.size
                max_w_cm = 15.6
                max_h_cm = 17.5
                w_cm = max_w_cm
                h_cm = w_cm * (ih / float(iw))
                if h_cm > max_h_cm:
                    h_cm = max_h_cm
                    w_cm = h_cm * (iw / float(ih))

                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.first_line_indent = Cm(0)
                p_img.paragraph_format.space_before = Pt(6)
                p_img.paragraph_format.space_after = Pt(2)
                p_img.paragraph_format.keep_with_next = True
                p_img.add_run().add_picture(img_abs, width=Cm(w_cm))

                if caption:
                    p_cap = doc.add_paragraph()
                    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_cap.paragraph_format.first_line_indent = Cm(0)
                    p_cap.paragraph_format.space_before = Pt(2)
                    p_cap.paragraph_format.space_after = Pt(8)
                    r_cap = p_cap.add_run(caption)
                    r_cap.italic = True
                    r_cap.font.name = "Times New Roman"
                    r_cap.font.size = Pt(11)
                    r_cap.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
                fig_counter += 1
            else:
                add_placeholder_box(doc, f"[Thiếu tệp ảnh: {rel_path}] {caption}")
            i += 1
            continue

        # Blockquote / Placeholder box (> **[HÌNH ...]**)
        if stripped.startswith(">"):
            quote_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q = lines[i].strip().lstrip(">").strip()
                if q:
                    quote_lines.append(q)
                i += 1
            for q in quote_lines:
                clean_q = q.replace("**", "").replace("`", "")
                if "PLACEHOLDER" in clean_q or "HÌNH" in clean_q:
                    add_placeholder_box(doc, clean_q)
                else:
                    p = doc.add_paragraph(style="Body Text Indent")
                    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                    add_formatted_runs(p, q, base_size=12.5)
            continue

        # Markdown Table
        if stripped.startswith("|") and stripped.endswith("|"):
            tbl_lines = []
            while i < n and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            add_md_table(doc, tbl_lines)
            continue

        # Headings (strip inline markdown backticks so TOC stays crisp)
        def _clean_heading(raw_h):
            return raw_h.replace("`", "").replace("**", "").replace("*", "").strip()

        if stripped.startswith("# "):
            doc.add_page_break()
            p = doc.add_paragraph(_clean_heading(stripped[2:]), style="Heading 1")
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(8)
            i += 1
            continue
        if stripped.startswith("## "):
            p = doc.add_paragraph(_clean_heading(stripped[3:]), style="Heading 2")
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)
            i += 1
            continue
        if stripped.startswith("### "):
            p = doc.add_paragraph(_clean_heading(stripped[4:]), style="Heading 3")
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            i += 1
            continue
        if stripped.startswith("#### "):
            p = doc.add_paragraph(_clean_heading(stripped[5:]), style="Heading 4")
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            i += 1
            continue

        def _smart_align(txt):
            """Tránh căn đều (JUSTIFY) làm giãn chữ xấu trên dòng ngắn hoặc dòng có tên hàm dài."""
            if len(txt) < 115:
                return WD_ALIGN_PARAGRAPH.LEFT
            if re.search(r"`[^`]{18,}`", txt):
                return WD_ALIGN_PARAGRAPH.LEFT
            if txt.startswith(("**Code", "**Giải thích", "**Trọng số", "**Kết quả")):
                return WD_ALIGN_PARAGRAPH.LEFT
            return WD_ALIGN_PARAGRAPH.JUSTIFY

        # Bullet / Numbered list items
        m_bul = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        m_num = re.match(r"^(\s*)(\d+\.)\s+(.*)$", line)
        if m_bul:
            indent_lv = len(m_bul.group(1)) // 2
            p = doc.add_paragraph(style="List Item")
            p.alignment = _smart_align(m_bul.group(2))
            p.paragraph_format.left_indent = Cm(1.27 + indent_lv * 0.55)
            p.paragraph_format.first_line_indent = Cm(-0.42)
            p.paragraph_format.right_indent = Cm(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.2
            add_formatted_runs(p, ("◦ " if indent_lv > 0 else "• ") + m_bul.group(2), base_size=13)
            i += 1
            continue
        if m_num:
            indent_lv = len(m_num.group(1)) // 2
            p = doc.add_paragraph(style="List Item")
            p.alignment = _smart_align(m_num.group(3))
            p.paragraph_format.left_indent = Cm(1.27 + indent_lv * 0.55)
            p.paragraph_format.first_line_indent = Cm(-0.52)
            p.paragraph_format.right_indent = Cm(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.2
            add_formatted_runs(p, f"**{m_num.group(2)}** {m_num.group(3)}", base_size=13)
            i += 1
            continue

        # Regular paragraph
        p = doc.add_paragraph(style="Body Text Indent")
        p.alignment = _smart_align(stripped)
        if p.alignment == WD_ALIGN_PARAGRAPH.LEFT and stripped.startswith(("**Code", "**Giải thích", "**Trọng số", "**Ý nghĩa")):
            p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.25
        add_formatted_runs(p, stripped, base_size=13)
        i += 1

    enforce_times_new_roman(doc)
    print(f"[4/4] Saving Word report ({eq_counter} display OMML equations, 2 diagrams, {fig_counter} screenshots) -> {OUT_DOCX}")
    doc.save(OUT_DOCX)
    prune_unused_media(OUT_DOCX)
    print(f"[DONE] Created: {OUT_DOCX} ({os.path.getsize(OUT_DOCX) / 1024:.1f} KB)")


def enforce_times_new_roman(doc):
    """Chuẩn hóa toàn bộ font chữ trong văn bản, bảng, code và styles sang Times New Roman (giữ Cambria Math cho OMML)."""
    tnr = "Times New Roman"

    def _set_rfonts(rPr):
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.insert(0, rFonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rFonts.set(qn(attr), tnr)
        for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:csTheme", "w:eastAsiaTheme"):
            if qn(theme_attr) in rFonts.attrib:
                del rFonts.attrib[qn(theme_attr)]

    # 1. Styles (Normal, Heading 1..3, Body Text Indent, List Bullet, ...)
    for st in doc.styles:
        rPr = st.element.find(qn("w:rPr"))
        if rPr is not None:
            _set_rfonts(rPr)

    # 2. Mọi run trong body, headers, footers (trừ run bên trong công thức toán OMML)
    def _is_inside_math(el):
        cur = el.getparent()
        while cur is not None:
            if cur.tag.endswith("}oMath") or cur.tag.endswith("}oMathPara"):
                return True
            cur = cur.getparent()
        return False

    roots = [doc.element.body]
    for sec in doc.sections:
        for hf in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
            if hf is not None and hf._element is not None:
                roots.append(hf._element)

    for root in roots:
        for r in root.iter(qn("w:r")):
            if _is_inside_math(r):
                continue
            rPr = r.find(qn("w:rPr"))
            if rPr is not None:
                rf = rPr.find(qn("w:rFonts"))
                if rf is not None and rf.get(qn("w:ascii")) == "Consolas":
                    continue
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                r.insert(0, rPr)
            _set_rfonts(rPr)


def prune_unused_media(docx_path):
    """Xóa các ảnh media thừa còn sót từ Báo cáo 1 VÀ gỡ luôn quan hệ tương ứng trong document.xml.rels."""
    from lxml import etree

    tmp_path = docx_path + ".tmp"
    with zipfile.ZipFile(docx_path, "r") as zin:
        doc_xml = zin.read("word/document.xml").decode("utf-8", errors="ignore")
        rels_bytes = zin.read("word/_rels/document.xml.rels")
        rels_root = etree.fromstring(rels_bytes)

        used_rids = set(re.findall(r'r:embed="(rId\d+)"', doc_xml)) | set(re.findall(r'r:id="(rId\d+)"', doc_xml))
        hf_targets = set()
        for name in zin.namelist():
            if name.startswith("word/_rels/header") or name.startswith("word/_rels/footer"):
                hf_root = etree.fromstring(zin.read(name))
                for rel in hf_root:
                    tgt = rel.get("Target", "")
                    if tgt.startswith("media/"):
                        hf_targets.add("word/" + tgt)

        kept_targets = set(hf_targets)
        for rel in list(rels_root):
            rid = rel.get("Id", "")
            tgt = rel.get("Target", "")
            if tgt.startswith("media/"):
                full_tgt = "word/" + tgt
                if rid in used_rids:
                    kept_targets.add(full_tgt)
                else:
                    rels_root.remove(rel)

        new_rels_bytes = etree.tostring(rels_root, xml_declaration=True, encoding="UTF-8", standalone=True)
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/_rels/document.xml.rels":
                    zout.writestr(item, new_rels_bytes)
                elif item.filename.startswith("word/media/") and item.filename not in kept_targets:
                    continue
                else:
                    zout.writestr(item, zin.read(item.filename))
    os.replace(tmp_path, docx_path)


if __name__ == "__main__":
    build_docx()
