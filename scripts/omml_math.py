"""
scripts/omml_math.py — Bộ chuyển đổi LaTeX -> Native Microsoft Word OMML (<m:oMath> / <m:oMathPara>)

Tạo công thức toán học gốc của Word (Cambria Math, chỉnh sửa trực tiếp bằng Equation Editor,
không phải ảnh PNG) cho cả công thức độc lập ($$...$$) lẫn công thức trong dòng ($...$).
"""

import re
from lxml import etree

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NSMAP = {"m": M_NS, "w": W_NS}


def _m(tag, **attrib):
    el = etree.Element(f"{{{M_NS}}}{tag}")
    for k, v in attrib.items():
        el.set(f"{{{M_NS}}}{k}", v)
    return el


def _w(tag, **attrib):
    el = etree.Element(f"{{{W_NS}}}{tag}")
    for k, v in attrib.items():
        el.set(f"{{{W_NS}}}{k}", v)
    return el


def _make_run(text, normal=False, bold=False, size_pt=None):
    """Tạo một phần tử <m:r> chuẩn Cambria Math."""
    r = _m("r")
    if normal or bold:
        rPr_m = _m("rPr")
        if normal:
            rPr_m.append(_m("nor"))
        if bold and not normal:
            rPr_m.append(_m("sty", val="b"))
        elif bold and normal:
            rPr_m.append(_m("sty", val="b"))
        r.append(rPr_m)
    rPr_w = _w("rPr")
    rFonts = _w("rFonts")
    rFonts.set(f"{{{W_NS}}}ascii", "Cambria Math")
    rFonts.set(f"{{{W_NS}}}hAnsi", "Cambria Math")
    rPr_w.append(rFonts)
    if bold:
        rPr_w.append(_w("b"))
    if size_pt is not None:
        hp = str(int(round(size_pt * 2)))
        rPr_w.append(_w("sz", val=hp))
        rPr_w.append(_w("szCs", val=hp))
    r.append(rPr_w)
    t = _m("t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


SYMBOL_MAP = {
    "times": " × ",
    "cdot": " · ",
    "le": " ≤ ",
    "leq": " ≤ ",
    "ge": " ≥ ",
    "geq": " ≥ ",
    "ne": " ≠ ",
    "neq": " ≠ ",
    "approx": " ≈ ",
    "in": " ∈ ",
    "to": " → ",
    "rightarrow": " → ",
    "Rightarrow": " ⇒ ",
    "leftrightarrow": " ↔ ",
    "pi": "π",
    "mu": "μ",
    "sigma": "σ",
    "theta": "θ",
    "omega": "ω",
    "varepsilon": "ε",
    "epsilon": "ε",
    "chi": "χ",
    "lambda": "λ",
    "tau": "τ",
    "Delta": "Δ",
    "circ": "°",
    "dots": "…",
    "ldots": "…",
    "infty": "∞",
    "pm": " ± ",
    "{": "{",
    "}": "}",
    "|": "‖",
    "_": "_",
    ",": " ",
    ";": " ",
    "!": "",
    "quad": "   ",
    "qquad": "      ",
}

UPRIGHT_FUNCS = {
    "sin", "cos", "tan", "arctan", "arcsin", "arccos",
    "min", "max", "log", "ln", "exp", "sign", "round", "clip",
}

TOKEN_RE = re.compile(
    r"\\begin\{cases\}|\\end\{cases\}|"
    r"\\left(?:\.|\\\{|\\\}|\\\|)|\\right(?:\.|\\\{|\\\}|\\\|)|"
    r"\\left[()\[\]|]|\\right[()\[\]|]|"
    r"\\Big[()\[\]|]|\\big[()\[\]|]|"
    r"\\[a-zA-Z]+|\\[^a-zA-Z\s]|"
    r"\\\\|[{}^_&]|"
    r"[0-9]+(?:\.[0-9]+)?|[a-zA-Z]+|\s+|."
)


class _Parser:
    def __init__(self, tokens, display=True, size_pt=None):
        self.tokens = tokens
        self.pos = 0
        self.display = display
        self.size_pt = size_pt

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def next(self):
        tok = self.peek()
        if tok is not None:
            self.pos += 1
        return tok

    def skip_ws(self):
        while self.peek() is not None and self.peek().isspace():
            self.pos += 1

    def parse_nodes(self, stop_tokens=None):
        stop_tokens = stop_tokens or set()
        nodes = []
        while self.peek() is not None:
            tok = self.peek()
            if tok in stop_tokens:
                break
            if tok.isspace():
                self.next()
                continue
            node = self.parse_atom_with_scripts()
            if node is not None:
                if isinstance(node, list):
                    nodes.extend(node)
                else:
                    nodes.append(node)
        return nodes

    def parse_group_nodes(self):
        self.skip_ws()
        if self.peek() == "{":
            self.next()
            nodes = self.parse_nodes(stop_tokens={"}"})
            if self.peek() == "}":
                self.next()
            return nodes
        atom = self.parse_atom()
        if atom is None:
            return []
        return atom if isinstance(atom, list) else [atom]

    def parse_raw_braced_text(self):
        self.skip_ws()
        if self.peek() != "{":
            return self.next() or ""
        self.next()
        depth = 1
        buf = []
        while self.peek() is not None and depth > 0:
            t = self.next()
            if t == "{":
                depth += 1
                buf.append(t)
            elif t == "}":
                depth -= 1
                if depth > 0:
                    buf.append(t)
            elif t == r"\_":
                buf.append("_")
            else:
                buf.append(t)
        return "".join(buf)

    def _wrap_e(self, nodes):
        e = _m("e")
        for n in nodes:
            e.append(n)
        return e

    def parse_atom_with_scripts(self):
        self.skip_ws()
        tok = self.peek()

        # Special n-ary sum: \sum_{...}^{...} <expr>
        if tok == r"\sum":
            self.next()
            sub_nodes, sup_nodes = self._consume_scripts()
            nary = _m("nary")
            pr = _m("naryPr")
            pr.append(_m("chr", val="∑"))
            pr.append(_m("limLoc", val="undOvr" if self.display else "subSup"))
            if not sub_nodes:
                pr.append(_m("subHide", val="1"))
            if not sup_nodes:
                pr.append(_m("supHide", val="1"))
            nary.append(pr)
            sub_el = _m("sub")
            for n in sub_nodes:
                sub_el.append(n)
            sup_el = _m("sup")
            for n in sup_nodes:
                sup_el.append(n)
            nary.append(sub_el)
            nary.append(sup_el)
            # Nary body takes the next single term (or empty if followed by separator)
            self.skip_ws()
            e_el = _m("e")
            if self.peek() not in (None, "}", ",", r"\qquad", r"\quad", r"\\"):
                nxt = self.parse_atom_with_scripts()
                if isinstance(nxt, list):
                    for x in nxt:
                        e_el.append(x)
                elif nxt is not None:
                    e_el.append(nxt)
            nary.append(e_el)
            return nary

        # Special \arg\max_{t}
        if tok == r"\arg":
            self.next()
            self.skip_ws()
            op_txt = "arg"
            if self.peek() in (r"\max", r"\min"):
                op_txt = "arg " + self.next()[1:]
            sub_nodes, sup_nodes = self._consume_scripts()
            base_run = _make_run(op_txt + " ", normal=True, size_pt=self.size_pt)
            if sub_nodes:
                ll = _m("limLow")
                ll.append(self._wrap_e([base_run]))
                lim = _m("lim")
                for n in sub_nodes:
                    lim.append(n)
                ll.append(lim)
                return ll
            return base_run

        base = self.parse_atom()
        if base is None:
            return None

        sub_nodes, sup_nodes = self._consume_scripts()
        if not sub_nodes and not sup_nodes:
            return base

        # Special clean rendering for `180^\circ` -> `180°`
        if (
            not sub_nodes
            and len(sup_nodes) == 1
            and sup_nodes[0].tag == f"{{{M_NS}}}r"
            and sup_nodes[0].find(f"{{{M_NS}}}t") is not None
            and sup_nodes[0].find(f"{{{M_NS}}}t").text == "°"
        ):
            base_list = base if isinstance(base, list) else [base]
            return base_list + [_make_run("°", normal=True, size_pt=self.size_pt)]

        base_list = base if isinstance(base, list) else [base]
        if sub_nodes and sup_nodes:
            el = _m("sSubSup")
            el.append(self._wrap_e(base_list))
            sub_el = _m("sub")
            for n in sub_nodes:
                sub_el.append(n)
            sup_el = _m("sup")
            for n in sup_nodes:
                sup_el.append(n)
            el.append(sub_el)
            el.append(sup_el)
            return el
        if sub_nodes:
            el = _m("sSub")
            el.append(self._wrap_e(base_list))
            sub_el = _m("sub")
            for n in sub_nodes:
                sub_el.append(n)
            el.append(sub_el)
            return el
        el = _m("sSup")
        el.append(self._wrap_e(base_list))
        sup_el = _m("sup")
        for n in sup_nodes:
            sup_el.append(n)
        el.append(sup_el)
        return el

    def _consume_scripts(self):
        sub_nodes, sup_nodes = [], []
        while True:
            self.skip_ws()
            t = self.peek()
            if t == "_" and not sub_nodes:
                self.next()
                sub_nodes = self.parse_group_nodes()
            elif t == "^" and not sup_nodes:
                self.next()
                sup_nodes = self.parse_group_nodes()
            else:
                break
        return sub_nodes, sup_nodes

    def parse_atom(self):
        self.skip_ws()
        tok = self.peek()
        if tok is None:
            return None

        if tok == "{":
            return self.parse_group_nodes()

        if tok == r"\frac":
            self.next()
            num = self.parse_group_nodes()
            den = self.parse_group_nodes()
            f = _m("f")
            num_el = _m("num")
            for n in num:
                num_el.append(n)
            den_el = _m("den")
            for n in den:
                den_el.append(n)
            f.append(num_el)
            f.append(den_el)
            return f

        if tok == r"\sqrt":
            self.next()
            body = self.parse_group_nodes()
            rad = _m("rad")
            pr = _m("radPr")
            pr.append(_m("degHide", val="1"))
            rad.append(pr)
            rad.append(_m("deg"))
            rad.append(self._wrap_e(body))
            return rad

        if tok == r"\hat":
            self.next()
            body = self.parse_group_nodes()
            acc = _m("acc")
            pr = _m("accPr")
            pr.append(_m("chr", val="\u0302"))
            acc.append(pr)
            acc.append(self._wrap_e(body))
            return acc

        if tok in (r"\text", r"\mathrm"):
            self.next()
            txt = self.parse_raw_braced_text()
            return _make_run(txt, normal=True, size_pt=self.size_pt)

        if tok == r"\mathbf":
            self.next()
            txt = self.parse_raw_braced_text()
            return _make_run(txt, normal=True, bold=True, size_pt=self.size_pt)

        if tok == r"\mathbb":
            self.next()
            txt = self.parse_raw_braced_text()
            bb = {"R": "ℝ", "N": "ℕ", "Z": "ℤ"}.get(txt, txt)
            return _make_run(bb, normal=True, size_pt=self.size_pt)

        if tok == r"\bmod":
            self.next()
            return _make_run(" mod ", normal=True, size_pt=self.size_pt)

        if tok == r"\begin{cases}":
            self.next()
            rows = []
            cur_row = []
            while self.peek() is not None and self.peek() != r"\end{cases}":
                cell_nodes = self.parse_nodes(stop_tokens={"&", r"\\", r"\end{cases}"})
                cur_row.append(cell_nodes)
                if self.peek() == "&":
                    self.next()
                elif self.peek() == r"\\":
                    self.next()
                    rows.append(cur_row)
                    cur_row = []
            if cur_row:
                rows.append(cur_row)
            if self.peek() == r"\end{cases}":
                self.next()

            d = _m("d")
            dPr = _m("dPr")
            dPr.append(_m("begChr", val="{"))
            dPr.append(_m("endChr", val=""))
            d.append(dPr)
            mat = _m("m")
            max_cols = max((len(r) for r in rows), default=1)
            for r in rows:
                mr = _m("mr")
                for c_idx in range(max_cols):
                    nodes_c = r[c_idx] if c_idx < len(r) else []
                    mr.append(self._wrap_e(nodes_c))
                mat.append(mr)
            d.append(self._wrap_e([mat]))
            return d

        # Delimiters: \left( ... \right), \Big[ ... \Big], \big( ... \big)
        if tok.startswith(r"\left") or tok.startswith(r"\Big") or tok.startswith(r"\big"):
            open_tok = self.next()
            prefix = r"\left" if open_tok.startswith(r"\left") else (r"\Big" if open_tok.startswith(r"\Big") else r"\big")
            beg_chr = open_tok[len(prefix):]
            if beg_chr.startswith("\\"):
                beg_chr = beg_chr[1:]
            if beg_chr == ".":
                beg_chr = ""
            close_prefix = r"\right" if prefix == r"\left" else prefix
            close_map = {"(": ")", "[": "]", "{": "}", "|": "|", "": "."}
            expected_end = close_map.get(beg_chr, ")")
            stop_set = {
                close_prefix + expected_end,
                close_prefix + "\\" + expected_end,
                close_prefix + ".",
            }
            inner = self.parse_nodes(stop_tokens=stop_set)
            end_chr = expected_end
            if self.peek() in stop_set:
                c_tok = self.next()
                c_raw = c_tok[len(close_prefix):]
                end_chr = "" if c_raw == "." else (c_raw[1:] if c_raw.startswith("\\") else c_raw)
            d = _m("d")
            dPr = _m("dPr")
            dPr.append(_m("begChr", val=beg_chr))
            dPr.append(_m("endChr", val=end_chr))
            d.append(dPr)
            d.append(self._wrap_e(inner))
            return d

        # Command symbols \alpha, \times, \{, \}, \| ...
        if tok.startswith("\\"):
            self.next()
            name = tok[1:]
            if name in UPRIGHT_FUNCS:
                return _make_run(name, normal=True, size_pt=self.size_pt)
            if name in SYMBOL_MAP:
                ch = SYMBOL_MAP[name]
                if not ch:
                    return None
                return _make_run(ch, normal=True, size_pt=self.size_pt)
            # Unknown command fallback (strip backslash cleanly)
            return _make_run(name, normal=True, size_pt=self.size_pt)

        # Plain tokens (numbers, identifiers, operators)
        self.next()
        if re.match(r"^[0-9]+(?:\.[0-9]+)?$", tok):
            return _make_run(tok, normal=True, size_pt=self.size_pt)
        if tok in ("=", "+", "-", ",", ".", ":", "/", "(", ")", "[", "]", "|", "<", ">", "'"):
            out_tok = "−" if tok == "-" else tok
            spaced = f" {out_tok} " if tok in ("=", "+", "-", "<", ">") else (f"{out_tok} " if tok == "," else out_tok)
            return _make_run(spaced, normal=True, size_pt=self.size_pt)
        # Single-letter math variables are italic (default OMML); multi-letter words upright
        is_normal = len(tok) > 1
        return _make_run(tok, normal=is_normal, size_pt=self.size_pt)


def latex_to_omath(latex_str, display=False, size_pt=None):
    """Chuyển chuỗi LaTeX thành phần tử XML <m:oMath> (inline) hoặc <m:oMathPara> (display)."""
    tokens = TOKEN_RE.findall(latex_str.strip())
    parser = _Parser(tokens, display=display, size_pt=size_pt)
    nodes = parser.parse_nodes()
    omath = _m("oMath")
    for n in nodes:
        omath.append(n)
    if display:
        para = _m("oMathPara")
        para.append(omath)
        return para
    return omath
