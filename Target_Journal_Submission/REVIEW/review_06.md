# Review round 6: End user (field ecologist applying a published model)

**Reviewer profile:** runs field campaigns with a contact spectrometer; would use a published GSTI model.
**Recommendation:** minor revision.

## Major comments
1. **How do I actually do this?** The method is spread over Methods 2.4–2.5. Give a short step-by-step procedure.
2. **Random leaves are unrealistic.** In the field, reference leaves come from a few plots or dates. What changes?
3. **What do I need from the model provider?** Be explicit.

## Author response and actions
| # | Action | Where |
|---|---|---|
| 1 | Added a five-step procedure at the end of Discussion 4.3 (obtain μ̂, τ̂², σ̂²; choose k from k~f~; sample leaves spread across plots; shrink and add the offset on the log scale; check the residual variance of the k leaves). |
| 2 | Limitation (iv): clustered reference leaves increase the effective σ² and the k required; the recipe advises spreading leaves across plots or batches. |
| 3 | Conclusions: published models should report μ̂, τ̂² and σ̂² alongside their coefficients. Code to compute them is in the repository (`src/models/recalibration.py::offset_components`). |
