# Scientific review of the lithium extraction modelling plan

Reviewed 9 October 2026. Source: `plan-for-building-the-model.md`, all nine steps; supporting `polynomial.md`, the workbook, CSV files, figure-generation code, and the supplied GO/Na manuscript. This review leaves the plan and experimental data unchanged.

The plan makes sense as an exploratory model of **whole-run Li/Mg separation under the tested protocol**. Its data tracing, simple models, diagnostics and proposed blind experiments are useful. It does not yet establish the best current density or a generally optimal extraction process. The largest limitations are unresolved inventories, differences between nominal repeats, and a design that cannot identify the current–composition interaction.

## What I checked numerically

I independently calculated concentrate gains, feed inventories, P, recovery and charge from raw workbook concentrations, weights, tares and current logs. I also fitted the log-ratio model with a separate statsmodels calculation, without running the figure generator or changing files.

| Quantity | Independent result | Assessment |
|---|---:|---|
| AE whole-run P | 5.7910 | Agrees with the plan |
| AE Li recovery | 38.2749% | Agrees |
| AE integrated charge | 1046.91 C | Agrees |
| All 12 runs: fitted power law | P = 4.3795 R^−0.3611 | Agrees with 4.38 R^−0.36 |
| Same model: R² on log P | 0.5433 | Agrees |
| Same fixed model: LOO RMSE on P | 1.2721 | Agrees |
| Pooled repeat standard deviation | 1.3943 | Agrees |
| q across all 12 runs | 0.7979–1.1304 | Wider than the plan's 0.87–1.04 |

These checks establish arithmetic consistency, not measurement validity or causality. The XGBoost numbers were reviewed through the supplied code and tables, rather than independently rerun.

## Review of every step

| Step | Verdict | Revision needed |
|---|---|---|
| 1. Derived run quantities | Mostly sound definitions | Correct inventories for sampling and other reservoirs; distinguish net recovery from transport; verify density, actual feed and charge |
| 2. Inspect design and trends | Sound and necessary | Treat off-arm predictions as unvalidated; make differing concentrate conditions a primary analysis restriction |
| 3. Repeat scatter | Correct variance arithmetic | Establish what changed between repeats; separate reproducibility from pure error; correct statements about detectable differences |
| 4. Logarithms and coding | Sensible numerical choices | Present log R as an empirical candidate, not a required consequence of transport physics |
| 5. Model selection | Needs substantial revision | Compare complete candidate models; allow joint linear/quadratic current terms; remove the requirement that every coefficient be significant |
| 6. Diagnostics | Useful | Non-significant diagnostic tests do not validate assumptions; distinguish log-scale median predictions from means |
| 7. Flexible benchmark | Optional | Remove the one-pure-error improvement threshold and claims of completeness when trees lose |
| 8. Optimisation | Premature as a final optimum | Optimise current for a specified feed; report candidates, uncertainty and actual tested feasibility |
| 9. Blind experiments | Strongest part of the plan | Keep test protocol identical; compare transformed intervals correctly; replicate cross-factor comparisons |

## Findings and recommended changes

### 1. Treat mass closure as a prerequisite for interpreting membrane performance

The large gaps in the plan are real: for example, AE's Li gap is approximately −2%, but its Mg gap is 48.5%; AW has approximately 63.2% Li and 67.7% Mg gaps. For AI, concentrate-based P is about 4.70 whereas diluate-based P is about 1.81. That difference is scientifically consequential.

Conservation applies to the **whole experimental system**, including samples, tubing, stack channels, rinse, any make-up additions and membrane inventory. It does not require every milligram lost from the diluate tank to appear in the concentrate tank. The statement that the rinse is never used in any calculation should change: it belongs in a conservation audit if ions can reach it.

For each ion, calculate initial inventory plus recorded additions against final inventory in all relevant reservoirs plus withdrawn samples and other quantified exits. Document whether tank weights were taken before or after sampling to avoid double counting. Do not assume membrane adsorption explains a deficit without checking whether the required uptake is physically plausible.

A sample-corrected concentrate gain is its final-minus-initial inventory **plus ion removed in concentrate samples, minus ion deliberately added**, with consistent endpoint conventions. Report tank harvest and total recovered inventory separately if both matter.

