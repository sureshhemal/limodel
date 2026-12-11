"""Make the figures and numbers in docs/plan-for-building-the-model.md from the lab's GO-10 runs.

Every number is read from the lab's workbook (data/ED_data_from M-BF(Updated).xlsx). The runs are
put through the plan: the mass audit (Step 1), the design (Step 2), the repeat scatter (Step 3),
the coding (Step 4), the fixed set of candidate models (Step 5), the checks (Step 6), the flexible
benchmark (Step 7), the setup search (Step 8) and the predictions for the next runs (Step 9).

The primary analysis uses the ten runs that started with the standard concentrate and the planned
Mg/Li ratio; the runs with a different concentrate (AN, AP), the measured ratio and P on its plain
scale are sensitivity checks. The figures are written into docs/figures/plan (or the folder given
as the first argument), and the numbers the plan quotes are printed as JSON.

XGBoost (Step 7) is not a project dependency yet, so run it with:

    uv run --with xgboost python scripts/make_plan_figures.py
"""

import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
from scipy import stats
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parent.parent
WORKBOOK = ROOT / "data" / "ED_data_from M-BF(Updated).xlsx"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "figures" / "plan"
OUT.mkdir(parents=True, exist_ok=True)

LI_MOLAR_MASS, MG_MOLAR_MASS, FARADAY = 6.94, 24.305, 96485
MASS_PER_MOLAR = MG_MOLAR_MASS / LI_MOLAR_MASS  # a molar Mg/Li ratio times this is the mass ratio
ASSUMED_SAMPLE_ML = 10  # not recorded in the workbook; used only to show the size of the sampling term

# --- palette (reference instance, light surface) -------------------------------------------
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
BAND, BAND_DARK = "#cde2fb", "#9cc3f2"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": INK,
    "lines.linewidth": 2, "lines.markersize": 8, "legend.frameon": False,
})


def save(fig, name):
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight")
    plt.close(fig)


def mass_ratio_axis(ax):
    ax.set_xscale("log")
    ax.set_xticks([5, 10, 20, 40, 60])
    ax.set_xticklabels(["5", "10", "20", "40", "60"])
    ax.minorticks_off()


def current_axis(ax):
    ax.set_xscale("log", base=2)
    ax.set_xticks([3, 6, 12, 24])
    ax.set_xticklabels(["3", "6", "12", "24"])
    ax.minorticks_off()


# --- the runs, from the workbook ---------------------------------------------------------------
# The GO-10 runs at 400 mg/L lithium (planned) that passed the standard charge. For each: the cells
# holding its whole-run recovery (column AZ) and permselectivity (column BI), and the row of its
# last sample in the sample block (24 for the 4-hour runs).
WHOLE_RUN_CELLS = {"AJ": ("AZ44", "BI44", 40), "AH": ("AZ33", "BI36", 32), "AI": ("AZ33", "BI36", 32),
                   "AE": ("AZ28", "BI28", 24), "BD": ("AZ28", "BI28", 24), "BE": ("AZ28", "BI28", 24),
                   "AF": ("AZ28", "BI28", 24), "AG": ("AZ28", "BI28", 24), "AT": ("AZ28", "BI28", 24),
                   "AW": ("AZ28", "BI28", 24), "AN": ("AZ17", "BI20", 16), "AP": ("AZ17", "BI20", 16)}
STANDARD_CONCENTRATE = "DI Water +0.5 g/l LiCl"
REPEAT_GROUPS = [["AH", "AI"], ["AE", "BD", "BE"]]


def log_mean(start, end):
    return (start - end) / math.log(start / end) if start != end else start


def number(value):
    return isinstance(value, (int, float))


