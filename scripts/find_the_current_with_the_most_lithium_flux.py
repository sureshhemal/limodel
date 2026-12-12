"""Find, for each feed, the current density that gives the most lithium flux, in one file.

What it does, in order:
    1. Reads the runs through limodel's DataLoader (the CSV files in DATA_DIR).
    2. Works out one row of numbers per GO-10 run from its raw readings: current density, feed
       ratio, lithium and magnesium flux, selectivity, highest stack voltage, permselectivity P,
       lithium recovery, charge per lithium offered and a mass audit.
    3. Keeps the runs made with the standard concentrate, feed and charge.
    4. Fits candidate second-order polynomials in current density and feed ratio to each output,
       and chooses one per output by AICc.
    5. For each feed ratio, searches the current densities that were tested for the one with
       the most lithium flux, and the one with the best selectivity, keeping the stack under 20 V.

As in the GO-10 manuscript, the two fluxes are modelled and the selectivity is their ratio:
    selectivity = J_Li / J_Mg
The main goal is the most lithium flux; selectivity, P and recovery are reported beside it.

Only the reading of the CSV files is imported; every calculation is written out below, with the
reason for each choice next to it. When the lab sends runs at more currents and ratios, convert
them into the CSV files as before and run this file again: nothing here needs to change.

Run from the project folder:
    .venv/bin/python scripts/find_the_current_with_the_most_lithium_flux.py
"""

import math

import numpy as np
from scipy import stats

from limodel.data_loader import DataLoader


# ---------------------------------------------------------------------------------------------
# Constants and the choices behind them
# ---------------------------------------------------------------------------------------------

# Molar masses in g/mol (= mg/mmol). Dividing milligrams by these counts particles (mmol).
# Ions compete for the current one by one, not gram by gram, so wherever ions are compared
# with each other (P, flux, selectivity) they are counted in mmol.
LITHIUM_MOLAR_MASS = 6.94
MAGNESIUM_MOLAR_MASS = 24.305

# Faraday constant, C/mol: the charge carried by one mole of single charges. It turns coulombs
# into moles of charge:  moles of charge = Q / F.
FARADAY = 96485.0

# The current densities the design was planned at. A run's measured current density is never
# exactly the planned one (12.04 to 12.12 for the 12 mA/cm² runs), so each run is matched to the
# nearest planned level, judged on the log scale because the levels were doubled:
#     distance = |ln(i / level)|
# The level is used only to group repeat runs; the model itself uses the measured value.
# Add a level here when the lab runs a new one (for example 18).
DESIGN_CURRENT_DENSITIES = (3.0, 6.0, 12.0, 18.0, 24.0)

# The concentrate tank's starting solution in the standard runs: LiCl at 0.5 g/L. A stronger
# starting concentrate changes the concentration difference across the membrane and the stack
# voltage, so runs that started differently are not the same experiment and are left out.
STANDARD_CONCENTRATE_SALT = "licl"
STANDARD_CONCENTRATE_G_L = 0.5

# Every modelled run's feed was planned at 400 mg/L of lithium; only the magnesium was changed.
# A feed planned with a different lithium level is a different experiment.
PLANNED_LITHIUM_MG_L = 400.0

# Every standard run passed about the same charge per square centimetre of one cell pair:
#     charge per area = Q / 3.6 / A   (mA·h/cm², since 1 mA·h = 3.6 C)
# which is about 48.5 mA·h/cm² (run AE: 1046.9 C / 3.6 / 6 cm² = 48.5). So a higher current means
# a shorter run:  run length (h) = 48.5 / i. A run that passed a very different charge (for example
# BA, 18 hours at 12 mA/cm²) stripped the feed tank much further, so its whole-run result is not
# comparable. Runs within 10 % of the standard charge are kept.
STANDARD_CHARGE_PER_AREA_MAH_CM2 = 48.5
STANDARD_CHARGE_TOLERANCE = 0.10

# The stack's limit: above 20 V the membranes fail (2 V per cell pair × 10 pairs). The voltage
# climbs during a run, so the limit applies to the highest voltage of the run. A current is only
# recommended if the UPPER end of the 95 % range for one new run's highest voltage stays under it,
# so the limit holds for the run the lab will actually make, not just for the average run.
VOLTAGE_LIMIT_V = 20.0

# Feed ratios (Mg/Li by mass) to find the best current for.
RATIOS_TO_PREDICT = (5, 10, 20, 30, 40, 60)

# How finely the current density is searched: this many steps, evenly spaced on the log scale,
# from the lowest to the highest current density tested. Nothing outside the tested range is
# searched: the runs say nothing about it.
CURRENT_SEARCH_STEPS = 241

# The candidate formulas. Each is a piece of the full second-order polynomial in the two coded
# inputs, x_i (current density) and x_R (feed ratio):
#     ŷ = b0 + b1 x_i + b2 x_R + b3 x_i² + b4 x_R² + b5 x_i x_R
# The last one, with every term, is the GO-10 manuscript's model (PolynomialFeatures, degree 2).
# Every candidate is complete: a squared term keeps its straight term, and the interaction keeps
# both straight terms. A bend without a slope would force the curve's peak to sit exactly at the
# middle of the tested range, which nothing justifies. The list is fixed in advance: choosing terms
# by trial and error makes the winner look better than it is.
#     i      current density, in a straight line
#     i²     current density's effect bends: it levels off or peaks
#     R, R²  the same for the feed ratio
#     i·R    the interaction: whether the best current depends on the feed
CANDIDATE_TERMS = (
    (),
    ("i",), ("i", "i²"),
    ("R",), ("R", "R²"),
    ("i", "R"), ("i", "R", "i²"), ("i", "R", "R²"), ("i", "R", "i·R"),
    ("i", "R", "i²", "R²"), ("i", "R", "i²", "i·R"), ("i", "R", "R²", "i·R"),
    ("i", "R", "i²", "R²", "i·R"),
)

# The lab workbook's whole-run values (P in column BI, recovery in AZ, lithium flux in BD,
# ×1000 to mmol/s·m², highest multimeter voltage in column E). The calculation below must give
# the same numbers: this is the check that the formulas and the data were read correctly.
# AE's values come from the corrected workbook named in .env (WORKBOOK), from which the CSV files
# were made: there AE's last concentrate sample reads 200.5 mg/L of lithium, not the original
# 218.5. Its flux cell for AE (BD28) does not follow from that lithium gain, so AE's flux is the
# one worked out through lithium's current efficiency, which does.
WORKBOOK_VALUES = {
    "AJ": (2.14, 22.87, 0.079, 6.60), "AH": (6.19, 36.59, 0.243, 10.03), "AI": (4.70, 37.66, 0.249, 10.22),
    "AE": (4.61, 33.81, 0.456, 15.93), "BD": (3.34, 29.06, 0.327, 15.85), "BE": (2.96, 28.09, 0.310, 16.17),
    "AF": (3.33, 18.15, 0.253, 15.89), "AG": (1.88, 8.18, 0.118, 13.88), "AT": (1.74, 3.69, 0.051, 12.63),
    "AW": (1.79, 2.53, 0.039, 12.44), "AN": (4.49, 39.50, 0.944, 18.32), "AP": (3.11, 26.32, 0.650, 16.79),
}


