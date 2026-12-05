# Executed by build.py inside the template namespace (S, M, T, audit, ROOT_DIR, np, pd available).
# Every number printed in the manuscript is obtained through these accessors from results/ and tables/.
import os as _os

_c = _os.path.join(ROOT_DIR, "code", "data", "raw", "gsti_database", "COMMIT.txt")
GSTI_COMMIT = open(_c).read().split()[0][:12] if _os.path.exists(_c) else "83a7921f5a79"
TL = {"LMA": "LMA", "Nmass": "N~mass~", "Narea": "N~area~", "Vcmax25": "V~cmax,25~"}
TRAITS = ["LMA", "Nmass", "Narea", "Vcmax25"]


def _one(df, **kw):
    q = df
    for k, v in kw.items():
        q = q[q[k] == v]
    if len(q) == 0:
        raise KeyError(f"no row for {kw}")
    return q


def dec(trait, model, col, prep="none"):
    return float(_one(T["table_rq1_decomposition"], trait=trait, model=model, prep=prep)[col].mean())


def rel(trait, method, k, model="PLSR", prep="none"):
    return float(_one(T["table_rq2_relative"], trait=trait, method=method, k=k, model=model, prep=prep).mean_rel.iloc[0])


def gain(trait, method, k, model="PLSR", prep="none"):
    """Percent reduction of mean RMSE relative to no correction."""
    return 100 * (1 - rel(trait, method, k, model, prep))


def conf(trait, comparison, k):
    return _one(T["table_rq2_confirmatory"], trait=trait, comparison=comparison, k=k).iloc[0]


def expl(trait, comparison, k, model="PLSR", prep="none", table="table_rq2_exploratory"):
    return _one(T[table], trait=trait, comparison=comparison, k=k, model=model, prep=prep).iloc[0]


def cal(trait, method="eb_offset", model="PLSR"):
    return _one(T["table_rq3_calibration"], trait=trait, method=method, model=model, prep="none").iloc[0]


def ss(trait, model="PLSR"):
    return _one(T["table_rq3_sample_size"], trait=trait, model=model).iloc[0]


def dsum(trait):
    return _one(T["table_data_summary"], trait=trait).iloc[0]


def p_fmt(p):
    return "< 0.001" if p < 0.001 else f"= {p:.3f}"


def ci(row, scale=1.0, nd=3):
    return f"{row.median_diff * scale:.{nd}f} [95% CI {row.ci95_lo * scale:.{nd}f}, {row.ci95_hi * scale:.{nd}f}]"


SCALARS = {
    "GSTI_COMMIT": GSTI_COMMIT,
    "N_GSTI_DATASETS": str(int(T["table_lodo_info"].query("model == 'PLSR'").target.nunique()))
    if "table_lodo_info" in T else "NA",
    "N_NEAR_DUP": str(audit["near_duplicate_rows_rms_lt_0.001"]),
    "NEON_PAIRS": f"{audit['neon_shared_ids']:,}",
}