def read_run(code, recovery_cell, p_cell, last):
    sheet = book[next(n for n in book.sheetnames if n.startswith("New_set") and n.endswith("_" + code))]
    v = lambda cell: sheet[cell].value
    rinse_row = next(r for r in range(9, sheet.max_row + 1) if sheet.cell(r, 1).value == "Rinse")
    log = [(sheet.cell(r, 2).value, sheet.cell(r, 6).value, sheet.cell(r, 5).value) for r in range(9, rinse_row)]
    power = [(minute, ma) for minute, ma, _ in log if number(minute) and number(ma)]
    charge = sum((power[k + 1][0] - power[k][0]) * 60 * (power[k][1] + power[k + 1][1]) / 2 / 1000
                 for k in range(len(power) - 1))
    seconds = (power[-1][0] - power[0][0]) * 60
    area, pairs = v("I2"), v("M1")
    li_start_mg = v("AT8") * v("AR8")
    # sample times: the minutes at which the concentrate sample IDs were taken (column M)
    sample_minutes = [sheet.cell(r, 2).value for r in range(9, rinse_row) if sheet.cell(r, 13).value]
    sample_rows = [r for r in range(8, last + 1, 4) if number(v(f"AJ{r}")) and v(f"AJ{r}") > 0]
    # inventories, in mmol, first sample to last
    inventory = {}
    for metal, dil_col, conc_col, rinse_col, molar_mass in (("Li", "AT", "AL", 18, LI_MOLAR_MASS),
                                                            ("Mg", "AV", "AN", 20, MG_MOLAR_MASS)):
        lost = (v(f"{dil_col}8") * v("AR8") - v(f"{dil_col}{last}") * v(f"AR{last}")) / molar_mass
        gained = (v(f"{conc_col}{last}") * v(f"AJ{last}") - v(f"{conc_col}8") * v("AJ8")) / molar_mass
        rinse = [(sheet.cell(r, 17).value, sheet.cell(r, rinse_col).value) for r in range(rinse_row, rinse_row + 12)
                 if sheet.cell(r, 13).value and number(sheet.cell(r, 17).value) and number(sheet.cell(r, rinse_col).value)]
        rinse_gained = ((rinse[-1][1] * (rinse[-1][0] - v("Y4")) - rinse[0][1] * (rinse[0][0] - v("Y4"))) / 1000
                        / molar_mass)
        # samples drawn before the last one leave the tanks; their metal is counted at an assumed volume
        dil_sampled = sum(v(f"{dil_col}{r}") for r in sample_rows[:-1]) * ASSUMED_SAMPLE_ML / 1000 / molar_mass
        conc_sampled = sum(v(f"{conc_col}{r}") for r in sample_rows[:-1]) * ASSUMED_SAMPLE_ML / 1000 / molar_mass
        inventory[metal] = {"dil_lost": lost, "conc_gained": gained, "rinse_gained": rinse_gained,
                            "dil_sampled": dil_sampled, "conc_sampled": conc_sampled,
                            "gap_tanks": 100 * (lost - gained) / lost,
                            "gap_with_rinse": 100 * (lost - gained - rinse_gained) / lost,
                            "gap_with_rinse_and_samples": 100 * ((lost - dil_sampled) - (gained + conc_sampled)
                                                                 - rinse_gained) / (lost - dil_sampled)}
    # P with time-weighted (trapezoidal) mean diluate concentrations instead of log-means
    if len(sample_minutes) == len(sample_rows):
        def time_mean(col):
            values = [v(f"{col}{r}") for r in sample_rows]
            area_under = sum((sample_minutes[k + 1] - sample_minutes[k]) * (values[k] + values[k + 1]) / 2
                             for k in range(len(values) - 1))
            return area_under / (sample_minutes[-1] - sample_minutes[0])
        offered_time = (time_mean("AT") / LI_MOLAR_MASS) / (time_mean("AV") / MG_MOLAR_MASS)
        offered_log = ((log_mean(v("AT8"), v(f"AT{last}")) / LI_MOLAR_MASS)
                       / (log_mean(v("AV8"), v(f"AV{last}")) / MG_MOLAR_MASS))
        p_time_mean = v(p_cell) * offered_log / offered_time
    else:
        p_time_mean = None
    li_offered = log_mean(v("AT8"), v(f"AT{last}")) / LI_MOLAR_MASS
    mg_offered = log_mean(v("AV8"), v(f"AV{last}")) / MG_MOLAR_MASS
    supply = [sheet.cell(r, 4).value * 1000 for r in range(9, rinse_row) if number(sheet.cell(r, 4).value)]
    temps = [sheet.cell(r, c).value for r in range(9, rinse_row) for c in (16, 27) if number(sheet.cell(r, c).value)]
    inv_li, inv_mg = inventory["Li"], inventory["Mg"]
    p_sample_corrected = (((inv_li["conc_gained"] + inv_li["conc_sampled"]) / (inv_mg["conc_gained"] + inv_mg["conc_sampled"]))
                          / (li_offered / mg_offered))
    p_diluate = (inv_li["dil_lost"] / inv_mg["dil_lost"]) / (li_offered / mg_offered)
    return {"run": code, "date": sheet["B1"].value.date().isoformat(),
            "mass_ratio": v("E3"), "R": v("E4"),
            "R_measured": (v("AV8") / MG_MOLAR_MASS) / (v("AT8") / LI_MOLAR_MASS),
            "li_start": v("AT8"), "mg_start": v("AV8"), "dil_start_L": v("AR8"),
            "P": v(p_cell), "P_time_mean": p_time_mean, "recovery": v(recovery_cell),
            "U_max": max(u for _, _, u in log if number(u)), "standard": v("I3") == STANDARD_CONCENTRATE,
            "concentrate": v("I3"), "hours": seconds / 3600, "charge": charge,
            "i": charge / seconds * 1000 / area, "i_reading_mean": float(np.mean([ma for _, ma in power])) / area,
            "q": (charge * pairs / FARADAY) / (li_start_mg / LI_MOLAR_MASS / 1000),
            "ratio_offered": mg_offered / li_offered, "inventory": inventory,
            "supply_minus_meter_mA": float(np.mean(supply)) - float(np.mean([ma for _, ma in power])),
            "i_supply": float(np.mean(supply)) / area, "temp_range": [min(temps), max(temps)],
            "sample_minutes": sample_minutes, "P_sample_corrected": p_sample_corrected, "P_diluate": p_diluate,
            "hourly_P": [round(v(f"BI{r}"), 2) for r in sample_rows[1:] if number(v(f"BI{r}"))]}


book = openpyxl.load_workbook(WORKBOOK, data_only=True)
runs = [read_run(code, *cells) for code, cells in WHOLE_RUN_CELLS.items()]
primary = [r for r in runs if r["standard"]]
numbers = {"runs": runs}


# --- Step 3: pure error --------------------------------------------------------------------------
def group_scatter(rows, key, group):
    ys = [r[key] for r in rows if r["run"] in group]
    return sum((y - np.mean(ys)) ** 2 for y in ys), len(ys) - 1


def pure_error(rows, key):
    ss = nu = 0
    for group in REPEAT_GROUPS:
        s, d = group_scatter(rows, key, group)
        ss, nu = ss + s, nu + d
    return ss, nu


for r in runs:
    r["lnP"] = math.log(r["P"])
    r["logit_rec"] = math.log(r["recovery"] / (100 - r["recovery"]))