def main():
    # -----------------------------------------------------------------------------------------
    # 1. Read the runs. Each run carries its power log (stack_readings) and its tank readings,
    #    and each tank reading carries the lab sample drawn at that minute, if any.
    # -----------------------------------------------------------------------------------------
    runs = DataLoader().load()

    # -----------------------------------------------------------------------------------------
    # 2. One row of numbers per GO-10 run
    # -----------------------------------------------------------------------------------------
    rows = []
    for run in runs:
        if run.cem != "GO-10" or not run.include:
            continue

        # --- Charge passed, Q (C) ---------------------------------------------------------
        # No instrument totals the charge; the current was written down every 5 to 30 minutes.
        # So the charge is the area under the current-time curve, added up slice by slice
        # (the trapezoid rule):
        #     Q = Σ ½ (I_k + I_k+1) (τ_k+1 − τ_k)
        # Each slice uses its own gap, so a missed reading needs no special handling.
        # The multimeter current is used, not the supply's: it is what passes through the
        # stack, and every current-based column of the workbook is built from it.
        power_log = [reading for reading in run.stack_readings if reading.meter_current_ma is not None]
        if len(power_log) < 2:
            continue
        charge_c = sum(
            0.5 * (earlier.meter_current_ma + later.meter_current_ma) / 1000
            * (later.minute - earlier.minute) * 60
            for earlier, later in zip(power_log, power_log[1:])
        )

        # --- Current density, i (mA/cm²) -------------------------------------------------
        # The time-weighted average current, per square centimetre of one cell pair:
        #     i = (Q / t_run) × 1000 / A
        # The same current flows through every cell pair in series, so the area is one pair's.
        run_time_s = (power_log[-1].minute - power_log[0].minute) * 60
        current_density = charge_c / run_time_s * 1000 / run.area_cm2
        design_current_density = min(
            DESIGN_CURRENT_DENSITIES, key=lambda level: abs(math.log(current_density / level))
        )
        charge_per_area_mah_cm2 = charge_c / 3.6 / run.area_cm2

        # --- Highest stack voltage (V) -------------------------------------------------------
        # The voltage climbs as the feed tank is stripped of ions, so the run's limit is its
        # highest reading. The multimeter voltage is used, as in the workbook (column E).
        highest_voltage = max(
            reading.meter_voltage_v for reading in run.stack_readings if reading.meter_voltage_v is not None
        )

        # --- Metal in each tank at its first and last sample (mg) -------------------------
        # Volume from the balance:  V = (w − w_empty) / 1000   (L, taking 1 g of water = 1 mL)
        # Metal in the tank:        m = c × V                 (mg)
        # Concentration alone would mislead: the tanks gain and lose water during a run.
        # Only readings with a weight and both lab results count as a sample.
        empty_tank_g = {"dil": run.tare_dil_g, "conc": run.tare_conc_g, "rinse": run.tare_rinse_g}
        sampled = {
            tank: [
                reading for reading in run.tank_readings
                if reading.tank == tank and reading.weight_g is not None and reading.sample is not None
                and reading.sample.li_mg_l is not None and reading.sample.mg_mg_l is not None
            ]
            for tank in empty_tank_g
        }
        if len(sampled["dil"]) < 2 or len(sampled["conc"]) < 2:
            continue

        lithium_mg = {}
        magnesium_mg = {}
        for tank, readings in sampled.items():
            if len(readings) < 2:
                continue
            for moment, reading in (("first", readings[0]), ("last", readings[-1])):
                volume_l = (reading.weight_g - empty_tank_g[tank]) / 1000
                lithium_mg[tank, moment] = reading.sample.li_mg_l * volume_l
                magnesium_mg[tank, moment] = reading.sample.mg_mg_l * volume_l

        # --- What crossed: the concentrate's gain, first sample to last ------------------
        #     Δm = m_last − m_first ;   n = Δm / M   (mmol)
        # What crossed is measured where it arrived, as the workbook and the GO-10 manuscript do.
        lithium_gained_mg = lithium_mg["conc", "last"] - lithium_mg["conc", "first"]
        magnesium_gained_mg = magnesium_mg["conc", "last"] - magnesium_mg["conc", "first"]
        lithium_crossed_mmol = lithium_gained_mg / LITHIUM_MOLAR_MASS
        magnesium_crossed_mmol = magnesium_gained_mg / MAGNESIUM_MOLAR_MASS

        # --- Feed ratio, R (Mg/Li by mass) -------------------------------------------------
        # The planned ratio is the input: it is the recipe the lab set, and how the feeds are
        # named (5 to 60). The measured ratio (the feed tank's first sample) is shown beside it,
        # but is not the input: the outputs are worked out from the same measured concentrations,
        # so using them as the input too would put the same lab error on both sides of the fit.
        planned_ratio = run.mg_feed_mg_l / run.li_feed_mg_l
        first_feed_sample = sampled["dil"][0].sample
        last_feed_sample = sampled["dil"][-1].sample
        measured_ratio = first_feed_sample.mg_mg_l / first_feed_sample.li_mg_l

        # --- Lithium and magnesium flux, J (mmol/s·m²) --------------------------------------
        #     J = n / (N × A × Δτ)
        # Ions cross the N cation-exchange membranes side by side, one per cell pair, so the area
        # they crossed is N × A, not A. Δτ is the time over which n was measured: from the
        # concentrate's first sample to its last.
        sampled_time_s = (sampled["conc"][-1].minute - sampled["conc"][0].minute) * 60
        membrane_area_m2 = run.cell_pairs * run.area_cm2 * 1e-4
        lithium_flux = lithium_crossed_mmol / (membrane_area_m2 * sampled_time_s)
        magnesium_flux = magnesium_crossed_mmol / (membrane_area_m2 * sampled_time_s)

        # --- Selectivity, as in the GO-10 manuscript ----------------------------------------------
        #     selectivity = J_Li / J_Mg = n_Li / n_Mg
        # How many lithium ions arrived for each magnesium ion. For one feed it ranks settings as P
        # does; across feeds it mostly reflects how much lithium each feed offered, so it is used to
        # choose a current for a feed, not to compare feeds.
        selectivity = lithium_flux / magnesium_flux

        # --- A second route to the lithium flux, as a check ------------------------------------------
        # Lithium's share of the charge passed through each membrane (its current efficiency):
        #     η_Li = F × n_Li / (N × Q)
        # and the flux follows from it:  J_Li = η_Li × i / F   (i in A/m²; 1 mA/cm² = 10 A/m²)
        # The two routes must agree when the power log and the samples span the same minutes.
        lithium_current_efficiency = FARADAY * (lithium_crossed_mmol / 1000) / (run.cell_pairs * charge_c)
        lithium_flux_from_efficiency = lithium_current_efficiency * (current_density * 10) / FARADAY * 1000

        # --- Permselectivity, P ------------------------------------------------------------
        #     P = (n_Li / n_Mg) / (c̄_Li / c̄_Mg)
        # The Li/Mg ratio that arrived, over the Li/Mg ratio the membrane was offered.
        # P = 1 means no preference; above 1, lithium is favoured.
        # The feed tank empties during the run, so the "offered" side is an average of its start
        # and end concentrations. The log-mean is used:
        #     c̄ = (c_start − c_end) / ln(c_start / c_end)     (= c_start when the two are equal)
        # It is exact when ions leave in proportion to how many are left, and it is the
        # workbook's choice (column BI). Concentrations are turned into mmol/L so the ratio counts ions.
        lithium_start = first_feed_sample.li_mg_l / LITHIUM_MOLAR_MASS
        lithium_end = last_feed_sample.li_mg_l / LITHIUM_MOLAR_MASS
        magnesium_start = first_feed_sample.mg_mg_l / MAGNESIUM_MOLAR_MASS
        magnesium_end = last_feed_sample.mg_mg_l / MAGNESIUM_MOLAR_MASS
        lithium_offered = (
            (lithium_start - lithium_end) / math.log(lithium_start / lithium_end)
            if lithium_start != lithium_end else lithium_start
        )
        magnesium_offered = (
            (magnesium_start - magnesium_end) / math.log(magnesium_start / magnesium_end)
            if magnesium_start != magnesium_end else magnesium_start
        )
        permselectivity = selectivity / (lithium_offered / magnesium_offered)

        # --- Lithium recovery (%) -------------------------------------------------------------
        #     recovery = 100 × Δm_Li,conc / m_Li,feed tank at the start
        # The share of the lithium on offer that ended up in the concentrate tank. Lithium that
        # reached the electrode rinse is not harvested, so it does not count.
        lithium_recovery_pct = 100 * lithium_gained_mg / lithium_mg["dil", "first"]

        # --- Charge per lithium offered, q -------------------------------------------------------
        #     q = (Q × N / F) / n_Li,offered
        # How hard the run was pushed against how much lithium there was to move. 1 means just
        # enough charge to move all the lithium, had lithium carried all of it. It describes the
        # run; it is not an input, because the design never set it.
        lithium_offered_mmol = lithium_mg["dil", "first"] / LITHIUM_MOLAR_MASS
        charge_per_lithium = (charge_c * run.cell_pairs / FARADAY * 1000) / lithium_offered_mmol

        # --- Mass audit (%) ------------------------------------------------------------------------
        # Ions cannot appear or vanish. What the feed tank lost should be found in the
        # concentrate or the electrode rinse:
        #     gap = 100 × (lost by the feed tank − gained by the concentrate − gained by the rinse)
        #                 / lost by the feed tank
        # 0 % means every ion is accounted for. The samples taken out are left out of the audit:
        # their volumes are not recorded, so a gap here may partly be the samples.
        audit_gaps = []
        for metal_mg in (lithium_mg, magnesium_mg):
            lost_by_feed_tank = metal_mg["dil", "first"] - metal_mg["dil", "last"]
            gained_by_concentrate = metal_mg["conc", "last"] - metal_mg["conc", "first"]
            gained_by_rinse = (
                metal_mg["rinse", "last"] - metal_mg["rinse", "first"] if ("rinse", "first") in metal_mg else 0.0
            )
            audit_gaps.append(
                100 * (lost_by_feed_tank - gained_by_concentrate - gained_by_rinse) / lost_by_feed_tank
            )

        # --- Which runs the model uses, and why the others are left out ----------------------------
        reasons_left_out = []
        if (run.conc_start_salt.lower() != STANDARD_CONCENTRATE_SALT
                or run.conc_start_g_l != STANDARD_CONCENTRATE_G_L):
            reasons_left_out.append(f"concentrate started as {run.conc_start_salt} {run.conc_start_g_l:g} g/L")
        if run.li_feed_mg_l != PLANNED_LITHIUM_MG_L:
            reasons_left_out.append(f"feed planned at {run.li_feed_mg_l:g} mg/L Li")
        if abs(charge_per_area_mah_cm2 / STANDARD_CHARGE_PER_AREA_MAH_CM2 - 1) > STANDARD_CHARGE_TOLERANCE:
            reasons_left_out.append(f"charge {charge_per_area_mah_cm2:.0f} mA·h/cm²")

        rows.append({
            "run": run.run_code,
            "current_density": current_density,
            "design_current_density": design_current_density,
            "run_hours": run_time_s / 3600,
            "planned_ratio": planned_ratio,
            "measured_ratio": measured_ratio,
            "charge_c": charge_c,
            "charge_per_lithium": charge_per_lithium,
            "lithium_flux": lithium_flux,
            "lithium_flux_from_efficiency": lithium_flux_from_efficiency,
            "magnesium_flux": magnesium_flux,
            "selectivity": selectivity,
            "highest_voltage": highest_voltage,
            "permselectivity": permselectivity,
            "lithium_recovery_pct": lithium_recovery_pct,
            "lithium_audit_gap_pct": audit_gaps[0],
            "magnesium_audit_gap_pct": audit_gaps[1],
            "reasons_left_out": reasons_left_out,
        })

    show_runs(rows)
    show_check_against_the_workbook(rows)

    modelled = [row for row in rows if not row["reasons_left_out"]]
    show_runs_used(rows)

    # -----------------------------------------------------------------------------------------
    # 3. Prepare the two inputs
    # -----------------------------------------------------------------------------------------
    # Logarithm: both inputs were doubled at each step (current 3, 6, 12, 24; ratio 5, 10, 20, 40,
    # then 60), and on a log scale each doubling is the same step (ln 2 = 0.69), so the runs are
    # spread evenly.
    #     v = ln i,   v = ln R
    # Coding: rescale each v so the lowest tested value is −1 and the highest +1.
    #     x = (v − v_mid) / v_half,   v_mid = (v_max + v_min) / 2,   v_half = (v_max − v_min) / 2
    # Over the tested range an input and its square rise almost together; coding untangles them,
    # makes each coefficient mean "the change from the middle of the range to its edge" whatever
    # the input's units, and makes the intercept the prediction at the centre of the design.
    log_currents = np.array([math.log(row["current_density"]) for row in modelled])
    log_ratios = np.array([math.log(row["planned_ratio"]) for row in modelled])
    current_middle = (log_currents.max() + log_currents.min()) / 2
    current_half_width = (log_currents.max() - log_currents.min()) / 2
    ratio_middle = (log_ratios.max() + log_ratios.min()) / 2
    ratio_half_width = (log_ratios.max() - log_ratios.min()) / 2
    coded_currents = (log_currents - current_middle) / current_half_width
    coded_ratios = (log_ratios - ratio_middle) / ratio_half_width
    n = len(modelled)

    # The columns each term stands for, on the runs being fitted.
    run_columns = {
        "i": coded_currents, "R": coded_ratios,
        "i²": coded_currents ** 2, "R²": coded_ratios ** 2, "i·R": coded_currents * coded_ratios,
    }

    # -----------------------------------------------------------------------------------------
    # 4. The outputs, each on the scale it is fitted on
    # -----------------------------------------------------------------------------------------
    # Fluxes and P are positive and change by factors, so they are fitted as ln(y): a prediction
    # can never fall below 0, and each step in an input changes the output by the same factor.
    # Turning a predicted ln(y) back with exp gives the median at that setting, not the mean.
    # The voltage adds up across the stack's resistances, so it is fitted on its plain scale.
    # Recovery is a share between 0 and 100 %, so it is fitted as the logit,
    #     logit = ln(f / (1 − f)),   f = recovery / 100
    # which keeps every prediction between 0 and 100 %.
    outputs = {
        "lithium_flux": ("Lithium flux (main output)", "mmol/s·m²", "ln", np.log, np.exp),
        "magnesium_flux": ("Magnesium flux (for selectivity)", "mmol/s·m²", "ln", np.log, np.exp),
        "highest_voltage": ("Highest stack voltage (the 20 V limit)", "V", "plain",
                            lambda volts: volts, lambda volts: volts),
        "permselectivity": ("Permselectivity P (secondary)", "", "ln", np.log, np.exp),
        "lithium_recovery_pct": ("Lithium recovery (secondary)", "%", "logit",
                                 lambda percent: np.log((percent / 100) / (1 - percent / 100)),
                                 lambda logit: 100 / (1 + np.exp(-logit))),
    }

    # Repeat runs: runs at the same planned current level and ratio. How much they disagree is
    # the experiment's own scatter (the pure error), which no model can beat.
    settings = [(row["design_current_density"], round(row["planned_ratio"], 6)) for row in modelled]
    distinct_settings = len(set(settings))

    chosen_models = {}
    for key, (title, unit, scale, to_fit_scale, from_fit_scale) in outputs.items():
        measured = np.array([row[key] for row in modelled])
        y = to_fit_scale(measured)

        # --- The scatter between repeat runs (pure error) -------------------------------------
        #     SS_pe = Σ_groups Σ_runs (y − ȳ_group)²,   ν_pe = Σ_groups (n_group − 1)
        groups = {}
        for setting, value in zip(settings, y):
            groups.setdefault(setting, []).append(value)
        pure_error_ss = sum(((np.array(values) - np.mean(values)) ** 2).sum() for values in groups.values())
        pure_error_df = sum(len(values) - 1 for values in groups.values())

        candidates = []
        for terms in CANDIDATE_TERMS:
            design_matrix = np.column_stack([np.ones(n)] + [run_columns[term] for term in terms])
            coefficient_count = design_matrix.shape[1]
            name = " + ".join(("1",) + terms)

            # --- Can the runs tell this candidate's terms apart? ---------------------------------
            # If one column is (nearly) a combination of the others, least squares cannot say which
            # of them does the work, and their coefficients are meaningless. On a cross-shaped
            # design (current varied at one ratio, the ratio at one current) this is what happens
            # to the interaction:  x_i·x_R ≈ 1 − x_i + x_R  on every run (exact if every run sat
            # exactly on its planned level). The overlap of each column j is measured by its
            # variance inflation factor:
            #     VIF_j = 1 / (1 − r_j²),   r_j² = the R² of a least-squares fit of column j on the others
            # 1 means no overlap; above 10 the column's coefficient cannot be trusted. Such a
            # candidate is reported as "cannot be estimated", not fitted. A candidate also needs at
            # least 2 runs left over (n − 2) to be judged.
            largest_vif = 1.0
            for j in range(1, coefficient_count):
                other_columns = np.delete(design_matrix, j, axis=1)
                fit = np.linalg.lstsq(other_columns, design_matrix[:, j], rcond=None)[0]
                unexplained = ((design_matrix[:, j] - other_columns @ fit) ** 2).sum()
                spread = ((design_matrix[:, j] - design_matrix[:, j].mean()) ** 2).sum()
                largest_vif = max(largest_vif, math.inf if unexplained < 1e-12 * spread else spread / unexplained)
            if largest_vif > 10 or coefficient_count > n - 2:
                candidates.append({"name": name, "terms": terms, "coefficient_count": coefficient_count,
                                   "estimable": False, "largest_vif": largest_vif})
                continue

            # --- Least squares --------------------------------------------------------------
            #     b = (XᵀX)⁻¹ Xᵀ y
            # the coefficients that make the sum of squared misses as small as possible.
            inverse_xtx = np.linalg.inv(design_matrix.T @ design_matrix)
            coefficients = inverse_xtx @ design_matrix.T @ y
            residuals = y - design_matrix @ coefficients
            residual_ss = float((residuals ** 2).sum())
            total_ss = float(((y - y.mean()) ** 2).sum())
            residual_df = n - coefficient_count

            # --- How well it fits ---------------------------------------------------------------
            #     R² = 1 − SS_res / SS_tot      (always rises when a term is added, so never used alone)
            #     s² = SS_res / (n − p)          (the typical miss, squared)
            r_squared = 1 - residual_ss / total_ss
            residual_variance = residual_ss / residual_df

            # --- Whether each term earns its place --------------------------------------------------
            #     se(b_j)² = s² [(XᵀX)⁻¹]_jj ,   t_j = b_j / se(b_j)   compared with t(n − p)
            standard_errors = np.sqrt(residual_variance * np.diag(inverse_xtx))
            p_values = 2 * stats.t.sf(np.abs(coefficients / standard_errors), residual_df)

            # --- How well it predicts a run it has not seen (leave-one-out) ------------------------
            # Hide one run, fit the rest, predict the hidden run, repeat for every run. For least
            # squares no refitting is needed:
            #     miss_k = e_k / (1 − h_kk),   h_kk = the k-th diagonal of X (XᵀX)⁻¹ Xᵀ (the leverage)
            # A run with leverage 1 is passed through exactly whatever it measured, so its
            # leave-one-out miss cannot be worked out. Rounding leaves such a leverage a hair under
            # 1 (0.9999999…), which would divide by almost zero, so anything above 0.999 counts as 1.
            # On the present runs this is AJ, the only run at 3 mA/cm², in every model with i².
            # This is k-fold cross-validation with k = n: with this few runs, a 75/25 split would
            # test on two or three runs, and the verdict would depend on which.
            leverages = np.einsum("ij,jk,ik->i", design_matrix, inverse_xtx, design_matrix)
            if np.all(leverages < 0.999):
                left_out_predictions = from_fit_scale(y - residuals / (1 - leverages))
                left_out_rmse = float(np.sqrt(((measured - left_out_predictions) ** 2).mean()))
            else:
                left_out_rmse = math.nan

            # --- AICc: the score that chooses -----------------------------------------------------
            #     AICc = n ln(SS_res / n) + 2K + 2K(K + 1) / (n − K − 1),   K = p + 1
            # It rewards a small error and charges for every coefficient (K counts the noise level
            # too). The last term corrects the charge for few runs. Lower is better.
            parameter_count = coefficient_count + 1
            aicc = (
                n * math.log(residual_ss / n) + 2 * parameter_count
                + 2 * parameter_count * (parameter_count + 1) / (n - parameter_count - 1)
                if n - parameter_count - 1 > 0 and residual_ss > 0 else math.nan
            )

            # --- Does it miss by more than the repeats scatter? (lack of fit) --------------------------
            #     F_lof = ((SS_res − SS_pe) / (n_settings − p)) / (SS_pe / ν_pe)
            # A p-value above 0.05 means the runs give no evidence against the model; with few
            # repeats the test is weak.
            if distinct_settings > coefficient_count and pure_error_df > 0 and pure_error_ss > 0:
                lack_of_fit_f = ((residual_ss - pure_error_ss) / (distinct_settings - coefficient_count)) / (
                    pure_error_ss / pure_error_df
                )
                lack_of_fit_p = float(stats.f.sf(lack_of_fit_f, distinct_settings - coefficient_count, pure_error_df))
            else:
                lack_of_fit_p = math.nan

            candidates.append({
                "name": name, "terms": terms, "coefficient_count": coefficient_count, "estimable": True,
                "inverse_xtx": inverse_xtx, "coefficients": coefficients, "p_values": p_values,
                "residual_df": residual_df, "residual_sd": math.sqrt(residual_variance),
                "highest_run_leverage": float(leverages.max()),
                "r_squared": r_squared, "aicc": aicc, "left_out_rmse": left_out_rmse,
                "lack_of_fit_p": lack_of_fit_p,
            })

        # --- The choosing rule ------------------------------------------------------------------
        # Among the candidates within 2 AICc of the lowest, take the one with the fewest
        # coefficients; between equally many, the lower AICc. A difference under 2 is not real
        # support for the more complex formula.
        scored = [candidate for candidate in candidates if candidate["estimable"] and not math.isnan(candidate["aicc"])]
        lowest_aicc = min(candidate["aicc"] for candidate in scored)
        chosen = min(
            (candidate for candidate in scored if candidate["aicc"] - lowest_aicc < 2),
            key=lambda candidate: (candidate["coefficient_count"], candidate["aicc"]),
        )
        chosen_models[key] = chosen

        # --- The chosen formula in real units ----------------------------------------------------------
        # On the log scale, with straight terms only, putting x = (ln v − v_mid) / v_half back in
        # gives a power law:
        #     ln ŷ = b0 + b1 (ln i − i_mid) / i_half + b2 (ln R − R_mid) / R_half
        #     ŷ = e^(b0 − b1 i_mid / i_half − b2 R_mid / R_half) × i^(b1 / i_half) × R^(b2 / R_half)
        real_units_formula = "see the coded equation"
        if scale == "ln" and set(chosen["terms"]) <= {"i", "R"}:
            constant = chosen["coefficients"][0]
            powers = ""
            for term, coefficient in zip(chosen["terms"], chosen["coefficients"][1:]):
                middle, half_width = (current_middle, current_half_width) if term == "i" else (ratio_middle, ratio_half_width)
                constant -= coefficient * middle / half_width
                powers += f" × {term}^{coefficient / half_width:.3f}"
            real_units_formula = f"{math.exp(constant):.3f}{powers}"

        show_output_model(title, unit, scale, n, pure_error_ss, pure_error_df, candidates, chosen,
                          current_middle, current_half_width, ratio_middle, ratio_half_width,
                          real_units_formula)

    # -----------------------------------------------------------------------------------------
    # 5. The manuscript's model as published, for comparison
    # -----------------------------------------------------------------------------------------
    # The GO-10 manuscript fitted all six terms to the raw inputs and the raw flux:
    #     J_Li = b0 + b1 i + b2 R + b3 i² + b4 R² + b5 i R
    # It is fitted here on the same runs, so the two can be compared run for run.
    raw_currents = np.array([row["current_density"] for row in modelled])
    raw_ratios = np.array([row["planned_ratio"] for row in modelled])
    raw_flux = np.array([row["lithium_flux"] for row in modelled])
    manuscript_matrix = np.column_stack([
        np.ones(n), raw_currents, raw_ratios, raw_currents ** 2, raw_ratios ** 2, raw_currents * raw_ratios,
    ])
    # The same overlap check as for the candidates: on the raw scale the cross gives
    #     i·R ≈ −60 + 5 i + 12 R   (12 mA/cm² on the ratio arm, ratio 5 on the current arm)
    # so the interaction is again not separable from the other terms.
    manuscript_largest_vif = 1.0
    for j in range(1, manuscript_matrix.shape[1]):
        other_columns = np.delete(manuscript_matrix, j, axis=1)
        fit = np.linalg.lstsq(other_columns, manuscript_matrix[:, j], rcond=None)[0]
        unexplained = ((manuscript_matrix[:, j] - other_columns @ fit) ** 2).sum()
        spread = ((manuscript_matrix[:, j] - manuscript_matrix[:, j].mean()) ** 2).sum()
        manuscript_largest_vif = max(manuscript_largest_vif, math.inf if unexplained < 1e-12 * spread else spread / unexplained)
    manuscript_result = None
    if manuscript_largest_vif <= 10 and n > manuscript_matrix.shape[1]:
        inverse_xtx = np.linalg.inv(manuscript_matrix.T @ manuscript_matrix)
        coefficients = inverse_xtx @ manuscript_matrix.T @ raw_flux
        residuals = raw_flux - manuscript_matrix @ coefficients
        leverages = np.einsum("ij,jk,ik->i", manuscript_matrix, inverse_xtx, manuscript_matrix)
        manuscript_result = {
            "coefficients": coefficients,
            "r_squared": 1 - (residuals ** 2).sum() / ((raw_flux - raw_flux.mean()) ** 2).sum(),
            "left_out_rmse": (
                float(np.sqrt(((residuals / (1 - leverages)) ** 2).mean()))
                if np.all(leverages < 0.999) else math.nan
            ),
        }
    show_manuscript_model(manuscript_result, manuscript_largest_vif, chosen_models["lithium_flux"])

    # -----------------------------------------------------------------------------------------
    # 6. For each feed, the current with the most lithium flux, and the one with the best
    #    selectivity, under the voltage limit
    # -----------------------------------------------------------------------------------------
    # For every current density on a fine log-spaced grid across the tested range, each output is
    # predicted from its chosen model. At a setting with its row of terms x0:
    #     ŷ0 = x0 · b,   h0 = x0 (XᵀX)⁻¹ x0ᵀ,   t = t(0.975, n − p)
    #     typical run:  ŷ0 ± t s √h0          (where the average run at that setting lies)
    #     one new run:  ŷ0 ± t s √(1 + h0)    (where your next single run will land)
    # A current is allowed only if one new run's highest voltage, at the upper end of its range,
    # stays under the limit. Among the allowed currents:
    #     most lithium flux:    the largest predicted J_Li
    #     best selectivity:     the largest predicted J_Li / J_Mg = e^(ln Ĵ_Li − ln Ĵ_Mg)
    # A setting whose h0 is larger than every fitted run's leverage lies further from the runs
    # than any of them (for example a high current at a high ratio on a cross-shaped design).
    # The model is extrapolating there, so such a setting is flagged.
    search_currents = np.exp(np.linspace(log_currents.min(), log_currents.max(), CURRENT_SEARCH_STEPS))
    best_settings = []
    for ratio in RATIOS_TO_PREDICT:
        if not raw_ratios.min() <= ratio <= raw_ratios.max():
            best_settings.append((ratio, None))
            continue
        search_columns = {
            "i": (np.log(search_currents) - current_middle) / current_half_width,
            "R": np.full(CURRENT_SEARCH_STEPS, (math.log(ratio) - ratio_middle) / ratio_half_width),
        }
        search_columns["i²"] = search_columns["i"] ** 2
        search_columns["R²"] = search_columns["R"] ** 2
        search_columns["i·R"] = search_columns["i"] * search_columns["R"]

        predicted = {}
        for key, model in chosen_models.items():
            matrix = np.column_stack([np.ones(CURRENT_SEARCH_STEPS)] + [search_columns[term] for term in model["terms"]])
            fitted = matrix @ model["coefficients"]
            leverage = np.einsum("ij,jk,ik->i", matrix, model["inverse_xtx"], matrix)
            one_run_half_width = stats.t.ppf(0.975, model["residual_df"]) * model["residual_sd"] * np.sqrt(1 + leverage)
            predicted[key] = {
                "fitted": fitted,
                "one_run_low": fitted - one_run_half_width,
                "one_run_high": fitted + one_run_half_width,
                "extrapolating": leverage > model["highest_run_leverage"] + 1e-9,
            }

        allowed = predicted["highest_voltage"]["one_run_high"] <= VOLTAGE_LIMIT_V
        if not allowed.any():
            best_settings.append((ratio, "no tested current keeps one new run under the voltage limit"))
            continue
        lithium_flux_grid = np.exp(predicted["lithium_flux"]["fitted"])
        selectivity_grid = np.exp(predicted["lithium_flux"]["fitted"] - predicted["magnesium_flux"]["fitted"])
        most_flux_index = int(np.where(allowed, lithium_flux_grid, -np.inf).argmax())
        best_selectivity_index = int(np.where(allowed, selectivity_grid, -np.inf).argmax())
        # When both goals land on the same current there is no trade-off to show, so one line.
        goals = (
            {"both goals": most_flux_index}
            if most_flux_index == best_selectivity_index
            else {"most lithium flux": most_flux_index, "best selectivity": best_selectivity_index}
        )

        settings_for_ratio = []
        for goal, index in goals.items():
            settings_for_ratio.append({
                "goal": goal,
                "current_density": float(search_currents[index]),
                # The standard charge ties the run length to the current: t = 48.5 mA·h/cm² / i.
                "run_hours": STANDARD_CHARGE_PER_AREA_MAH_CM2 / float(search_currents[index]),
                "lithium_flux": float(lithium_flux_grid[index]),
                "lithium_flux_low": float(np.exp(predicted["lithium_flux"]["one_run_low"][index])),
                "lithium_flux_high": float(np.exp(predicted["lithium_flux"]["one_run_high"][index])),
                "selectivity": float(selectivity_grid[index]),
                "voltage": float(predicted["highest_voltage"]["fitted"][index]),
                "voltage_high": float(predicted["highest_voltage"]["one_run_high"][index]),
                "permselectivity": float(np.exp(predicted["permselectivity"]["fitted"][index])),
                "recovery": float(100 / (1 + np.exp(-predicted["lithium_recovery_pct"]["fitted"][index]))),
                "at_the_edge": index in (0, CURRENT_SEARCH_STEPS - 1),
                "extrapolating": any(bool(output["extrapolating"][index]) for output in predicted.values()),
            })
        best_settings.append((ratio, settings_for_ratio))

    show_best_settings(best_settings)

    # -----------------------------------------------------------------------------------------
    # 7. The final polynomials, written out with their constants
    # -----------------------------------------------------------------------------------------
    # Each chosen model is fitted on the coded inputs:
    #     ŷ = b0 + b1 x_i + b2 x_R + b3 x_i² + b4 x_R² + b5 x_i x_R     (only the chosen terms)
    # To use it without coding, put the coding in. Writing L_i = ln i and L_R = ln R,
    #     x_i = a_i L_i + d_i,   a_i = 1 / i_half,   d_i = −i_mid / i_half   (and the same for R)
    # and multiplying out every term gives a polynomial in L_i and L_R:
    #     ŷ = c0 + c1 L_i + c2 L_R + c3 L_i² + c4 L_R² + c5 L_i L_R
    # with, from each term:
    #     b1 x_i      → b1 a_i L_i + b1 d_i
    #     b3 x_i²     → b3 a_i² L_i² + 2 b3 a_i d_i L_i + b3 d_i²
    #     b5 x_i x_R  → b5 a_i a_R L_i L_R + b5 a_i d_R L_i + b5 d_i a_R L_R + b5 d_i d_R
    # (b2 and b4 the same way as b1 and b3, with R). Both forms give the same predictions.
    current_slope, current_shift = 1 / current_half_width, -current_middle / current_half_width
    ratio_slope, ratio_shift = 1 / ratio_half_width, -ratio_middle / ratio_half_width
    final_polynomials = []
    for key, model in chosen_models.items():
        title, unit, scale = outputs[key][:3]
        b = dict(zip(("1",) + model["terms"], model["coefficients"]))
        b_i, b_r = b.get("i", 0.0), b.get("R", 0.0)
        b_ii, b_rr, b_ir = b.get("i²", 0.0), b.get("R²", 0.0), b.get("i·R", 0.0)
        expanded = {
            "1": (b["1"] + b_i * current_shift + b_r * ratio_shift + b_ii * current_shift ** 2
                  + b_rr * ratio_shift ** 2 + b_ir * current_shift * ratio_shift),
            "ln i": (b_i * current_slope + 2 * b_ii * current_slope * current_shift
                     + b_ir * current_slope * ratio_shift),
            "ln R": (b_r * ratio_slope + 2 * b_rr * ratio_slope * ratio_shift
                     + b_ir * current_shift * ratio_slope),
            "(ln i)²": b_ii * current_slope ** 2,
            "(ln R)²": b_rr * ratio_slope ** 2,
            "ln i · ln R": b_ir * current_slope * ratio_slope,
        }
        # On the log scale with straight terms only, the expanded form is a power law:
        #     ln ŷ = c0 + c1 ln i + c2 ln R   →   ŷ = e^c0 × i^c1 × R^c2
        power_law = None
        if scale == "ln" and not {"i²", "R²", "i·R"} & set(model["terms"]):
            power_law = (math.exp(expanded["1"]), expanded["ln i"], expanded["ln R"])
        final_polynomials.append({
            "title": title, "unit": unit, "scale": scale, "name": model["name"],
            "coded": list(zip(("1",) + model["terms"], model["coefficients"])),
            "expanded": expanded, "power_law": power_law,
        })

    show_final_polynomials(final_polynomials, current_middle, current_half_width, ratio_middle, ratio_half_width)


