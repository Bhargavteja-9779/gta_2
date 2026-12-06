"""Build the manuscript (DOCX via pandoc, PDF via LibreOffice) from src/*.md and the result files.

Numbers enter the text only through [[ expressions ]] evaluated against the result tables (Jinja2 with [[ ]]
delimiters), so every reported value is traceable to results/ or tables/. The script also runs a citation audit
(every in-text citation has exactly one reference entry and vice versa) and writes it to ../REVIEW/citation_audit.md.
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys

import jinja2
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "src")
_Q = os.environ.get("MS_MODE") == "quick"
RES, TAB, FIG = (os.path.join(ROOT, d, "quick") if _Q else os.path.join(ROOT, d) for d in ("results", "tables", "figures"))
if os.environ.get("MS_PREVIEW"):  # development only: render against a scratch results/tables directory
    RES, TAB, FIG = (os.path.join(os.environ["MS_PREVIEW"], d) for d in ("res", "tab", "fig"))

ABBR = {
    "Earth System Science Data": "Earth Syst. Sci. Data", "Journal of Experimental Botany": "J. Exp. Bot.",
    "New Phytologist": "New Phytol.", "Plant Phenomics": "Plant Phenomics",
    "Remote Sensing of Environment": "Remote Sens. Environ.", "Journal of Remote Sensing": "J. Remote Sens.",
    "Frontiers in Plant Science": "Front. Plant Sci.", "Biogeosciences": "Biogeosciences", "Talanta": "Talanta",
    "Chemometrics and Intelligent Laboratory Systems": "Chemometr. Intell. Lab. Syst.",
    "Journal of the American Statistical Association": "J. Am. Stat. Assoc.", "Applied Spectroscopy": "Appl. Spectrosc.",
    "Statistical Science": "Stat. Sci.", "Biometrika": "Biometrika", "Technometrics": "Technometrics",
    "Analytical Chemistry": "Anal. Chem.", "Nature": "Nature", "Science": "Science", "Ecological Applications": "Ecol. Appl.",
    "Soil and Tillage Research": "Soil Tillage Res.", "Biometrics Bulletin": "Biometrics Bull.",
    "Global Change Biology": "Glob. Change Biol.", "Nature Ecology & Evolution": "Nat. Ecol. Evol.",
    "Machine Learning": "Mach. Learn.", "Computers and Electronics in Agriculture": "Comput. Electron. Agric.",
    "Ecological Indicators": "Ecol. Indic.",
}


# ----------------------------------------------------------------------------- references
def _initials(given: str) -> str:
    parts = re.split(r"[\s\-]+", given.replace(".", " ").strip())
    out = []
    for p in parts:
        if not p:
            continue
        if p.isupper() and len(p) <= 3:  # already initials, e.g. "SP"
            out += [c + "." for c in p]
        else:
            out.append(p[0].upper() + ".")
    return " ".join(out)


def _surname(s: str) -> str:
    return s.title() if s.isupper() else s


def load_refs():
    d = json.load(open(os.path.join(HERE, "refs", "references_verified.json")))
    extra = json.load(open(os.path.join(HERE, "refs", "extra_refs.json")))
    refs = []
    for doi, v in d.items():
        if not v.get("ok"):
            continue
        au = [(_surname(a[0]), _initials(a[1] if len(a) > 1 else "")) for a in v["authors"]]
        names = [f"{s}, {i}" for s, i in au[:6]]
        if len(au) > 6:
            a_str = ", ".join(names) + ", et al."
        elif len(au) == 1:
            a_str = names[0]
        else:
            a_str = ", ".join(names[:-1]) + ", and " + names[-1]
        year = v["year"]
        if doi == "10.1016/j.talanta.2026.130941":
            year = 2026  # available online 2026; Crossref print year 2027
        if doi == "10.1016/j.compag.2026.112588":
            year = 2026
        j = html.unescape(v["journal"]); ja = ABBR.get(j, j)
        vol = v.get("volume") or ""; pg = (v.get("pages") or "").replace("-", "–")
        title = html.unescape(re.sub(r"<[^>]+>", "", v["title"]))
        tail = f"{ja} {vol}, {pg}." if vol else f"{ja}."
        txt = f"{a_str} ({year}). {title}. {tail} doi: {doi}"
        key_auth = au[0][0]
        if len(au) == 2:
            cite = f"{au[0][0]} and {au[1][0]}, {year}"
        elif len(au) == 1:
            cite = f"{au[0][0]}, {year}"
        else:
            cite = f"{au[0][0]} et al., {year}"
        refs.append({"sort": (key_auth.lower(), year), "text": txt, "cite": cite, "doi": doi})
    for k, v in extra.items():
        t = v["harvard"]
        m = re.match(r"([^,]+),.*?\((\d{4})\)", t)
        sur, yr = m.group(1), int(m.group(2))
        authors = re.match(r"(.*?)\(\d{4}\)", t).group(1)
        n_auth = authors.count(".,") + (1 if " and " in authors else 0)
        if " and " in authors and authors.count(".,") <= 1:
            sur2 = re.search(r"and ([^,]+),", authors).group(1)
            cite = f"{sur} and {sur2}, {yr}"
        elif n_auth <= 1:
            cite = f"{sur}, {yr}"
        else:
            cite = f"{sur} et al., {yr}"
        refs.append({"sort": (sur.lower(), yr), "text": t, "cite": cite, "doi": k})
    refs.sort(key=lambda r: r["sort"])
    return refs


CITE_RE = re.compile(r"([A-Z][A-Za-z\-’'é ]+?(?: et al\.| and [A-Z][A-Za-z\-’'é ]+?)?), (\d{4}[a-z]?)")


def citation_audit(text: str, refs, gsti_inline=("Coast et al., 2019",)):
    body = text.split("# References")[0]
    found = set()
    for paren in re.findall(r"\(([^()]*\d{4}[^()]*)\)", body):
        for part in paren.split(";"):
            m = CITE_RE.search(part.strip().replace("e.g., ", "").replace("see ", ""))
            if m:
                found.add(f"{m.group(1).strip()}, {m.group(2)}")
    for m in re.finditer(r"([A-Z][A-Za-z\-]+(?: et al\.| and [A-Z][A-Za-z\-]+)?) \((\d{4})\)", body):
        found.add(f"{m.group(1)}, {m.group(2)}")
    cites = {r["cite"] for r in refs}
    missing = sorted(c for c in found if c not in cites and c not in gsti_inline)
    uncited = sorted(c for c in cites if c not in found)
    return found, missing, uncited


# ----------------------------------------------------------------------------- data namespace
def namespace():
    ns = {"np": np, "pd": pd}
    ns["S"] = json.load(open(os.path.join(RES, "statistics.json")))
    ns["M"] = json.load(open(os.path.join(RES, "metrics.json")))
    ns["T"] = {}
    for f in os.listdir(TAB):
        if f.endswith(".csv") and os.path.getsize(os.path.join(TAB, f)) > 2:
            ns["T"][f[:-4]] = pd.read_csv(os.path.join(TAB, f))
    ns["ROOT_DIR"] = ROOT
    ns["FIGDIR"] = FIG
    ns["audit"] = json.load(open(os.path.join(RES, "data_audit.json")))
    ns["f2"] = lambda x: f"{x:.2f}"; ns["f3"] = lambda x: f"{x:.3f}"; ns["f1"] = lambda x: f"{x:.1f}"
    ns["pct"] = lambda x: f"{100 * x:.0f}%"
    ns["pval"] = lambda p: "< 0.001" if p < 0.001 else f"= {p:.3f}"
    return ns


def render_string(text, ns):
    env = jinja2.Environment(variable_start_string="[[", variable_end_string="]]", block_start_string="[%",
                             block_end_string="%]", comment_start_string="[#", comment_end_string="#]",
                             undefined=jinja2.StrictUndefined, keep_trailing_newline=True)
    return env.from_string(text).render(**ns)


def render(path, ns):
    env = jinja2.Environment(variable_start_string="[[", variable_end_string="]]", block_start_string="[%",
                             block_end_string="%]", comment_start_string="[#", comment_end_string="#]",
                             undefined=jinja2.StrictUndefined, keep_trailing_newline=True)
    return env.from_string(open(path).read()).render(**ns)


def size_pipe_tables(md):
    """Rewrite pipe-table separator rows so pandoc's relative column widths follow the content width."""
    lines = md.split("\n"); out = []; i = 0
    sep_re = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")
    while i < len(lines):
        if i + 1 < len(lines) and lines[i].startswith("|") and sep_re.match(lines[i + 1]):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in [lines[i]] + lines[i + 2:j]]
            seps = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            n = len(seps)
            widths = [max(4, min(40, max(len(re.sub(r"[~^*]", "", r[k])) if k < len(r) else 0 for r in rows))) for k in range(n)]
            new = []
            for k, sp in enumerate(seps):
                d = "-" * widths[k]
                new.append((":" if sp.startswith(":") else "-") + d + (":" if sp.endswith(":") else "-"))
            out += [lines[i], "|" + "|".join(new) + "|"] + lines[i + 2:j]
            i = j
        else:
            out.append(lines[i]); i += 1
    return "\n".join(out)