ss_pe, nu_pe = pure_error(primary, "P")
s_pe = math.sqrt(ss_pe / nu_pe)
numbers["pure_error"] = {
    "s": s_pe, "nu": nu_pe, "ss": ss_pe, "s_difference": math.sqrt(2) * s_pe,
    "lo": s_pe * math.sqrt(nu_pe / stats.chi2.ppf(0.975, nu_pe)),
    "hi": s_pe * math.sqrt(nu_pe / stats.chi2.ppf(0.025, nu_pe)),
    "mean": float(np.mean([r["P"] for r in primary if any(r["run"] in g for g in REPEAT_GROUPS)])),
    "by_group": {"+".join(g): math.sqrt(group_scatter(primary, "P", g)[0] / group_scatter(primary, "P", g)[1])
                 for g in REPEAT_GROUPS},
    "log_scale": math.sqrt(pure_error(primary, "lnP")[0] / nu_pe)}


# --- Step 4: coding ------------------------------------------------------------------------------
def coder(values):
    lo, hi = min(values), max(values)
    return (hi + lo) / 2, (hi - lo) / 2


def coding_for(rows, ratio_key="R"):
    return {"ln i": coder([math.log(r["i"]) for r in rows]),
            "ln R": coder([math.log(r[ratio_key]) for r in rows])}


CODING = coding_for(primary)
i_primary = np.array([r["i"] for r in primary])
x_i = (np.log(i_primary) - CODING["ln i"][0]) / CODING["ln i"][1]
numbers["coding"] = {k: list(v) for k, v in CODING.items()}
numbers["coding"]["corr_raw"] = float(np.corrcoef(i_primary, i_primary ** 2)[0, 1])
numbers["coding"]["corr_coded"] = float(np.corrcoef(x_i, x_i ** 2)[0, 1])
x1_p = np.array([(math.log(r["i"]) - CODING["ln i"][0]) / CODING["ln i"][1] for r in primary])
x2_p = np.array([(math.log(r["R"]) - CODING["ln R"][0]) / CODING["ln R"][1] for r in primary])
numbers["coding"]["corr_x1_x2"] = float(np.corrcoef(x1_p, x2_p)[0, 1])

# --- Step 5: the fixed set of candidates ---------------------------------------------------------
CANDIDATES = {"C0": [], "C1": ["x2"], "C2": ["x2", "x1"], "C3": ["x2", "x1", "x1^2"], "C4": ["x2", "x2^2"]}


def design(rows, terms, coding, ratio_key="R"):
    out = []
    for r in rows:
        x1 = (math.log(r["i"]) - coding["ln i"][0]) / coding["ln i"][1]
        x2 = (math.log(r[ratio_key]) - coding["ln R"][0]) / coding["ln R"][1]
        cols = {"x1": x1, "x2": x2, "x1^2": x1 ** 2, "x2^2": x2 ** 2}
        out.append([1.0] + [cols[t] for t in terms])
    return np.array(out)


def back(values, scale):
    if scale == "log":
        return np.exp(values)
    if scale == "logit":
        return 100 / (1 + np.exp(-values))
    return values


def fit(rows, key, terms, coding, scale="log", ratio_key="R"):
    X = design(rows, terms, coding, ratio_key)
    y = np.array([r[key] for r in rows])
    n, p = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    ss_res, ss_tot = float(e @ e), float(((y - y.mean()) ** 2).sum())
    s2 = ss_res / (n - p)
    h = np.einsum("ij,jk,ik->i", X, XtX_inv, X)
    with np.errstate(divide="ignore", invalid="ignore"):
        loo_pred = back(y - e / (1 - h), scale)
    measured = back(y, scale)
    miss = measured - loo_pred
    se = np.sqrt(np.diag(XtX_inv) * s2)
    ss_pe_y, nu_pe_y = pure_error(rows, key)
    df_lof = n - p - nu_pe_y
    out = {"terms": terms, "coding": coding, "scale": scale, "ratio_key": ratio_key, "key": key,
           "n": n, "p": p, "b": b, "se": se, "XtX_inv": XtX_inv, "s2": s2, "ss_res": ss_res, "e": e, "h": h,
           "loo_pred": loo_pred, "max_h": float(h.max()),
           "rmse_loo": float(np.sqrt(np.mean(miss ** 2))) if h.max() < 0.999 else None,
           "rmse_loo_model_scale": float(np.sqrt(np.mean((e / (1 - h)) ** 2))) if h.max() < 0.999 else None,
           "max_loo_miss": float(np.max(np.abs(miss))) if h.max() < 0.999 else None,
           "q2": 1 - float(np.sum(miss ** 2)) / float(np.sum((measured - measured.mean()) ** 2)) if h.max() < 0.999 else None,
           "mae_loo": float(np.mean(np.abs(miss))) if h.max() < 0.999 else None,
           "r2": 1 - ss_res / ss_tot, "r2_adj": 1 - (ss_res / ss_tot) * (n - 1) / (n - p),
           "t_p": [float(2 * stats.t.sf(abs(bj / sj), n - p)) for bj, sj in zip(b, se)],
           "cook": (e ** 2 / (p * s2)) * h / (1 - h) ** 2,
           "aicc": n * math.log(ss_res / n) + 2 * (p + 1) + 2 * (p + 1) * (p + 2) / (n - p - 2)}
    if df_lof > 0:
        f_lof = ((ss_res - ss_pe_y) / df_lof) / (ss_pe_y / nu_pe_y)
        out["lof"] = (f_lof, df_lof, nu_pe_y, float(stats.f.sf(f_lof, df_lof, nu_pe_y)))
    return out


def nested_f(small, big):
    d1, d2 = big["p"] - small["p"], big["n"] - big["p"]
    F = ((small["ss_res"] - big["ss_res"]) / d1) / (big["ss_res"] / d2)
    return F, d1, d2, float(stats.f.sf(F, d1, d2))