# ---------------------------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------------------------

def show_heading(text):
    print()
    print(text)
    print("=" * len(text))


def show_runs(rows):
    show_heading("1. One row per GO-10 run, worked out from the raw readings")
    print(f"{'Run':<4} {'i':>6} {'Hours':>6} {'R plan':>7} {'R meas':>7} {'q':>5} {'J_Li':>6} {'J_Li*':>6} "
          f"{'J_Mg':>6} {'Select':>7} {'V max':>6} {'P':>5} {'Rec %':>6} {'Li gap':>7} {'Mg gap':>7}")
    for row in rows:
        print(f"{row['run']:<4} {row['current_density']:>6.2f} {row['run_hours']:>6.1f} "
              f"{row['planned_ratio']:>7.1f} {row['measured_ratio']:>7.2f} {row['charge_per_lithium']:>5.2f} "
              f"{row['lithium_flux']:>6.3f} {row['lithium_flux_from_efficiency']:>6.3f} "
              f"{row['magnesium_flux']:>6.3f} {row['selectivity']:>7.2f} {row['highest_voltage']:>6.2f} "
              f"{row['permselectivity']:>5.2f} {row['lithium_recovery_pct']:>6.2f} "
              f"{row['lithium_audit_gap_pct']:>6.0f}% {row['magnesium_audit_gap_pct']:>6.0f}%")
    print("i in mA/cm²; fluxes in mmol/s·m²; J_Li* is the lithium flux worked out through lithium's current")
    print("efficiency; Select = J_Li / J_Mg. The audit gaps leave out the samples taken (volumes not recorded).")