def unicode_minus(text):
    """Typeset negative numbers with a true minus sign (outside LaTeX math)."""
    chunks = re.split(r"(\$\$.*?\$\$|\$[^$\n]+\$)", text, flags=re.S)
    return "".join(c if c.startswith("$") else re.sub(r"(?<![\w~^.\-])-(?=\d|\.\d)", "\u2212", c) for c in chunks)


def main():
    ns = namespace()
    if os.path.exists(os.path.join(SRC, "helpers.py")):
        exec(open(os.path.join(SRC, "helpers.py")).read(), ns)
    md = render(os.path.join(SRC, "manuscript.md"), ns)
    parts = {}
    for name in ("ABSTRACT", "RESULTS", "DISCUSSION", "TABLES", "FIGURES", "DATA_AVAILABILITY", "AUTHOR_CONTRIBUTIONS",
                 "FUNDING", "COI", "GENAI", "SUPPLEMENTARY", "AUTHORS", "AFFILIATIONS", "CORRESPONDENCE",
                 "CODE_AVAILABILITY_SHORT"):
        p = os.path.join(SRC, f"{name.lower()}.md")
        parts[name] = unicode_minus(render(p, ns).strip()) if os.path.exists(p) else f"[{name} TO BE WRITTEN]"
    for k, v in ns.get("SCALARS", {}).items():
        parts[k] = str(v)
    for k, v in parts.items():
        md = md.replace("{{" + k + "}}", v)
    refs = load_refs()
    found, missing, uncited = citation_audit(md, refs)
    used = [r for r in refs if r["cite"] in found]
    md = md.replace("{{REFERENCES}}", "\n\n".join(r["text"] for r in used))
    body = md.split("# Data availability statement")[0].split("# 1 Introduction")[1]
    wc = len(re.findall(r"\b\w+\b", re.sub(r"\$\$.*?\$\$", "", body, flags=re.S)))
    md = md.replace("{{WORDCOUNT}}", f"{wc} (Introduction to Discussion, excluding equations, tables and figure captions)")
    os.makedirs(os.path.join(ROOT, "REVIEW"), exist_ok=True)
    with open(os.path.join(ROOT, "REVIEW", "citation_audit.md"), "w") as f:
        f.write("# Citation audit (generated by manuscript/build.py)\n\n")
        f.write(f"In-text citations found: {len(found)}; reference entries used: {len(used)}.\n\n")
        f.write("## Cited in text but missing from the verified reference list\n" + ("\n".join(f"- {c}" for c in missing) or "- none") + "\n\n")
        f.write("## Verified references not cited (omitted from the list)\n" + ("\n".join(f"- {c}" for c in uncited) or "- none") + "\n\n")
        f.write("## Reference list as printed (all DOIs resolved via Crossref/DataCite; see refs/)\n" + "\n".join(f"- {r['text']}" for r in used) + "\n")
    ce = render(os.path.join(HERE, "audit", "claim_evidence.md"), ns)
    open(os.path.join(ROOT, "REVIEW", "claim_evidence_audit.md"), "w").write(ce)
    if ns.get("FAILED"):
        print(f"WARNING: claim-evidence checks failed: {ns['FAILED']} (see REVIEW/claim_evidence_audit.md)")
    md = size_pipe_tables(md)
    out_md = os.path.join(HERE, "build", "Final_Manuscript.md"); os.makedirs(os.path.dirname(out_md), exist_ok=True)
    open(out_md, "w").write(md)
    ref_docx = os.path.join(HERE, "build", "reference.docx")
    if not os.path.exists(ref_docx):
        make_reference_docx(ref_docx)
    docx = os.path.join(HERE, "Final_Manuscript.docx")
    subprocess.run(["pandoc", out_md, "-o", docx, "--reference-doc", ref_docx, "--resource-path", ROOT + ":" + HERE,
                    "-f", "markdown+tex_math_dollars+pipe_tables+subscript+superscript+implicit_figures"], check=True)
    postprocess_docx(docx)
    make_pdf(out_md, os.path.join(HERE, "Final_Manuscript.pdf"))
    print(f"built {docx} (+pdf); words {wc}; citations missing {missing}; uncited refs {len(uncited)}")
    if missing:
        sys.exit(1)


