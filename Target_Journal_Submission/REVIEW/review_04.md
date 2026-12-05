# Review round 4: Machine-learning reviewer (deep models, domain adaptation, fine-tuning)

**Reviewer profile:** deep learning for hyperspectral trait retrieval.
**Recommendation:** major revision.

## Major comments
1. **CNN strength.** A small 1-D CNN trained from scratch is not representative of current deep models. Is the
   conclusion "the error structure reflects the data, not the model family" justified?
2. **Fine-tuning baseline.** Fine-tuning is the standard deep-learning answer to few labels. Compare it with EB.
3. **Domain adaptation.** Unsupervised domain adaptation (e.g., Zhang et al., 2025) uses unlabelled target spectra.
   Why is it not a baseline?
4. **Hyperparameter fairness.** Were CNN hyperparameters tuned on targets?

## Author response and actions
| # | Action | Where |
|---|---|---|
| 1 | The claim is now restricted to the families tested (PLSR, ridge, kernel ridge and a compact CNN). Limitation (vi) states that larger pre-trained models may transfer differently. |
| 2 | A head fine-tuning baseline (`finetune`: dense head retrained on the k leaves for 50 epochs with the convolutional layers frozen; Methods 2.4) is part of the CNN few-shot experiment. Results 3.3 report it via `CNN_FT_SENTENCE`, which is generated from the final CNN tables. Status: inserted after the full CNN run completes. |
| 3 | Added to limitation (vi): unsupervised domain adaptation needs the target spectra at training time and a refit, which is outside the "published model, no retraining" setting studied here. The label-free k = 0 prior (μ̂) is the analogous zero-label option and is reported (it does not help). |
| 4 | Fixed CNN hyperparameters were set in the analysis plan (`config/default.yaml`: 150 epochs, lr 1e-3, batch 128, three seeds), with no target tuning. Methods 2.2 states this. |