def show_check_against_the_workbook(rows):
    show_heading("2. Check against the lab workbook (calculated / workbook)")
    print(f"{'Run':<4} {'P':>13} {'Recovery %':>15} {'Li flux':>15} {'Highest V':>15}")
    for row in rows:
        if row["run"] not in WORKBOOK_VALUES:
            continue
        workbook_p, workbook_recovery, workbook_flux, workbook_voltage = WORKBOOK_VALUES[row["run"]]
        agrees = (abs(row["permselectivity"] - workbook_p) < 0.01
                  and abs(row["lithium_recovery_pct"] - workbook_recovery) < 0.01
                  and abs(row["lithium_flux"] - workbook_flux) < 0.001
                  and abs(row["highest_voltage"] - workbook_voltage) < 0.01)
        print(f"{row['run']:<4} {row['permselectivity']:>6.2f}/{workbook_p:<6.2f} "
              f"{row['lithium_recovery_pct']:>7.2f}/{workbook_recovery:<7.2f} "
              f"{row['lithium_flux']:>7.3f}/{workbook_flux:<7.3f} "
              f"{row['highest_voltage']:>7.2f}/{workbook_voltage:<7.2f}  {'agrees' if agrees else 'DIFFERS'}")


def show_runs_used(rows):
    show_heading("3. The runs the model uses (standard concentrate, feed and charge)")
    used = [row["run"] for row in rows if not row["reasons_left_out"]]
    print("Used:", ", ".join(used), f"({len(used)} runs)")
    for row in rows:
        if row["reasons_left_out"]:
            print(f"Left out {row['run']}: {'; '.join(row['reasons_left_out'])}")