Retain imperfect runs transparently for exploratory analysis. Until the gaps are explained or bounded, describe P as an apparent operational selectivity and qualify mechanistic and optimum claims. Similar scatter from two disagreeing methods does not establish that either method is accurate.

### 2. More magnesium does not necessarily reduce normalised selectivity

Step 5 says the ratio effect on P is certain because magnesium competes for current. This combines two different quantities.

With the plan's definitions, and R̄ = c̄Mg/c̄Li:

`tLi, conditional on Li and Mg = P / (P + 2 R̄)`.

If **P stays constant**, increasing R̄ already reduces the lithium share. Therefore a falling Li transport fraction or recovery does not prove that P must fall. The observed decrease in P is an empirical finding; its mechanism could involve changes in transport resistance, ionic strength, partitioning or concentration polarisation.

The primary modelling study [Wang and Lin, Membrane Design Principles for Ion-Selective Electrodialysis](https://pmc.ncbi.nlm.nih.gov/articles/PMC10882969/) examines the roles of membrane structure and concentration polarisation in Li/Mg separation. It supports considering operating-dependent selectivity rather than a universal monotonicity rule.

Change “must decrease” to “decreases in the present dataset.” Do not justify candidate ordering or reject curves solely through that asserted law.

### 3. The current-selection ladder can miss the very peak you want to find

The ladder stops if the linear current term fails. But a peaked response can have weak or zero linear slope near its centre and strong quadratic curvature. Requiring a significant linear term before testing curvature can exclude a genuine optimum.

Compare a small set of complete models, including the ratio-only model and a model containing **both current and current squared**. Test the two current terms jointly when assessing curvature. Keep lower-order terms when retaining higher-order terms even if their individual p-values exceed 0.05. Intercept significance should not determine eligibility; it depends on centring and response scale.

Likewise, a significant lack-of-fit test in a simple model should motivate considering an adequate richer model, not automatically stopping the search and retaining something simpler. Fix one primary selection criterion; report AICc, prediction errors and statistical tests as supporting evidence instead of requiring several different criteria to agree exactly.

The plan openly reports changing the ladder after seeing the data. That transparency is good, but the current findings remain exploratory. Freeze the revised choices before prospective validation.

### 4. Make the standard-concentrate runs the primary analysis

AN and AP change both current level and starting concentrate composition/strength. The data cannot distinguish a 24 mA/cm² effect from those changes. A coloured marker does not control that confounding.

Fit the primary model to the ten standard-concentrate runs, and use AN/AP as a separate sensitivity analysis. I found the nominal-ratio model remains similar after removing them: **P = 4.4279 R^−0.3659**, with fixed-model LOO RMSE **1.3961**. This supports the ratio association while providing no estimate of standard-concentrate performance at 24 mA/cm².

With only these observations, adding concentrate indicators would not recover an independently identified current effect.

### 5. Reassess “identical” repeats using actual feed and charge

The full workbook gives:

| Run | Measured starting Li, mg/L | q |
|---|---:|---:|
| AE | 403.1 | 0.9311 |
| BD | 333.5 | 1.1123 |
| BE | 337.5 | 1.1304 |
| AW | 463.7 | 0.7979 |

AE, BD and BE match nominal settings, but their measured lithium inventories and charge per lithium differ. These differences may reflect preparation changes or analytical variability; their source requires investigation. They also change the depletion trajectory used to calculate whole-run P.

Keep nominal design labels for grouping, but report actual composition, starting volume, q, temperature, membrane identity/batch and conditioning alongside them. Do not call the entire between-run variance irreducible pure error until potential systematic changes have been considered. A parsimonious model may still omit q because its effect is not identifiable here; justify that omission through the design, not the outdated range.

Use time-weighted current: `Ī = Q / elapsed time`, followed by `i = Ī / area`. An ordinary average of irregularly spaced readings weights densely sampled periods too heavily.

The current-meter explanation also needs checking against the wiring: in one series circuit, supply and meter measure the same current apart from measurement errors; the stack does not independently choose a smaller current. Using the calibrated meter is reasonable, but document any actual parallel paths before interpreting discrepancies as bypass current.

### 6. Report nominal and measured feed ratios separately

AE's nominal Mg/Li mass ratio is 5, but its initial measured concentrations give **1657/403.1 = 4.11**, or molar R = **1.174** rather than **1.428**. AW's measured mass ratio is approximately 47.0 rather than 60.

The nominal ratio answers a recipe-setting question. The measured ratio describes the solution actually presented to the membrane. Keep both and show sensitivity to this choice. Using measured ratios gave an all-run trend of **P = 4.2941 R^−0.3808**, so the broad association persists.

Do not silently replace nominal predictors with measured values: P itself uses measured diluate concentrations, so shared analytical errors can couple the predictor and response. Investigate preparation and ICP dilution/recovery checks before attributing that sensitivity to transport physics.

### 7. Keep P's definition, but qualify its physical interpretation

The molar net-gain ratio divided by the diluate molar ratio is dimensionally consistent; the factor of two cancels when equivalent transport and equivalent concentrations are used consistently. The plan's correction to the erroneous no-preference value of 0.5 is justified.

However, endpoint concentrate gain measures **net accumulation**, affected by diffusion, sampling and inventory changes. It is not gross forward crossing or an intrinsic membrane permeability ratio. The workbook's tLi is the Li share of the **measured Li-plus-Mg net charge**, not necessarily its share of all electrical current.

The logarithmic mean is exactly a time mean for exponential concentration decay. It is an approximation for an arbitrary batch depletion history. Compare it with trapezoidal time means using the intermediate ICP samples. I found AE's P becomes approximately **5.926** rather than **5.791** using time means, a 2.3% difference; the largest difference among these 12 runs was approximately 2.6%. This choice is a smaller issue than the mass gaps, but its assumption should be explicit.

At high salinity, concentration-based P is an operational convention; activities and membrane partitioning matter for mechanistic interpretation. A Nernst-type logarithm of activity does not mathematically require P to be linear in log R.

### 8. Repeat standard deviation is not a minimum resolvable difference

The calculated sPE = 1.394 is a standard deviation for one observation under the pooling assumptions. The standard deviation of the difference between two independent runs is **√2 sPE = 1.972**, not 1.394. The plan's “two runs typically differ by 30%” needs that distinction.

Replicated group means can detect effects smaller than the standard deviation of an individual run. More replication reduces uncertainty in the variance estimate and the group mean; it does **not** necessarily reduce the underlying variance itself.

Consequently, “within one pure error of the optimum” is a heuristic operating window, not evidence of statistical equivalence. Use a declared practically meaningful P difference and confidence intervals for setting contrasts. Also distinguish a confidence interval for expected performance from a prediction interval for one future run. [NIST explains regression mean-response intervals](https://www.itl.nist.gov/div898/handbook/pmd/section5/pmd511.htm).

### 9. Qualify lack-of-fit and residual-test results

The pure-error and lack-of-fit equations are standard under their assumptions. Exact lack-of-fit partitioning requires replicates at identical predictor combinations. Grouping slightly different measured currents as intended repeats is an approximation; batch changes make its interpretation weaker.

Only three pure-error degrees of freedom give a very uncertain denominator. A large lack-of-fit p-value means insufficient evidence to reject that model, not proof that all real structure has been captured. Likewise, Shapiro–Wilk p = 0.90 with twelve observations does not establish normality or independence. [NIST's lack-of-fit guidance](https://www.itl.nist.gov/div898/handbook/pmd/section4/pmd446.htm) specifies identical-condition replication and recommends graphical checks alongside the test.

Do not attribute all variance unexplained by R² to repeat noise: unmeasured conditions, systematic errors and model inadequacy remain possibilities.

### 10. LOO is useful, but its selected-model score is exploratory

The reported 1.27 RMSE is reproducible for the fixed log-ratio model. Because the same runs informed candidate ordering, transformation and final selection, it is not an independent evaluation of the entire model-building procedure.

Either freeze a small candidate set now and rely on the new blind runs for final validation, or repeat the entire selection procedure inside an outer validation loop. Use batch or setting-group holdouts as sensitivity checks when the intended claim concerns a new batch or new settings. Run-level LOO answers a different question when another nominal repeat remains in training. [Scikit-learn's nested-validation example](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html) explains selection-induced optimism.

Do not overinterpret the small error difference between raw-P and log-P models: 1.29 versus 1.27 does not establish clear predictive superiority. A log model is nevertheless a sensible way to maintain positive predictions.

### 11. The tree benchmark cannot certify the polynomial

It is reasonable to show that this fixed XGBoost configuration performs poorly on twelve runs. That does not demonstrate that the polynomial contains every learnable relationship, or that other flexible models cannot improve prediction.

Remove the requirement that trees improve RMSE by more than sPE. A difference of **1.394** would require a model with RMSE 1.272 to be beaten by a negative RMSE, which is impossible. Compare paired prediction losses descriptively and judge practical benefit; any tuning or changes based on this comparison belong inside validation or await blind tests.

Step 7 can be optional. It is less valuable than resolving inventories and repeating the candidate settings.

### 12. Recovery cannot be inferred from P alone

The relation `recovery fraction = q ηnet P / (P + 2 R̄)` is algebraically exact if ηnet is defined from the same net Li/Mg gains as P. That makes it a consistency identity, not independent mechanistic evidence. P and recovery share the same measured Li gain.

Predicting recovery requires q and net efficiency as well as P and R̄. The calculated net Li-plus-Mg charge efficiencies in these runs span approximately **0.50–0.66**. Missing net charge could reflect co-ion leakage, shunt currents, back-diffusion, measurement errors or other transport; these measurements alone do not identify where it went.

Expanding the dataset would permit a bounded recovery model, such as a logit-scale model for fractions strictly between zero and one. A log-recovery model is usable locally but does not enforce the upper 100% bound. For log P, simple exponentiation estimates a conditional median; a conditional mean needs a retransformation correction under stated error assumptions.

### 13. Reframe the optimisation for the feed the lab actually has

The current model decreases monotonically with R and omits current. Its optimum is therefore the lowest tested ratio and **every current tied**. It cannot select 6 mA/cm². The two runs at that level make it a sensible experimental candidate, rather than an established optimum.

For an actual brine, fix the feed composition and ask which current/charge protocol gives the best selectivity, with recovery reported. If feed pretreatment is a decision variable, its cost and lithium losses also belong in the comparison. Selecting the least magnesium-rich feed is an easier-separation result, not an optimisation of the membrane operation for an existing brine.

A grid over the enclosing rectangle includes combinations unsupported by the cross design. Even some combinations within the design's convex hull depend on the untested additive/no-interaction assumption. Treat these as experiment proposals rather than validated operating settings.

Keep 20 V as the lab's stated stack operating constraint, not a universal membrane breakdown threshold or a substitute for limiting-current evidence. Check the whole run under matching feed, concentrate, flow and temperature. Passing the voltage limit at one ratio does not establish it at all ratios.

### 14. Strengthen the prospective tests while preserving their comparability

The proposed 6, 12 and 3 mA/cm² repeats at ratio 5, the ratio-60 repeat, and the off-arm 6 mA/cm²/ratio-20 run are well chosen for follow-up. Randomise order where practical, record membrane/batch history, and include contemporaneous repeats at both currents for a chosen higher ratio. One off-arm run can challenge additivity but will estimate an interaction imprecisely.

Keep starting concentrate identical to the training protocol. A lithium-free concentrate may improve analytical sensitivity at high ratio, but it changes gradients and transport; use a paired protocol experiment rather than treating it as a blind validation under unchanged conditions.

For a log model, exponentiated prediction intervals are asymmetric. Check **lower ≤ measured P ≤ upper**, or check residuals on the log scale. The Step 9 absolute-error/half-width expression is valid only on a scale with symmetric bounds.

The binomial coverage check is an approximation: all predictions share fitted coefficients and runs may share batch effects, so misses are not guaranteed independent Bernoulli events. Multiple misses warrant investigation of both model calibration and protocol changes; they do not uniquely prove that intervals were too narrow.

## Practical revision order

1. Finish the raw-data audit, including all twelve runs, sampling inventories, actual feed, q and workbook/CSV agreement.
2. Resolve or bound mass-balance uncertainty before interpreting P as membrane selectivity.
3. Fit a primary model under the standard-concentrate protocol and show a short, fixed set of complete candidates.
4. Report the decreasing ratio association as exploratory; do not claim a chosen current.
5. Freeze predictions and run the contemporaneous repeats plus cross-factor experiments.
6. Update the model and optimise current at a specified feed only when those comparisons support it.

The existing workbook supports an exploratory decreasing P-versus-ratio association and a proposal to test 6 mA/cm² at nominal mass ratio 5. It does not yet support a scientifically established “best selectivity setup.”