def candidate_set(rows, key, coding, scale="log", ratio_key="R"):
    fits = {k: fit(rows, key, t, coding, scale, ratio_key) for k, t in CANDIDATES.items()}
    tests = {"C1 vs C0 (ratio)": nested_f(fits["C0"], fits["C1"]),
             "C2 vs C1 (current, straight)": nested_f(fits["C1"], fits["C2"]),
             "C3 vs C1 (current, straight and bent, together)": nested_f(fits["C1"], fits["C3"]),
             "C4 vs C1 (bend in ratio)": nested_f(fits["C1"], fits["C4"])}
    return fits, tests


def choose(fits):
    """The lowest AICc wins; a simpler candidate within 2 AICc units of it is taken instead."""
    best = min(fits, key=lambda k: fits[k]["aicc"])
    close = [k for k in fits if fits[k]["aicc"] - fits[best]["aicc"] <= 2]
    return min(close, key=lambda k: (fits[k]["p"], fits[k]["aicc"]))


def summary(fits, tests):
    return {"models": {k: {"p": f["p"], "R2": f["r2"], "R2_adj": f["r2_adj"], "aicc": f["aicc"],
                           "rmse_loo": f["rmse_loo"], "mae_loo": f["mae_loo"], "max_h": f["max_h"],
                           "rmse_loo_model_scale": f["rmse_loo_model_scale"], "max_loo_miss": f["max_loo_miss"], "q2": f["q2"],
                           "lof": f.get("lof"), "b": [float(x) for x in f["b"]], "t_p": f["t_p"]}
                       for k, f in fits.items()},
            "tests": tests, "chosen": choose(fits)}


fits, tests = candidate_set(primary, "lnP", CODING)
numbers["candidates"] = summary(fits, tests)
final = fits[choose(fits)]


def predict(f, i, R):
    """Median prediction, 95 % confidence interval for the expected value, 95 % prediction interval."""
    x0 = design([{"i": i, "R": R, "R_measured": R}], f["terms"], f["coding"], f["ratio_key"])[0]
    y0 = float(x0 @ f["b"])
    h0 = float(x0 @ f["XtX_inv"] @ x0)
    t = stats.t.ppf(0.975, f["n"] - f["p"])
    ci = t * math.sqrt(f["s2"] * h0)
    pi = t * math.sqrt(f["s2"] * (1 + h0))
    to = lambda val: float(back(np.array(val), f["scale"]))
    return {"median": to(y0), "ci": [to(y0 - ci), to(y0 + ci)], "pi": [to(y0 - pi), to(y0 + pi)], "h0": h0,
            "half_ci": ci, "half_pi": pi, "y0": y0, "t": t}


r_lo, r_hi = min(r["R"] for r in primary), max(r["R"] for r in primary)
numbers["final"] = {"name": choose(fits), "b": [float(x) for x in final["b"]], "se": [float(x) for x in final["se"]],
                    "t_p": final["t_p"], "s": math.sqrt(final["s2"]), "n": final["n"],
                    "exponent": float(final["b"][1] / CODING["ln R"][1]) if final["terms"] == ["x2"] else None,
                    "constant": float(math.exp(final["b"][0] - final["b"][1] * CODING["ln R"][0] / CODING["ln R"][1]))
                    if final["terms"] == ["x2"] else None,
                    "smearing": float(np.mean(np.exp(final["e"]))),
                    "at_ratio": {str(m): predict(final, 12, m / MASS_PER_MOLAR) for m in (5, 10, 20, 40, 60)}}

# Sensitivity checks: all twelve runs; the measured ratio; P on its plain scale
sens_all, _ = candidate_set(runs, "lnP", coding_for(runs))
sens_meas, _ = candidate_set(primary, "lnP", coding_for(primary, "R_measured"), ratio_key="R_measured")
sens_plain, _ = candidate_set(primary, "P", CODING, scale="plain")


def power_law(f, coding):
    return {"chosen": None, "constant": float(math.exp(f["b"][0] - f["b"][1] * coding["ln R"][0] / coding["ln R"][1])),
            "exponent": float(f["b"][1] / coding["ln R"][1]), "p": f["t_p"][1], "rmse_loo": f["rmse_loo"],
            "r2": f["r2"]}


for r in runs:
    r["lnP_diluate"] = math.log(r["P_diluate"]) if r["P_diluate"] > 0 else None
    r["lnP_sample_corrected"] = math.log(r["P_sample_corrected"])
sens_dil, _ = candidate_set(primary, "lnP_diluate", CODING)
sens_samp, _ = candidate_set(primary, "lnP_sample_corrected", CODING)


def holdout_rmse(groups):
    """Leave a whole group of runs out at a time, refit C1, and predict the runs left out (in P)."""
    misses = []
    for group in groups:
        kept = [r for r in primary if r["run"] not in group]
        X = design(kept, ["x2"], CODING)
        b = np.linalg.lstsq(X, np.array([r["lnP"] for r in kept]), rcond=None)[0]
        for r in primary:
            if r["run"] in group:
                misses.append(r["P"] - math.exp(float(design([r], ["x2"], CODING)[0] @ b)))
    return float(np.sqrt(np.mean(np.square(misses))))