def show_output_model(title, unit, scale, n, pure_error_ss, pure_error_df, candidates, chosen,
                      current_middle, current_half_width, ratio_middle, ratio_half_width, real_units_formula):
    show_heading(f"4. {title}")
    scale_name = {"ln": "ln(output)", "plain": "the output as measured", "logit": "logit(output)"}[scale]
    pure_error_sd = math.sqrt(pure_error_ss / pure_error_df) if pure_error_df else math.nan
    print(f"Fitted on {scale_name} of {n} runs. Coding: x_i = (ln i − {current_middle:.3f}) / {current_half_width:.3f}, "
          f"x_R = (ln R − {ratio_middle:.3f}) / {ratio_half_width:.3f}")
    print(f"Scatter between repeats on that scale: {pure_error_sd:.3f} ({pure_error_df} degrees of freedom)")
    print()
    print(f"{'Candidate':<26} {'p':>2} {'R²':>6} {'AICc':>8} {'Above best':>11} {'LOO miss':>9} {'Lack of fit p':>14}")
    lowest = min(candidate["aicc"] for candidate in candidates if candidate["estimable"] and not math.isnan(candidate["aicc"]))
    for candidate in candidates:
        if not candidate["estimable"]:
            print(f"{candidate['name']:<26} {candidate['coefficient_count']:>2}   cannot be estimated with these runs "
                  f"(terms overlap, largest VIF {candidate['largest_vif']:.0f})")
            continue
        marker = "  <- chosen" if candidate is chosen else ""
        print(f"{candidate['name']:<26} {candidate['coefficient_count']:>2} {candidate['r_squared']:>6.3f} "
              f"{candidate['aicc']:>8.2f} {candidate['aicc'] - lowest:>11.2f} {candidate['left_out_rmse']:>9.3f} "
              f"{candidate['lack_of_fit_p']:>14.3f}{marker}")
    print(f"LOO miss is the typical miss on a run left out, in {unit or 'units of P'}.")
    print()
    coded_equation = " ".join(
        f"{coefficient:+.3f}{'' if term == '1' else ' x_' + term.replace('·', '·x_')} (p {p_value:.3f})"
        for coefficient, term, p_value in zip(chosen["coefficients"], ("1",) + chosen["terms"], chosen["p_values"])
    )
    print(f"Chosen: {chosen['name']}")
    print(f"   {scale_name} = {coded_equation}")
    print(f"   In real units (i in mA/cm², R = Mg/Li by mass): {real_units_formula}")