CSS = """
body { font-family: 'Times New Roman', 'Liberation Serif', serif; font-size: 12pt; line-height: 1.6; max-width: 170mm; margin: auto; }
h1 { font-size: 15pt; margin-top: 1.4em; } h2 { font-size: 13pt; } h1.title { font-size: 17pt; text-align: center; }
table { border-collapse: collapse; font-size: 8pt; width: 100%; margin: 0.6em 0; line-height: 1.25; }
th, td { border-top: 0.5pt solid #444; border-bottom: 0.5pt solid #444; padding: 2px 5px; text-align: left; }
figure { margin: 1em 0; page-break-inside: avoid; } img { max-width: 100%; }
figcaption { font-size: 10.5pt; } math[display=block] { margin: 0.6em 0; }
"""


def make_pdf(md_path, pdf_path):
    """Markdown -> standalone HTML with MathML -> PDF with headless Chromium (renders the equations)."""
    html_path = md_path[:-3] + ".html"
    css_path = os.path.join(os.path.dirname(md_path), "ms.css"); open(css_path, "w").write(CSS)
    subprocess.run(["pandoc", md_path, "-s", "--mathml", "-c", "ms.css", "-o", html_path, "--resource-path", ROOT + ":" + HERE,
                    "--embed-resources", "-f", "markdown+tex_math_dollars+pipe_tables+subscript+superscript+implicit_figures"],
                   check=True, cwd=os.path.dirname(md_path))
    subprocess.run(["node", os.path.join(HERE, "print_pdf.js"), html_path, pdf_path], check=True,
                   env={**os.environ, "NODE_PATH": "/opt/node22/lib/node_modules"})


