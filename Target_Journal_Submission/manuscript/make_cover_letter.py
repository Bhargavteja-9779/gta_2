"""Generate manuscript/cover_letter.docx. Numbers are rendered from the final tables via the manuscript helpers."""
import os

from docx import Document
from docx.shared import Pt

import build

HERE = os.path.dirname(os.path.abspath(__file__))

TEXT = """[Date]

The Editors
Frontiers in Plant Science
Section: Technical Advances in Plant Science

Dear Editors,

We submit the manuscript "How many leaves does a transferred leaf spectra–trait model need? Empirical-Bayes offset correction from a few labelled samples" for consideration as an Original Research article in Frontiers in Plant Science.

Large databases of paired leaf spectra and traits now make it possible to share spectra–trait models instead of recalibrating them in every study. A user who applies such a model to new plants faces two practical questions: how wrong will it be, and how many leaves must be measured destructively to fix it? Our study answers both with public data from [[ SCALARS['N_GSTI_DATASETS'] ]] datasets of the Global Spectra-Trait Initiative and [[ SCALARS['N_EXT_TARGETS'] ]] external evaluation targets.

The main findings are:
• When transferred to a new dataset, PLSR models were [[ f1(ratio_rng('min')) ]]–[[ f1(ratio_rng('max')) ]] times less accurate than local calibrations. A dataset-wide offset accounted for [[ pct(dec_rng('offset_share', ('PLSR',), 'min')) ]]–[[ pct(dec_rng('offset_share', ('PLSR',), 'max')) ]] of this error, and a change of slope for much less.
• With one to three labelled leaves, the obvious correction (subtracting the mean residual) can make predictions worse. Empirical-Bayes shrinkage, using three variance components estimated beforehand from the training library, avoided this and needs no refitting or access to the training data.
• The same components predict the average error for any number of labelled leaves and therefore give a sample-size rule; they also explain why individual datasets depart from it.
• Measuring the same [[ SCALARS['NEON_PAIRS'] ]] NEON leaves with two spectrometers showed that dataset offsets reflect the leaves and sites much more than the instrument.

We report negative and mixed results alongside the positive ones. Labels of a cheap trait (LMA) did not correct other traits. A more flexible slope correction that worked within the database did not transfer to external data. Several confirmatory tests were not significant after correction for multiple testing across traits. The analysis plan was written before the main experiments; all deviations and post-hoc analyses are listed in the Supplementary Material. All code is provided, and every number, table and figure is regenerated from the public data by a single script.

The work fits the journal's scope in plant phenotyping and spectroscopy methods, and it complements recent papers in Frontiers in Plant Science on cross-ecosystem trait estimation from leaf spectra. Our group has previously published a study on group-conformal prediction intervals for near-infrared spectroscopy (Talanta, 2026). That paper concerns the coverage of prediction intervals for agricultural and pharmaceutical NIR data; the present manuscript concerns the structure and correction of point-prediction bias in leaf trait models. There is no overlap in data or results, and the earlier paper is cited.

This manuscript has not been published and is not under consideration elsewhere. All authors have approved the submission and declare no competing interests. [Authors: confirm or amend.]

Yours sincerely,

[Corresponding author name, affiliation, e-mail — to be completed by the authors]
"""


def main():
    ns = build.namespace()
    exec(open(os.path.join(HERE, "src", "helpers.py")).read(), ns)
    text = build.unicode_minus(build.render_string(TEXT, ns))
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
    for para in text.strip().split("\n\n"):
        for line in para.split("\n") if para.startswith("The Editors") or para.startswith("[Date]") else [para]:
            doc.add_paragraph(line)
    out = os.path.join(HERE, "cover_letter.docx")
    doc.save(out)
    print("built", out)


if __name__ == "__main__":
    main()