def show_manuscript_model(manuscript_result, largest_vif, chosen_flux_model):
    show_heading("5. The manuscript's model as published: all six terms, raw inputs, raw lithium flux")
    if manuscript_result is None:
        print(f"Cannot be estimated with these runs (terms overlap, largest VIF {largest_vif:.0f}): on a cross-shaped")
        print("design the interaction i·R is nearly a combination of the other terms. It is fitted once runs")
        print("cover current and ratio together.")
        return
    b = manuscript_result["coefficients"]
    print(f"J_Li = {b[0]:+.4f} {b[1]:+.4f} i {b[2]:+.4f} R {b[3]:+.5f} i² {b[4]:+.6f} R² {b[5]:+.5f} i·R")
    print(f"R² {manuscript_result['r_squared']:.3f}, LOO miss {manuscript_result['left_out_rmse']:.3f} mmol/s·m²; "
          f"the chosen model's LOO miss: {chosen_flux_model['left_out_rmse']:.3f}")


def show_best_settings(best_settings):
    show_heading(f"6. The best current for each feed, keeping one new run under {VOLTAGE_LIMIT_V:g} V")
    print(f"{'Ratio':>5}  {'Goal':<17} {'i':>6} {'Hours':>6} {'J_Li':>6} {'One new run':>15} {'Select':>7} "
          f"{'V':>5} {'V high':>7} {'P':>5} {'Rec %':>6}  Notes")
    for ratio, settings in best_settings:
        if settings is None:
            print(f"{ratio:>5}  outside the tested range of ratios, not predicted")
            continue
        if isinstance(settings, str):
            print(f"{ratio:>5}  {settings}")
            continue
        for setting in settings:
            notes = []
            if setting["at_the_edge"]:
                notes.append("at the edge of the tested currents")
            if setting["extrapolating"]:
                notes.append("further from the runs than any run (extrapolating)")
            print(f"{ratio:>5}  {setting['goal']:<17} {setting['current_density']:>6.2f} {setting['run_hours']:>6.1f} "
                  f"{setting['lithium_flux']:>6.3f} {setting['lithium_flux_low']:>6.3f} to {setting['lithium_flux_high']:<5.3f} "
                  f"{setting['selectivity']:>7.2f} {setting['voltage']:>5.1f} {setting['voltage_high']:>7.1f} "
                  f"{setting['permselectivity']:>5.2f} {setting['recovery']:>6.1f}  {'; '.join(notes)}")
    print("i in mA/cm²; J_Li in mmol/s·m² (median, with where one new run should land 19 times in 20);")
    print("V is the predicted highest voltage and V high the upper end for one new run.")