def make_reference_docx(path):
    """pandoc default reference doc, restyled: Times New Roman 12 pt, double spacing (Frontiers submission)."""
    subprocess.run(["pandoc", "-o", path, "--print-default-data-file", "reference.docx"], check=True)
    from docx import Document
    from docx.shared import Pt
    d = Document(path)
    for st in d.styles:
        try:
            if st.type == 1:
                st.font.name = "Times New Roman"
                if st.name in ("Normal", "Body Text", "First Paragraph", "Compact"):
                    st.font.size = Pt(12); st.paragraph_format.line_spacing = 2.0
        except Exception:
            pass
    d.save(path)


def postprocess_docx(path):
    """Line numbers (continuous) and page numbers, as expected by Frontiers reviewers."""
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    d = Document(path)
    for s in d.sections:
        ln = OxmlElement("w:lnNumType"); ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous")
        s._sectPr.append(ln)
        p = s.footer.paragraphs[0] if s.footer.paragraphs else s.footer.add_paragraph()
        p.alignment = 1
        r = p.add_run(); f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin"); r._r.append(f1)
        r2 = p.add_run(); it = OxmlElement("w:instrText"); it.text = "PAGE"; r2._r.append(it)
        r3 = p.add_run(); f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end"); r3._r.append(f2)
    d.save(path)


if __name__ == "__main__":
    main()