singles = [[r["run"]] for r in primary if not any(r["run"] in g for g in REPEAT_GROUPS)]
numbers["sensitivity"] = {
    "diluate_P": {"chosen": choose(sens_dil), "exponent": float(sens_dil["C1"]["b"][1] / CODING["ln R"][1]),
                  "p": sens_dil["C1"]["t_p"][1], "aicc": {k: f["aicc"] for k, f in sens_dil.items()}},
    "sample_corrected_P": {"chosen": choose(sens_samp), "exponent": float(sens_samp["C1"]["b"][1] / CODING["ln R"][1]),
                           "p": sens_samp["C1"]["t_p"][1]},
    "holdout_repeat_groups": holdout_rmse(REPEAT_GROUPS + singles),
    "holdout_BD_BE_session": holdout_rmse([["BD", "BE"]] + [[r["run"]] for r in primary if r["run"] not in ("BD", "BE")]),
    "all_twelve": {**power_law(sens_all["C1"], coding_for(runs)), "chosen": choose(sens_all),
                   "aicc": {k: f["aicc"] for k, f in sens_all.items()}},
    "measured_ratio": {**power_law(sens_meas["C1"], coding_for(primary, "R_measured")), "chosen": choose(sens_meas),
                       "aicc": {k: f["aicc"] for k, f in sens_meas.items()}},
    "plain_P": {"chosen": choose(sens_plain), "aicc": {k: f["aicc"] for k, f in sens_plain.items()},
                "C1_rmse_loo": sens_plain["C1"]["rmse_loo"], "C1_p": sens_plain["C1"]["t_p"][1]},
    "P_time_mean_max_change_pct": max(abs(r["P_time_mean"] / r["P"] - 1) * 100 for r in runs if r["P_time_mean"]),
    "P_time_mean_AE": next(r["P_time_mean"] for r in runs if r["run"] == "AE")}

# --- Step 6: checks of the final model -----------------------------------------------------------
std_res = final["e"] / np.sqrt(final["s2"] * (1 - final["h"]))
ranks = np.empty(len(primary), int)
ranks[np.argsort(std_res)] = np.arange(1, len(primary) + 1)
z_expected = stats.norm.ppf((ranks - 0.5) / len(primary))
flagged = [r["run"] for r, h, c, sr in zip(primary, final["h"], final["cook"], std_res)
           if h > 2 * final["p"] / final["n"] or c > 4 / final["n"] or abs(sr) > 2]
refits = {}
for drop in flagged:
    kept = [r for r in primary if r["run"] != drop]
    X = design(kept, final["terms"], CODING)
    b_without = np.linalg.lstsq(X, np.array([r["lnP"] for r in kept]), rcond=None)[0]
    refits[drop] = [round(float((b - bw) / se), 2) for b, bw, se in zip(final["b"], b_without, final["se"])]
numbers["checks"] = {"leverage_limit": 2 * final["p"] / final["n"], "cook_limit": 4 / final["n"],
                     "flagged": flagged, "refits": refits, "shapiro_p": float(stats.shapiro(final["e"]).pvalue),
                     "spearman_i": [float(v) for v in stats.spearmanr([r["i"] for r in primary], final["e"])],
                     "rows": [{"run": r["run"], "P": r["P"], "loo": round(float(lp), 2), "h": round(float(h), 2),
                               "r": round(float(sr), 2), "cook": round(float(c), 2)}
                              for r, lp, h, sr, c in zip(primary, final["loo_pred"], final["h"], std_res, final["cook"])]}

# --- Step 7: boosted trees, leave-one-out, as a descriptive benchmark ----------------------------
def planned_current(i):
    return 3 if i < 4 else 6 if i < 9 else 12 if i < 18 else 24


X_raw = np.array([[planned_current(r["i"]), r["R"]] for r in primary])
y_P = np.array([r["P"] for r in primary])


def trees():
    return XGBRegressor(n_estimators=100, max_depth=2, random_state=0)


tree_loo = np.array([float(trees().fit(np.delete(X_raw, k, 0), np.delete(y_P, k)).predict(X_raw[[k]])[0])
                     for k in range(len(primary))])
poly_miss, tree_miss = y_P - final["loo_pred"], y_P - tree_loo
numbers["trees"] = {"rmse_loo": float(np.sqrt(np.mean(tree_miss ** 2))), "mae_loo": float(np.mean(np.abs(tree_miss))),
                    "poly_rmse_loo": final["rmse_loo"], "poly_mae_loo": final["mae_loo"],
                    "poly_closer_in": int(np.sum(np.abs(poly_miss) < np.abs(tree_miss))),
                    "q2": 1 - float(np.sum(tree_miss ** 2)) / float(np.sum((y_P - y_P.mean()) ** 2)),
                    "poly_q2": 1 - float(np.sum(poly_miss ** 2)) / float(np.sum((y_P - y_P.mean()) ** 2)),
                    "loo": {r["run"]: round(float(t), 2) for r, t in zip(primary, tree_loo)}}
tree_all = trees().fit(X_raw, y_P)

# --- Recovery, for Step 8: the same candidate set on the logit of recovery -----------------------
rec_fits, rec_tests = candidate_set(primary, "logit_rec", CODING, scale="logit")
rec_model = rec_fits[choose(rec_fits)]
numbers["recovery_model"] = summary(rec_fits, rec_tests)
numbers["recovery_model"]["at_ratio"] = {str(m): predict(rec_model, 12, m / MASS_PER_MOLAR) for m in (5, 10, 20, 40, 60)}
numbers["recovery_identity"] = {r["run"]: round(r["recovery"] / 100 / (r["P"] / (r["P"] + 2 * r["ratio_offered"])) / r["q"], 3)
                                for r in runs}

# --- Step 8: by feed, the current density with the highest predicted P --------------------------
p_at_5 = {}
for r in primary:
    if r["mass_ratio"] == 5:
        level = 3 if r["i"] < 4 else 6 if r["i"] < 9 else 12
        p_at_5.setdefault(level, []).append(r["P"])