def show_final_polynomials(final_polynomials, current_middle, current_half_width, ratio_middle, ratio_half_width):
    show_heading("7. The final polynomials (i in mA/cm², R = Mg/Li by mass, ln = natural log)")
    print(f"Coding:  x_i = (ln i − {current_middle:.4f}) / {current_half_width:.4f}     "
          f"x_R = (ln R − {ratio_middle:.4f}) / {ratio_half_width:.4f}")
    left_side = {"ln": "ln y", "plain": "y", "logit": "ln(y / (100 − y))"}
    turn_back = {"ln": "y = e^(…)", "plain": "", "logit": "y = 100 / (1 + e^−(…))"}
    coded_name = {"1": "", "i": " x_i", "R": " x_R", "i²": " x_i²", "R²": " x_R²", "i·R": " x_i x_R"}
    for polynomial in final_polynomials:
        print()
        unit = f" ({polynomial['unit']})" if polynomial["unit"] else ""
        print(f"{polynomial['title']}{unit}, terms {polynomial['name']}")
        coded = " ".join(f"{coefficient:+.4f}{coded_name[term]}" for term, coefficient in polynomial["coded"])
        print(f"   coded:      {left_side[polynomial['scale']]} = {coded}")
        expanded = " ".join(
            f"{coefficient:+.4f}{'' if term == '1' else ' ' + term}"
            for term, coefficient in polynomial["expanded"].items() if coefficient != 0 or term == "1"
        )
        print(f"   expanded:   {left_side[polynomial['scale']]} = {expanded}")
        if polynomial["power_law"]:
            constant, current_power, ratio_power = polynomial["power_law"]
            powers = "".join(
                f" × {name}^{power:.4f}" for name, power in (("i", current_power), ("R", ratio_power)) if power != 0
            )
            print(f"   real units: y = {constant:.4f}{powers}")
        elif turn_back[polynomial["scale"]]:
            print(f"   real units: {turn_back[polynomial['scale']]}, with (…) the expanded line")


if __name__ == "__main__":
    main()