voltages = {}
for r in runs:
    level = 3 if r["i"] < 4 else 6 if r["i"] < 9 else 12 if r["i"] < 18 else 24
    voltages.setdefault(f"{level} mA/cm2, ratio {r['mass_ratio']}, {'standard' if r['standard'] else 'other'}", []).append(r["U_max"])
numbers["setup"] = {"has_current_term": "x1" in final["terms"], "P_at_ratio_5_by_current": p_at_5,
                    "voltages": voltages, "i_range": [min(r["i"] for r in primary), max(r["i"] for r in primary)]}

# --- Step 9: predictions for the next runs -------------------------------------------------------
NEXT_RUNS = [("6 mA/cm², ratio 5", 6, 5), ("12 mA/cm², ratio 5", 12, 5), ("3 mA/cm², ratio 5", 3, 5),
             ("12 mA/cm², ratio 60", 12, 60), ("6 mA/cm², ratio 20", 6, 20), ("12 mA/cm², ratio 20", 12, 20)]
numbers["next_runs"] = [{"setting": label, "P": predict(final, i, m / MASS_PER_MOLAR),
                         "recovery": predict(rec_model, i, m / MASS_PER_MOLAR)} for label, i, m in NEXT_RUNS]

# ================================ figures ==================================================
colour = [BLUE if r["standard"] else ORANGE for r in runs]
ratio_grid = np.exp(np.linspace(math.log(1.2), math.log(20), 300))

# Step 1: where the metal that left the diluate went
fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.8), sharey=True)
for ax, metal in zip(axes, ("Li", "Mg")):
    names = [r["run"] for r in runs]
    lost = np.array([r["inventory"][metal]["dil_lost"] for r in runs])
    parts = [("concentrate", np.array([r["inventory"][metal]["conc_gained"] for r in runs]), BLUE),
             ("electrode rinse", np.array([r["inventory"][metal]["rinse_gained"] for r in runs]), AQUA),
             (f"lab samples (assumed {ASSUMED_SAMPLE_ML} mL each)",
              np.array([r["inventory"][metal]["dil_sampled"] for r in runs]), YELLOW)]
    bottom = np.zeros(len(runs))
    for label, values, col in parts:
        share = 100 * values / lost
        ax.bar(names, share, bottom=bottom, color=col, width=0.65, label=label, edgecolor=SURFACE, linewidth=1)
        bottom += share
    ax.axhline(100, color=INK, linestyle="--", linewidth=1.5)
    ax.set_title(f"{'Lithium' if metal == 'Li' else 'Magnesium'}: where the diluate's loss was found")
    ax.tick_params(axis="x", labelsize=8); ax.grid(axis="x", visible=False)
axes[0].set_ylabel("% of what the diluate lost")
axes[1].legend(loc="upper left", fontsize=8, bbox_to_anchor=(1.0, 1.0))
axes[0].annotate("100 %: all accounted for", (-0.4, 100), textcoords="offset points", xytext=(0, 4), fontsize=8)
fig.suptitle("Mass audit of the GO-10 runs", fontweight="bold", y=1.03)
fig.tight_layout()
save(fig, "step1-mass-audit.png")

# Step 2a: the design
fig, ax = plt.subplots(figsize=(5.8, 3.9))
cells = {}
for r in runs:
    level = 3 if r["i"] < 4 else 6 if r["i"] < 9 else 12 if r["i"] < 18 else 24
    cells.setdefault((level, r["mass_ratio"], r["standard"]), []).append(r["run"])
for (level, mass, std), codes in cells.items():
    ax.scatter(level, mass, s=60 + 50 * (len(codes) - 1), color=BLUE if std else ORANGE, zorder=3,
               edgecolor=SURFACE, linewidth=2)
    ax.annotate(", ".join(codes), (level, mass), textcoords="offset points", xytext=(9, -12 if not std else 6),
                color=INK_2, fontsize=8)
current_axis(ax)
ax.set_yscale("log", base=2); ax.set_yticks([5, 10, 20, 40, 60]); ax.set_yticklabels(["5", "10", "20", "40", "60"])
ax.minorticks_off(); ax.set_xlim(2.4, 36)
ax.set_xlabel("current density, mA/cm²"); ax.set_ylabel("Mg/Li ratio (mass)")
ax.scatter([], [], color=BLUE, label="standard concentrate (primary)")
ax.scatter([], [], color=ORANGE, label="different concentrate (sensitivity)")
ax.legend(loc="upper right", fontsize=8)
ax.set_title("The GO-10 runs: a cross around the base run")
save(fig, "step2-design.png")

# Step 2b: shapes of P
arm_i = [r for r in runs if r["mass_ratio"] == 5]
arm_r = [r for r in primary if abs(r["i"] - 12) < 1]
fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
axes[0].scatter([r["i"] for r in arm_i], [r["P"] for r in arm_i],
                color=[BLUE if r["standard"] else ORANGE for r in arm_i], zorder=3)
current_axis(axes[0])
axes[0].set_xlabel("current density, mA/cm² (ratio 5)"); axes[0].set_ylabel("permselectivity P")
axes[0].set_title("P against current density")
axes[1].scatter([r["mass_ratio"] for r in arm_r], [r["P"] for r in arm_r], color=BLUE, zorder=3)
axes[1].set_xlabel("Mg/Li ratio, mass (12 mA/cm²)"); axes[1].set_title("P against ratio")
axes[2].scatter([math.log(r["R"]) for r in arm_r], [r["P"] for r in arm_r], color=BLUE, zorder=3)
axes[2].set_xlabel("ln R, molar (12 mA/cm²)"); axes[2].set_title("P against ln R")
for ax in axes:
    ax.axhline(1, color=INK_2, linewidth=1, linestyle=":")
fig.suptitle("Permselectivity against each input (GO-10; orange: different concentrate; dotted: no preference)",
             fontweight="bold", y=1.04)
save(fig, "step2-shapes.png")

# Step 3: repeat groups
fig, ax = plt.subplots(figsize=(5.6, 3.4))
for k, group in enumerate(REPEAT_GROUPS):
    members = sorted([r for r in primary if r["run"] in group], key=lambda r: r["P"])
    ys = [m["P"] for m in members]
    ax.scatter([k] * len(ys), ys, color=BLUE, zorder=3)
    for n_m, m in enumerate(members):
        side = 1 if n_m % 2 == 0 else -1
        ax.annotate(f"{m['run']} ({m['date'][5:]})", (k, m["P"]), textcoords="offset points", xytext=(10 * side, -3),
                    ha="left" if side > 0 else "right", color=INK_2, fontsize=8)
    ax.hlines(np.mean(ys), k - 0.18, k + 0.18, color=INK, linewidth=2)
ax.set_xticks([0, 1]); ax.set_xticklabels(["6 mA/cm², ratio 5", "12 mA/cm², ratio 5"])
ax.set_xlim(-0.8, 1.8)
ax.set_ylabel("permselectivity P"); ax.grid(axis="x", visible=False)
ax.set_title("GO-10 repeat runs (date of run) and group averages")
save(fig, "step3-repeats.png")

# Step 4: overlap before and after coding
fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.2))
axes[0].scatter(i_primary, i_primary ** 2, color=BLUE, zorder=3)
axes[0].set_xlabel("i"); axes[0].set_ylabel("i²")
axes[0].set_title(f"Raw: correlation {numbers['coding']['corr_raw']:.2f}")
axes[1].scatter(x_i, x_i ** 2, color=BLUE, zorder=3)
axes[1].set_xlabel("coded x"); axes[1].set_ylabel("x²")
axes[1].set_title(f"Coded: correlation {numbers['coding']['corr_coded']:.2f}")
fig.suptitle("Current density and its square, before and after coding (standard-concentrate runs)",
             fontweight="bold", y=1.04)
save(fig, "step4-coding.png")

# Step 5: the candidates, by AICc and by leave-one-out error
fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.5))
labels = list(CANDIDATES)
aicc = [fits[k]["aicc"] for k in labels]
best_aicc = min(aicc)
ax = axes[0]
bars = ax.bar(labels, [a - best_aicc for a in aicc], color=[BLUE if k == choose(fits) else BAND_DARK for k in labels], width=0.6)
for bb, a in zip(bars, aicc):
    ax.annotate(f"{a - best_aicc:.1f}", (bb.get_x() + bb.get_width() / 2, a - best_aicc), textcoords="offset points",
                xytext=(0, 3), ha="center", color=INK_2, fontsize=8)
ax.axhline(2, color=INK, linestyle="--", linewidth=1.2)
ax.annotate("2: within this, the simpler wins", xy=(0.0, 2), xycoords=("axes fraction", "data"),
            textcoords="offset points", xytext=(4, 4), fontsize=8)
ax.set_ylabel("AICc above the lowest"); ax.grid(axis="x", visible=False)
ax.set_title("Primary criterion: AICc (lower is better)")
ax = axes[1]
loo = [fits[k]["rmse_loo"] if fits[k]["rmse_loo"] is not None else 0 for k in labels]
bars = ax.bar(labels, loo, color=BAND_DARK, width=0.6)
for bb, k, v in zip(bars, labels, loo):
    ax.annotate("n/a" if fits[k]["rmse_loo"] is None else f"{v:.2f}", (bb.get_x() + bb.get_width() / 2, v),
                textcoords="offset points", xytext=(0, 3), ha="center", color=INK_2, fontsize=8)
ax.set_ylabel("leave-one-out RMSE of P"); ax.grid(axis="x", visible=False)
ax.set_title("Supporting: leave-one-out error")
fig.suptitle("The fixed candidate models for ln P (standard-concentrate runs)", fontweight="bold", y=1.04)
save(fig, "step5-candidates.png")

# Step 6: checks of the final model
fig, axes = plt.subplots(2, 2, figsize=(9.6, 7.4))
ax = axes[0, 0]
lim = [0, 7]
ax.plot(lim, lim, color=INK_2, linewidth=1)
ax.scatter(final["loo_pred"], y_P, color=BLUE, zorder=3)
for r, lp, sr in zip(primary, final["loo_pred"], std_res):
    if abs(sr) > 1.3:
        ax.annotate(r["run"], (lp, r["P"]), textcoords="offset points", xytext=(6, -3), fontsize=8, color=INK_2)
ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("predicted P, run left out"); ax.set_ylabel("measured P")
ax.set_title("Parity")
ax = axes[0, 1]
ax.axhline(0, color=INK_2, linewidth=1)
ax.scatter([r["i"] for r in primary], std_res, color=BLUE, zorder=3)
for r, sr in zip(primary, std_res):
    if abs(sr) > 1.3:
        ax.annotate(r["run"], (r["i"], sr), textcoords="offset points", xytext=(6, -3), fontsize=8, color=INK_2)
current_axis(ax); ax.set_ylim(-3, 3)
ax.set_xlabel("current density, mA/cm²"); ax.set_ylabel("standardised residual")
ax.set_title("Misses against current density")
ax = axes[1, 0]
ax.plot([-2, 2], [-2, 2], color=INK_2, linewidth=1)
ax.scatter(z_expected, std_res, color=BLUE, zorder=3)
ax.set_xlabel("expected if normal"); ax.set_ylabel("standardised residual"); ax.set_title("Normal Q–Q")
ax = axes[1, 1]
ax.bar([r["run"] for r in primary], final["cook"], color=BLUE, width=0.6)
ax.axhline(4 / final["n"], color=INK, linestyle="--", linewidth=1.5)
ax.annotate("4/n", (-0.4, 4 / final["n"]), textcoords="offset points", xytext=(0, 4), ha="left", color=INK)
ax.set_ylabel("Cook's distance"); ax.set_title("Influence of each run")
ax.tick_params(axis="x", labelsize=8); ax.grid(axis="x", visible=False)
fig.suptitle("Checking the chosen model for P (standard-concentrate runs)", fontweight="bold", y=1.0)
fig.tight_layout()
save(fig, "step6-checks.png")

# Step 7: polynomial against boosted trees, run by run
fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.6), gridspec_kw={"width_ratios": [1.3, 1]})
ax = axes[0]
xs = np.arange(len(primary))
ax.bar(xs - 0.2, np.abs(poly_miss), width=0.38, color=BLUE, label="polynomial")
ax.bar(xs + 0.2, np.abs(tree_miss), width=0.38, color=ORANGE, label="boosted trees")
ax.set_xticks(xs); ax.set_xticklabels([r["run"] for r in primary], fontsize=8)
ax.set_ylabel("size of the leave-one-out miss in P"); ax.grid(axis="x", visible=False)
ax.legend(loc="upper right", fontsize=8)
ax.set_title("Each run predicted with itself left out")
ax = axes[1]
ax.axvspan(r_lo * MASS_PER_MOLAR, r_hi * MASS_PER_MOLAR, color=BAND, linewidth=0, alpha=0.6)
ax.plot(ratio_grid * MASS_PER_MOLAR, [predict(final, 12, r)["median"] for r in ratio_grid], color=BLUE, label="polynomial")
ax.plot(ratio_grid * MASS_PER_MOLAR, tree_all.predict(np.column_stack([np.full_like(ratio_grid, 12.0), ratio_grid])),
        color=ORANGE, label="boosted trees", drawstyle="steps-mid")
ax.scatter([r["mass_ratio"] for r in arm_r], [r["P"] for r in arm_r], color=INK, zorder=4, s=36, label="runs at 12 mA/cm²")
mass_ratio_axis(ax)
ax.set_xlabel("Mg/Li ratio, mass (shaded: tested range)"); ax.set_ylabel("P at 12 mA/cm²")
ax.set_title("Both fitted to all ten runs")
ax.legend(loc="upper right", fontsize=8)
fig.suptitle("Permselectivity: polynomial against a flexible model (standard-concentrate runs)", fontweight="bold", y=1.03)
fig.tight_layout()
save(fig, "step7-comparison.png")

# Step 8: what the model and the runs say about the setup
fig, axes = plt.subplots(1, 3, figsize=(14.5, 3.8))
ax = axes[0]
pred = [predict(final, 12, r) for r in ratio_grid]
inside = (ratio_grid >= r_lo) & (ratio_grid <= r_hi)
g = ratio_grid[inside] * MASS_PER_MOLAR
ax.fill_between(g, [q["pi"][0] for q, k in zip(pred, inside) if k], [q["pi"][1] for q, k in zip(pred, inside) if k],
                color=BAND, linewidth=0, label="95 % prediction interval (one new run)")
ax.fill_between(g, [q["ci"][0] for q, k in zip(pred, inside) if k], [q["ci"][1] for q, k in zip(pred, inside) if k],
                color=BAND_DARK, linewidth=0, label="95 % confidence interval (typical run)")
ax.plot(g, [q["median"] for q, k in zip(pred, inside) if k], color=BLUE, label="predicted P (median)")
ax.scatter([r["mass_ratio"] for r in primary], y_P, color=INK, zorder=4, s=24, label="standard runs")
ax.axhline(1, color=INK_2, linewidth=1, linestyle=":")
mass_ratio_axis(ax); ax.set_xlabel("Mg/Li ratio of the feed (mass)"); ax.set_ylabel("permselectivity P")
ax.set_title("Predicted P by feed, any current density")
ax.legend(loc="upper right", fontsize=7)
ax = axes[1]
ax.scatter([r["i"] for r in arm_i], [r["P"] for r in arm_i], color=[BLUE if r["standard"] else ORANGE for r in arm_i], zorder=3)
for level, values in sorted(p_at_5.items()):
    ax.hlines(np.mean(values), level * 0.88, level * 1.12, color=INK, linewidth=2)
current_axis(ax)
ax.set_xlabel("current density, mA/cm² (feed ratio 5)"); ax.set_ylabel("permselectivity P")
ax.set_title("Feed ratio 5: runs and averages by current")
ax = axes[2]
ax.axhline(20, color=INK, linestyle="--", linewidth=1.5)
ax.annotate("20 V: the lab's operating limit", (2.6, 20), textcoords="offset points", xytext=(0, 4), color=INK)
ax.scatter([r["i"] for r in runs], [r["U_max"] for r in runs], color=colour, zorder=3)
current_axis(ax); ax.set_ylim(0, 22)
ax.set_xlabel("current density, mA/cm²"); ax.set_ylabel("highest stack voltage, V")
ax.set_title("Measured highest voltage of each run")
fig.suptitle("What the GO-10 runs say about the setup", fontweight="bold", y=1.03)
fig.tight_layout()
save(fig, "step8-setup.png")


def plain_numbers(o):
    if isinstance(o, dict):
        return {str(k): plain_numbers(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain_numbers(v) for v in o]
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


print(json.dumps(plain_numbers(numbers), indent=1))
