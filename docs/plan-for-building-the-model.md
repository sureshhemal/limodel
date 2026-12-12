# Plan for building the model

The steps from the lab's data to a polynomial for permselectivity, and from the polynomial to the
most selective setup. Each step answers four questions: **What** it produces,
**Why** it is needed, **How** it is done, and its **Results**: what it shows on the lab's real
runs. The reviewers asked for quantitative results rather than description, so every Results
section is a number, a table or a figure.

**Scope: GO-10 membranes, permselectivity.** The model is built from the GO-10 runs; runs on every
other membrane are left out. Its output is the permselectivity P, how strongly the membrane favours
lithium over magnesium, and its job is to find, for a given feed, the most selective way to run the
stack. This is the GO-10 manuscript's question, with magnesium in place of sodium. Lithium recovery
and lithium flux are modelled the same way and reported beside the answer in Step 8, so that the
cost in lithium and the speed are visible. The stack voltage can be modelled later.

**Status of the results.** The results below are exploratory. The same twelve runs informed the
choices made along the way, and the ions do not yet balance between the tanks (Step 1), so P is an
*apparent* selectivity until that is explained. The candidate models and the rules for choosing
between them are now fixed; the real test is the set of new runs in Step 9, predicted before they
are made.

## Glossary

<details open>
<summary><strong>The science words used in this plan, in plain terms</strong></summary>

#### The process and the equipment

| Term | What it means | In this project |
|---|---|---|
| Ion | an atom that carries an electric charge, because it has lost or gained electrons. Salts dissolved in water split into ions | lithium (Li⁺), magnesium (Mg²⁺) and sodium (Na⁺) |
| Cation | a positively charged ion | Li⁺ and Mg²⁺ are the cations that compete to cross the membrane |
| Valence, or charge number | how many charges an ion carries | Li⁺ carries 1, Mg²⁺ carries 2. A magnesium ion uses up twice as much of the charge passed as a lithium ion |
| Brine | very salty water, such as from salt lakes or seawater desalination, from which lithium can be extracted | the feed imitates a brine: lithium plus a lot of magnesium |
| Electrodialysis | a way of separating ions with electricity: a current pulls ions out of one stream, through membranes, into another | the bench stack every run used |
| Membrane, ion-exchange membrane | a thin sheet that lets ions of one charge through and blocks the other | the cation-exchange membrane (CEM) lets cations through; the anion-exchange membrane (AEM, AR 204 here) lets negative ions through |
| GO-10 | the lab's modified cation-exchange membrane: the commercial CR671 coated with graphene oxide (GO) at 10 mg/L, plus a coating that favours lithium | the only membrane this plan models |
| Pristine, CR671 | the unmodified commercial membrane | left out of the model |
| Stack, cell pair | the stack is the pile of membranes the current passes through; a cell pair is one CEM plus one AEM | 10 cell pairs, 6 cm² of membrane each |
| Diluate (`dil`) | the tank whose ions are pulled out: it starts as the feed and gets weaker during the run | where the lithium on offer is measured |
| Concentrate (`conc`) | the tank that receives the ions that crossed: it gets stronger during the run | where the lithium collected is measured |
| Electrode rinse | a salt solution (2 % Na₂SO₄) that flows past the electrodes only | not part of P or recovery, but it gains lithium and magnesium during a run, so it is part of the mass audit |
| Feed | the solution the diluate starts as | 400 mg/L of lithium and 2000 to 24 000 mg/L of magnesium |
| Starting concentrate | what the concentrate tank holds before the run starts | normally LiCl at 0.5 g/L; AN started with NaCl at 5 g/L and AP with LiCl at 5 g/L |

#### Amounts and units

| Term | What it means | In this project |
|---|---|---|
| Concentration | how much of a substance is dissolved per litre, here in milligrams per litre (mg/L) | measured by the lab for every sample (`samples.csv`) |
| Mole, millimole (mmol) | a count of particles: one mole is about 6 × 10²³ of them. Chemistry counts ions in moles, because ions react and compete one by one, not gram by gram | milligrams are turned into millimoles by dividing by the molar mass |
| Molar mass | the mass of one mole of a substance | lithium 6.94 g/mol, magnesium 24.305 g/mol |
| Equivalent (eq, meq) | moles times charge: a measure of how much charge a set of ions carries | 1 mmol of Mg²⁺ is 2 meq; 1 mmol of Li⁺ is 1 meq |
| Mass balance, mass audit | ions cannot appear or vanish: what leaves the diluate must be found somewhere, in the concentrate, the electrode rinse, the samples taken, or the stack. The audit compares them, as a check on the measurements | it does not yet close for the GO-10 runs ([The mass audit](#the-mass-audit)) |
| Mg/Li ratio, by mass and by moles | how much magnesium there is for each lithium. By mass compares milligrams; by moles compares numbers of ions. Mass ratio × 6.94 / 24.305 = molar ratio | the runs are named by mass ratio (5 to 60), and the model uses it too; the molar ratio (1.43 to 17.1) is used where ions are counted ([Feed ratio](#feed-ratio)) |
| Planned and measured ratio | the planned ratio is the recipe the feed was made up to; the measured ratio is what the lab found in the feed's first sample | the planned ratio is the model's input; the measured one, 22 % below to 5 % above it, is a sensitivity check |

#### Electricity

| Term | What it means | In this project |
|---|---|---|
| Current | how much electric charge flows per second, in amperes (A) or milliamperes (mA) | the multimeter current is the one used ([Which current](#which-current)) |
| Current density | the current divided by the membrane area it passes through, in mA/cm²: how hard each square centimetre is pushed | one of the model's two inputs, 3 to 12 mA/cm² in the primary runs ([Current density](#current-density)) |
| Voltage | the electrical push needed to drive the current through the stack, in volts (V) | 20 V is the lab's operating limit for this stack |
| Charge | current × time: the total electricity passed over a run, in coulombs (C). Every 96 485 C (one faraday) can carry one mole of single positive charges across a membrane | 1039 to 1056 C per run, nearly the same in every run ([building blocks](#building-blocks)) |
| Faraday constant | the charge carried by one mole of single charges: 96 485 C/mol. It turns coulombs into moles of charge | used in charge per lithium offered |
| Charge per lithium offered, q | how much charge a run passed compared with how much lithium there was to move. 1 means just enough to move all the lithium, had lithium alone carried the current | 0.80 to 1.13 across the runs; not a model input, because the design never set it ([Charge per lithium offered](#charge-per-lithium-offered)) |
| Run length | how long the current ran | tied to current density, because every run passed the same charge: 3 mA/cm² ran 16 h, 24 mA/cm² ran 2 h |
| Limiting current | the most current a membrane can carry before the ions next to it run out; pushing harder then splits water or moves the wrong ions | it depends on the feed's composition and falls as the diluate is stripped during a run; whether the best current density depends on the ratio is what the runs off the cross in Step 9 test |
| Conductivity | how easily a solution carries current; saltier water conducts better | a stronger starting concentrate lowers the stack voltage, which is why AN and AP's voltages cannot stand in for the standard runs |

#### How well lithium is separated

| Term | What it means | In this project |
|---|---|---|
| Flux | how much of an ion crosses each square metre of membrane per second (for example meq/s·m²): the speed of transport | lithium flux is reported beside P and recovery ([Lithium flux](#lithium-flux)); 0.039 to 0.944 mmol/s·m² in the GO-10 runs. The manuscript models lithium and sodium flux |
| Transport number | the share of the charge carried by each ion. As the workbook computes it, for lithium n_Li / (n_Li + 2 n_Mg): lithium's share of the lithium-plus-magnesium charge that arrived in the concentrate, not of all the current | reported by the workbook (columns BG, BH); not used by the model |
| Current efficiency | the share of the current that did useful work, moving the ion wanted | in the manuscript (Eq 2) and the workbook (column BJ, for lithium); used here only to check the lithium flux ([Lithium flux](#lithium-flux)) |
| Selectivity | how strongly the membrane favours one ion over another | what this plan's model is about |
| Permselectivity, P | the Li/Mg ratio that arrived in the concentrate, divided by the Li/Mg ratio the membrane was offered. 1 means no preference; above 1, lithium is favoured. A P of 3 means lithium got through three times more easily than its share of the feed | the model's output ([Permselectivity](#permselectivity)); 1.7 to 6.2 in the GO-10 runs, measured from the concentrate's gain. It measures *net* arrival, so it is an apparent selectivity, not a property of the membrane alone |
| Log-mean concentration | an average of the start and end concentrations | used for the "offered" part of P; it makes P exact if P stays the same throughout a run (Step 1). Weighting the intermediate samples by time instead changes P by 2.6 % at most |
| Lithium recovery | the share of the lithium on offer that ended up in the concentrate, in % | reported beside the answer in Step 8 ([Lithium recovery](#lithium-recovery)); 2.5 to 39.5 % in the GO-10 runs |
| Back-diffusion | ions drifting back from the concentrate to the diluate, from strong to weak, against the current | a possible reason long, slow runs (like AJ, 16 h) collect less |
| Nernst–Planck equation | the physics of how ions move: pushed by the electric field and spreading from strong to weak concentration | the manuscript uses it to explain its trend; this plan does not |

#### Modelling words

| Term | What it means | In this project |
|---|---|---|
| Input, output | what is chosen at the bench, and what is measured as a result | inputs: current density and Mg/Li ratio; output: P |
| Polynomial model, surrogate | a simple equation fitted to the runs that stands in for experiments that were not done | the fixed candidates C0 to C4 ([The candidates](#the-candidates)) |
| AICc | a score that balances how well a model fits against how many terms it uses; lower is better. The "c" corrects it for few runs | the one rule that chooses between the candidates ([Choosing the model](#choosing-the-model)) |
| Q², η and other reused letters | $`Q^2`$ (a score of prediction), the learning rate $`\eta`$ of Step 7, and $`\eta_{\text{net}}`$ of Step 8 are unrelated to the charge $`Q`$ and to $`q`$; their subscripts or context keep them apart | |
| Confidence and prediction interval | a confidence interval says where the *typical* P at a setting lies; a prediction interval, wider, says where *one new run* will land | both are given for every prediction ([The uncertainty of the prediction](#the-uncertainty-of-the-prediction)) |
| Repeat runs, pure error | runs made at the same planned settings; how much they disagree is the experiment's own scatter | AH, AI and AE, BD, BE ([Pooling the scatter](#pooling-the-scatter)); whether runs made months apart differ more than runs made together is not yet known |
| Leave-one-out | fit the model without one run, predict that run, and repeat for every run: a test of prediction that uses every run | supporting evidence; optimistic here, because the same runs shaped the choices ([How well it predicts runs it has not seen](#how-well-it-predicts-runs-it-has-not-seen)) |
| Boosted trees, XGBoost | a flexible model made of many small yes-or-no rules, used as a check on the polynomial | Step 7 ([One tree](#one-tree)) |

</details>

## The path at a glance

From the data files to the polynomial, every step and every decision on one page. Read it from
top to bottom; each step is explained in full below.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 360}, "themeVariables": {"edgeLabelBackground": "#dfe6ee"}}}%%
flowchart TD
    start(["Start"])
    files[/"Input: the four data files<br>runs.csv · stack_readings.csv<br>tank_readings.csv · samples.csv"/]
    keep{"GO-10 run, marked to include,<br>with its readings<br>and lab results?"}
    leave["Leave the run out,<br>and note why"]
    row["<b>Step 1</b> · Work out one row per run<br>inputs: current density, Mg/Li ratio<br>output: permselectivity P"]
    audit{"Do the run's ions<br>balance in the mass audit?"}
    report["Report the gap and ask the lab;<br>keep the run, and call P apparent"]
    standard{"Did it start with the<br>standard concentrate?"}
    sensitivity["Use it only as a<br>sensitivity check"]
    look["<b>Step 2</b> · Plot P<br>against each input"]
    noise["<b>Step 3</b> · Measure the scatter in P<br>between repeat runs"]
    prep["<b>Step 4</b> · Take logarithms and<br>rescale both inputs to −1 … +1"]
    fit["<b>Step 5</b> · Fit the fixed candidate models<br>C0 to C4 to ln P"]
    choose["Take the lowest AICc;<br>a simpler model within 2 units wins"]
    check["<b>Step 6</b> · Check the misses<br>and each run's influence"]
    pattern{"Do the misses<br>show a pattern?"}
    record["Record it; the candidate set<br>stays fixed until the new runs"]
    decides{"Does one run<br>decide the result?"}
    lab{"Does the lab find<br>a mistake in that run?"}
    fix["Correct the run's readings"]
    trees["<b>Step 7</b> · Fit a flexible model, boosted trees,<br>and compare run by run"]
    better{"Do the trees predict<br>better, run by run?"}
    shape["Report it: a shape may be missing;<br>test it with the new runs"]
    poly[/"Output: one polynomial<br>for permselectivity P"/]
    stop(["End"])

    start --> files --> keep
    keep -->|No| leave
    keep -->|Yes| row --> audit
    audit -->|No| report --> standard
    audit -->|Yes| standard
    standard -->|No| sensitivity
    standard -->|Yes| look --> noise --> prep --> fit --> choose --> check --> pattern
    pattern -->|Yes| record --> decides
    pattern -->|No| decides
    decides -->|Yes| lab
    lab -->|Yes| fix --> row
    lab -->|No, keep it| trees
    decides -->|No| trees
    trees --> better
    better -->|Yes| shape --> poly
    better -->|No| poly
    poly --> stop
```

| Shape | Means |
|---|---|
| Rounded box | where the path starts and ends |
| Slanted box | what goes in (the data files) and what comes out (the polynomial) |
| Rectangle | something that is done |
| Diamond | a question; the path follows the answer, Yes or No |

The polynomial is then used in Step 8, to find, for a given feed, the current density with the
highest predicted P, and tested in Step 9 on runs it has never seen.

This plan is the only source for the model: every decision about it is recorded here and nowhere
else. The per-run quantities are defined in [Step 1](#step-1-one-row-of-numbers-per-run), and the
equation the model arrives at in [Step 5](#the-chosen-equation).

| Step | Status |
|---|---|
| 1. One row of numbers per run | to do |
| 2. Look at the data before fitting | to do |
| 3. Measure the scatter between repeat runs | to do |
| 4. Prepare the inputs | to do |
| 5. Fit the candidate models and choose one | to do |
| 6. Check the chosen model | to do |
| 7. Compare with a flexible model | to do |
| 8. Find the most selective setup for a given feed | to do |
| 9. Test on runs the model has never seen | to do |

<details open>
<summary><strong>The GO-10 runs used in the results</strong></summary>

Every Results section is worked on the lab's real GO-10 runs. They are the GO-10 runs fed with
400 mg/L of lithium that passed the standard charge, about 48.5 mA·h per cm² of membrane. Every
number is taken from the lab's workbook (`ED_data_from M-BF(Updated).xlsx`).

| Run | Date | Current density (mA/cm²) | Mg/Li ratio, mass (planned molar) | Measured feed: Li (mg/L), mass ratio | q | Concentrate at the start | P | Lithium recovery (%) | Lithium flux (mmol/s·m²) | Highest stack voltage (V) | Used as |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AJ | 2026-07-22 | 3.06 | 5 (1.43) | 416, 4.58 | 0.91 | LiCl, 0.5 g/L | 2.14 | 22.87 | 0.079 | 6.60 | primary |
| AH | 2026-07-16 | 6.08 | 5 (1.43) | 400, 5.08 | 0.95 | LiCl, 0.5 g/L | 6.19 | 36.59 | 0.243 | 10.03 | primary |
| AI | 2026-07-18 | 6.11 | 5 (1.43) | 396, 4.87 | 0.96 | LiCl, 0.5 g/L | 4.70 | 37.66 | 0.249 | 10.22 | primary |
| AE | 2026-07-09 | 12.12 | 5 (1.43) | 403, 4.11 | 0.93 | LiCl, 0.5 g/L | 5.79 | 38.27 | 0.516 | 15.93 | primary |
| BD | 2026-09-24 | 12.06 | 5 (1.43) | 334, 4.72 | 1.11 | LiCl, 0.5 g/L | 3.34 | 29.06 | 0.327 | 15.85 | primary |
| BE | 2026-09-24 | 12.05 | 5 (1.43) | 338, 5.26 | 1.13 | LiCl, 0.5 g/L | 2.96 | 28.09 | 0.310 | 16.17 | primary |
| AF | 2026-07-11 | 12.12 | 10 (2.86) | 423, 9.37 | 0.90 | LiCl, 0.5 g/L | 3.33 | 18.15 | 0.253 | 15.89 | primary |
| AG | 2026-07-12 | 12.11 | 20 (5.71) | 427, 16.28 | 0.87 | LiCl, 0.5 g/L | 1.88 | 8.18 | 0.118 | 13.88 | primary |
| AT | 2026-08-29 | 12.04 | 40 (11.42) | 405, 35.32 | 0.90 | LiCl, 0.5 g/L | 1.74 | 3.69 | 0.051 | 12.63 | primary |
| AW | 2026-09-03 | 12.03 | 60 (17.13) | 464, 46.99 | 0.80 | LiCl, 0.5 g/L | 1.79 | 2.53 | 0.039 | 12.44 | primary |
| AN | 2026-08-13 | 24.11 | 5 (1.43) | 361, 4.57 | 1.04 | **NaCl, 5 g/L** | 4.49 | 39.50 | 0.944 | 18.32 | sensitivity |
| AP | 2026-08-19 | 24.06 | 5 (1.43) | 369, 4.28 | 1.01 | **LiCl, 5 g/L** | 3.11 | 26.32 | 0.650 | 16.79 | sensitivity |

Where each number comes from in the workbook, on each run's sheet: P and recovery are the whole-run
values in columns BI and AZ (the last sample against the first); the lithium flux is the whole-run
value in column BD, on the same row as P; current density is the charge
summed from the multimeter column F, divided by the run time and the area; the planned ratio is cell
E4; the measured feed is the diluate's first sample (cells AT8 and AV8); the voltage is the highest
multimeter reading in column E.

- **Not yet in the data files:** BD and BE (repeats of AE's settings, run two and a half months later), and
  AW's lab results. Once they are, every result is redone from the data files by the project's own
  code, and should agree with these.
- **The primary analysis uses the ten runs that started with the standard concentrate.** AN and AP
  started with a stronger one, so their 24 mA/cm² results cannot be told apart from the change of
  concentrate; they are a sensitivity check only.
- **Not used:** BA (ran 18 hours, so it passed a different charge), and BB, BC and BF (other
  feeds).

</details>

---

## Step 1: One row of numbers per run

<details open>
<summary><strong>What</strong></summary>

For every GO-10 run, one row of numbers: the two inputs the model learns from, current density
$`i`$ and Mg/Li feed ratio $`R`$, and the output it predicts, permselectivity $`P`$. Lithium
recovery and lithium flux are worked out too, for Step 8. Charge per lithium offered $`q`$ is worked out
for every run as well, to describe it, but is not a model input (see
[Charge per lithium offered](#charge-per-lithium-offered)).

</details>

<details open>
<summary><strong>Why</strong></summary>

A model learns only from input–output pairs, one per experiment, and everything after this step
(the fit, the checks, the recommendation) inherits any error in these numbers. So every number is
calculated from the raw readings (tank weights, lab concentrations, meter readings) by stated
equations, never copied from a derived cell, and every definition follows the lab's workbook so
that each result can be checked against the lab's own. P is the output because the question, as in
the GO-10 manuscript, is which setup moves lithium most selectively past magnesium. Recovery and
lithium flux are worked out beside it, because a very selective setup can still move very little
lithium (recovery), or move it slowly (flux).

</details>

<details open>
<summary><strong>How</strong></summary>

Each symbol below has one meaning only. Current density is $`i`$, never $`J`$.

**Where the definitions come from.** The lab's workbook (`ED_data_from M-BF(Updated).xlsx`) is the
source: every definition below follows it, and names the workbook columns it matches. Cell
references are to the run sheets (`New_set_…`), using run AE's rows; the whole-run results are in
row 28. Where the GO-10 manuscript defines a quantity differently, a **Differs from the
manuscript** note says how.

#### The two tanks the calculations use

| Tank | CSV label | What happens to it |
|---|---|---|
| Diluate | `dil` | starts as the feed (lithium and magnesium); loses ions as they cross the membranes |
| Concentrate | `conc` | receives what crossed; this is where the lithium is collected |

So what **crossed** is measured as the gain in the concentrate, and what was **on offer** is
measured in the diluate at the start. The third tank, the electrode rinse (`rinse`), flows past
the electrodes. It is not part of P or recovery, but it gains lithium and magnesium during a run,
so it is part of the [mass audit](#the-mass-audit).

#### The row each run produces

Every run is boiled down to six numbers: the two inputs the model learns from, $`q`$, which
describes the run, the output P, and the recovery and lithium flux reported in Step 8. One of them,
the feed ratio, is read almost straight from the CSV files. The other five need the building blocks
that follow, which is why the building blocks come first.

| Number | Role | Calculated from |
|---|---|---|
| Current density, $`i`$ | input | **[charge passed](#building-blocks)**, divided by the run time and the membrane area (`runs.csv` → `area_cm2`) |
| Mg/Li feed ratio, $`R`$ | input | planned feed concentrations (`runs.csv` → `li_feed_mg_l`, `mg_feed_mg_l`); no building block needed. The measured ratio, from the diluate's first sample, is reported beside it |
| Charge per lithium offered, $`q`$ | describes the run (not a model input) | **[charge passed](#building-blocks)**, the number of cell pairs (`runs.csv` → `cell_pairs`), and the lithium in the diluate at the start (**[metal in a tank](#building-blocks)** → **[moles](#building-blocks)**) |
| Permselectivity, $`P`$ | output | the lithium and magnesium that crossed into the concentrate (**[metal that crossed](#building-blocks)** → **[moles](#building-blocks)**), and the diluate's concentrations at its first and last samples |
| Lithium recovery | reported in Step 8 | the lithium that crossed into the concentrate (**[metal that crossed](#building-blocks)**), and the lithium in the diluate at the start (**[metal in a tank](#building-blocks)**) |
| Lithium flux, $`J_{\text{Li}}`$ | reported in Step 8 | the lithium that crossed into the concentrate (**[metal that crossed](#building-blocks)** → **[moles](#building-blocks)**), the time between the first and last samples, the membrane area per cell pair (`runs.csv` → `area_cm2`) and the number of cell pairs (`runs.csv` → `cell_pairs`) |

The building blocks in **bold** link to the table that defines them, in the next section. Each of
the six numbers then has its own section below, under *Inputs* and *Outputs*.

#### Which current

The current is recorded twice: by the power supply (`supply_current_a`) and by a multimeter
(`meter_current_ma`). Every current $`I`$ below is the multimeter current, turned from mA into A,
as in the workbook: every current-based column (G, H, I, J, L) is calculated from the multimeter
column F, and the supply column D is never used.

The two readings differ, and by a nearly constant amount: the supply reads 8.7 to 9.7 mA more than
the multimeter in every run, whether the stack carries 18 mA or 145 mA and whether its voltage is
6.6 V or 18 V. In run AE that is about 0.082 A against 0.0727 A, 11 % less; at 3 mA/cm² it is 32 %.
A fixed offset that does not grow with the voltage points to an instrument offset rather than a
path that conducts current around the stack, which would carry more current at higher voltage.
The choice matters most for the slowest run: on the supply's reading, AJ's current density would
be about 4.5 mA/cm² instead of 3.06. **Question for the lab:** check both instruments against a
reference. Separately, current can bypass the membranes inside the stack, through the shared rinse
or the manifolds; neither instrument can see that, since such a path carries current that has
already passed through both.

#### Building blocks

| Quantity | Equation | Meaning | Where the values are (CSV files and models) | Used by |
|---|---|---|---|---|
| Volume in a tank | $`\displaystyle V = \frac{w - w_0}{1000}`$ (L) | balance reading less the empty tank, taking 1 g = 1 mL | $`w`$: CSV `tank_readings.csv` → `weight_g`; Model `TankReading.weight_g`<br> $`w_0`$: CSV `runs.csv` → `tare_conc_g`, `tare_dil_g` or `tare_rinse_g`, matching the reading's `tank`; Model `Run.tare_conc_g`, `Run.tare_dil_g`, `Run.tare_rinse_g`<br>Workbook: columns AJ (concentrate) and AR (diluate) | [Metal in a tank](#building-blocks) (*V*) |
| Metal in a tank | $`\displaystyle m = c\,V`$ (mg) | lab concentration (mg/L) times volume; concentration alone means little because the tanks gain and lose water all run | $`c`$: CSV `samples.csv` → `li_mg_l` or `mg_mg_l`, joined to its tank reading on `run_code`, `minute`, `tank`; Model `Sample.li_mg_l`, `Sample.mg_mg_l`, reached as `TankReading.sample`<br> $`V`$: the row above<br>Workbook: e.g. `AL24*AJ24` | [Metal that crossed](#building-blocks) (both ends)<br>[Charge per lithium offered](#charge-per-lithium-offered) (lithium offered)<br>[Lithium recovery](#lithium-recovery) (lithium at the start) |
| Metal that crossed | $`\displaystyle \Delta m = m_{\text{end}} - m_{\text{start}}`$ | the change between the first and last sampled minute | the earliest and latest `minute` of that run and tank with both a sample and a weight: CSV `samples.csv` and `tank_readings.csv` → `minute`; Model `TankReading.minute`, over `Run.tank_readings`<br>Workbook: `AL24*AJ24 - AL8*AJ8` (lithium, concentrate) | [Moles](#building-blocks)<br>[Permselectivity](#permselectivity) (moles gained by the concentrate)<br>[Lithium recovery](#lithium-recovery) (lithium gained) |
| Moles | $`\displaystyle n = m / M`$ | milligrams, or milligrams that crossed, turned into millimoles, with $`M`$ = 6.94 g/mol (Li), 24.305 g/mol (Mg) | none: the molar masses are constants<br>Workbook: columns BE (Li) and BF (Mg), in mol | [Permselectivity](#permselectivity) (*n*<sub>Li</sub>, *n*<sub>Mg</sub>)<br>[Charge per lithium offered](#charge-per-lithium-offered) (*n*<sub>Li,offered</sub>) |
| Charge passed | $`\displaystyle Q = \sum_k \frac{1}{2}\,(I_k + I_{k+1})\,(\tau_{k+1} - \tau_k)`$ | area under the current–time curve, in coulombs, with $`I_k`$ the current through the stack and $`\tau_k`$ the time of reading $`k`$ in seconds; no meter totals it, so it is summed from the power log, read mostly every 5 minutes. See [How the charge is added up](#how-the-charge-is-added-up) below. | $`I`$: CSV `stack_readings.csv` → `meter_current_ma`, ÷ 1000 to amps; Model `StackReading.meter_current_ma`<br> $`\tau`$: CSV `stack_readings.csv` → `minute` × 60; Model `StackReading.minute`, over `Run.stack_readings`<br>Workbook: column I, total in I54 | [Charge per lithium offered](#charge-per-lithium-offered) (*Q*) |

##### How the charge is added up

Charge is current × time. The difficulty is that the current wasn't measured continuously; someone
wrote it down every 5 minutes for most of a run. Long runs switch to every 15 or 30 minutes later
on, and now and then a reading was missed. So the program works it out piece by piece:

1. Take two readings in a row, say at 0 and 5 minutes.
2. Average them. That's roughly the current flowing between them.
3. Multiply by the time between them, in seconds (5 min = 300 s). That's the charge for that
   slice.
4. Do the same for every pair of readings, and add up the slices.

Because each slice uses its own gap, a missed reading or a wider spacing needs no special handling.

Example: the first 20 minutes of run AE, a 12 mA/cm² run (`stack_readings.csv`, columns `minute`
and `meter_current_ma`, turned into amps). The reading at minute 5 was never written down, so the first gap is
10 minutes:

| Time | Current |
|---|---|
| 0 min | 0.0721 A |
| 10 min | 0.0724 A |
| 15 min | 0.0725 A |
| 20 min | 0.0725 A |

- 0 → 10 min: average 0.07225 A × 600 s = 43.35 C
- 10 → 15 min: average 0.07245 A × 300 s = 21.74 C
- 15 → 20 min: average 0.0725 A × 300 s = 21.75 C
- **Total charge = 86.84 C**

The program has to calculate this because nothing on the bench measures total charge directly. In
maths this is called "the area under the current–time curve", because if you plot current against
time, the charge is the area underneath the line.

The workbook (column I) adds the charge up an hour at a time: the hour's average current × 3600 s,
or the same slice method where readings are 30 minutes apart. Summing slice by slice over every
reading is the same idea done more finely, and for run AE the two agree: 1046.9 C here against
1046.8 C in the workbook (I54).

#### The mass audit

Ions cannot appear or vanish. What the diluate loses must be found somewhere: in the concentrate,
in the electrode rinse, in the samples taken out for the lab, or still inside the stack and its
tubing. So for each run, and for lithium and magnesium separately:

$$\displaystyle \text{gap} = 100 \times \frac{\left(\Delta m^{\text{dil}} - s^{\text{dil}}\right) - \left(\Delta m^{\text{conc}} + s^{\text{conc}}\right) - \Delta m^{\text{rinse}}}{\Delta m^{\text{dil}} - s^{\text{dil}}}\ \%$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| gap | the share of what left the diluate that is not found anywhere measured: 0 % means every ion is accounted for; below 0, more was found than was lost | calculation: the equation above |
| $`\Delta m^{\text{dil}}`$ | the metal the diluate lost between its first and last samples, in mg: $`m_{\text{start}} - m_{\text{end}}`$ | calculation: [Metal in a tank](#building-blocks), `dil` tank |
| $`\Delta m^{\text{conc}}`$ | the metal the concentrate gained over the same samples, in mg | calculation: [Metal that crossed](#building-blocks), `conc` tank |
| $`\Delta m^{\text{rinse}}`$ | the metal the electrode rinse gained, first sample to last, in mg | calculation: [Metal in a tank](#building-blocks), `rinse` tank<br>CSV: `samples.csv` and `tank_readings.csv`, tank `rinse`; tare `runs.csv` → `tare_rinse_g` |
| $`s^{\text{dil}}`$, $`s^{\text{conc}}`$ | the metal taken out of each tank in the samples drawn before the last one: each sample's volume times its concentration, in mg | calculation: sample volume × [lab concentration](#building-blocks), summed over the samples |

What is measured: the three tanks. What is not: the **volume of each sample**, which is not
recorded anywhere, and whether each tank was weighed before or after its sample was drawn. Until
the lab supplies them, the sampling terms are shown at an assumed 10 mL per sample, only to show
their size. The electrode-rinse tank, which loses solution only to sampling and evaporation, drops
by about 10 to 16 g between most of its samples, which puts the sample volume in that range.

Three other sinks are possible and are checked rather than assumed. The stack and its tubing hold
solution, but they were already full at the first sample, so they change the balance only by their
volume times the change in concentration, on both sides; they cannot explain gaps of tens of percent.
Additions during a run, and the membranes' own uptake of ions, are asked of the lab.

**How exact the audit is.** The diluate's loss is the difference between two large inventories. At
high ratios the diluate loses only 4 to 6 % of its magnesium, so a 2 % error in either lab
analysis moves the magnesium gap by up to about ±45 points. Until the lab gives the precision of its
analysis (from repeat measurements), only gaps far beyond that can be read as real.

**What changes once the sample volumes are known.** The concentrate's gain in P and recovery is
then corrected for the metal removed in its samples. At 10 mL per sample this raises P at the high
ratios by about 10 %, and is reported as a sensitivity check (Step 5).

The gap is reported for every run, beside its P. A run is not dropped for its gap without a reason
from the lab: the gap says the measurements disagree, not which one is wrong.

#### Inputs: the settings chosen at the bench

Charge per lithium offered is listed here because it is built from how the run was set up, but it is
not a model input. Under each equation, every variable is traced to where it comes from: a CSV column and the model
attribute that holds it, a constant, or a link to the calculation that produces it. The model
classes are in `src/limodel/models/`.

##### Current density

**Current density, $`i`$ (mA/cm²)**

$$\displaystyle i = \frac{\bar I \times 1000}{A}, \qquad \bar I = \frac{Q}{t_{\text{run}}}, \qquad A = 6\ \text{cm}^2$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\bar I`$ | the time-weighted average current through the stack, in A: the charge passed divided by the run time | calculation: the second equation above |
| $`Q`$ | the charge passed over the run, in C | calculation: [Charge passed](#building-blocks) |
| $`t_{\text{run}}`$ | the run time, from the first to the last reading of the power log, in s | CSV: `stack_readings.csv` → `minute` × 60, the run's first and last<br>Model: `StackReading.minute`, over `Run.stack_readings` |
| $`A`$ | membrane area per cell pair, in cm² | CSV: `runs.csv` → `area_cm2`<br>Model: `Run.area_cm2` |
| 1000 | turns A into mA | fixed |

The charge over the time is used rather than a plain average of the readings, because the readings
are not evenly spaced (every 5 minutes, later every 15 or 30): a plain average gives too much weight
to the stretches read most often. For these runs the two differ by 0.02 mA/cm² at most.

How hard the current is pushed through each square centimetre of membrane: the driving force.
More current moves ions faster but needs more voltage, and more of it can go to magnesium: lithium
near the membrane can run short, and magnesium then carries more of the current.

Workbook: column H, `=G/I2`, with G the `AVERAGE` of the multimeter column F, hour by hour. For run
AE that is 12.11 mA/cm² in the first hour, and 12.12 mA/cm² over the whole run from the charge.

##### Feed ratio

**Mg/Li feed ratio, $`R`$ (by mass, mg/mg)**

$$\displaystyle R = \frac{c^{\text{feed}}_{\text{Mg}}}{c^{\text{feed}}_{\text{Li}}}, \qquad R_{\text{molar}} = R \times \frac{6.94}{24.305}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`c^{\text{feed}}_{\text{Mg}}`$ | magnesium in the feed as set up, in mg/L | CSV: `runs.csv` → `mg_feed_mg_l`<br>Model: `Run.mg_feed_mg_l` |
| $`c^{\text{feed}}_{\text{Li}}`$ | lithium in the feed as set up, in mg/L | CSV: `runs.csv` → `li_feed_mg_l`<br>Model: `Run.li_feed_mg_l` |
| $`R_{\text{molar}}`$ | the same ratio counted in ions, mol/mol | calculation: the second equation above |
| 24.305, 6.94 | molar masses of Mg and Li, in g/mol; they turn mg/L into mmol/L | constant |

How much magnesium competes with each lithium. Real brines have high $`R`$, which is why it matters.
The model uses $`\ln R`$ (Step 4). The mass ratio is the model's input because it is how the feed is
made up and named (5 to 60), and how the manuscript reports its feeds. The molar ratio says how
many magnesium ions compete with each lithium ion, which is what the current sees; it is used where
ions are counted, as in P, and given beside the mass ratio where that helps.

**Planned and measured.** $`R`$ above is the planned ratio, the recipe. The feed actually made up
can differ, so the measured ratio, from the diluate's first sample, is worked out beside it:

$$\displaystyle R_{\text{measured}} = \frac{c^{\text{dil}}_{\text{Mg,start}}}{c^{\text{dil}}_{\text{Li,start}}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`R_{\text{measured}}`$ | the Mg/Li ratio by mass the lab found in the feed | calculation: the equation above |
| $`c^{\text{dil}}_{\text{Mg,start}}`$, $`c^{\text{dil}}_{\text{Li,start}}`$ | magnesium and lithium in the diluate's first sample, in mg/L | CSV: `samples.csv` → `mg_mg_l`, `li_mg_l`, tank `dil`, first minute<br>Model: `Sample.mg_mg_l`, `Sample.li_mg_l`<br>Workbook: AV8, AT8 |

The planned ratio is the model's input, and the measured one is a sensitivity check (Step 5). The
reason is that P is itself calculated from the measured diluate concentrations, so a model using
the measured ratio as its input would share the same lab errors between its input and its output.
In the GO-10 runs the measured ratio is 22 % below to 5 % above the planned one; in 10 of the 12
runs it is lower.

Workbook: cell E3 holds the mass ratio (5 for run AE); cell E4, `=(E2*6.94)/(E1*24.305)`, the
molar one (1.43 for run AE), from the planned feed in E1 (Li) and E2 (Mg).

**Same as the manuscript:** the manuscript's model also uses the *mass* ratio (Na/Li 5–75). Mass or
molar makes no difference to the model: the molar ratio is the mass ratio × 6.94 / 24.305, so
$`\ln R`$ only shifts by a constant, and coding to −1…+1 (Step 4) removes the shift. The coded
input, the fit and every prediction are identical either way; only the constant in front of the
power law in real units changes (Step 5).

##### Charge per lithium offered

**Charge per lithium offered, $`q`$ (dimensionless)**

$$\displaystyle q = \frac{Q\,N / F}{n_{\text{Li,offered}}}, \qquad N = 10 \text{ cell pairs}, \quad F = 96\,485\ \text{C/mol}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`Q`$ | total charge passed over the run, in C | calculation: [Charge passed](#building-blocks) |
| $`N`$ | number of cell pairs | CSV: `runs.csv` → `cell_pairs`<br>Model: `Run.cell_pairs` |
| $`F`$ | Faraday constant, 96 485 C/mol | constant |
| $`n_{\text{Li,offered}}`$ | lithium in the diluate at its first sampled minute, in mol | calculation: [Metal in a tank](#building-blocks) for the `dil` tank at its first sampled minute, turned into moles as in [Moles](#building-blocks) |

$`Q N / F`$ is the moles of charge moved across the $`N`$ cation-exchange membranes; $`n_{\text{Li,offered}}`$ is the lithium the
diluate held at the start. It says how hard the run was pushed against how much lithium there was
to move. $`q = 1`$ means just enough charge to move every lithium, had lithium alone carried the
current; anything above 1 is charge spent on magnesium or lost. It would matter if runs passed
different charges or used different tank sizes: then neither current density nor duration would
describe a run on its own, and this one number would take in run length, tank size and feed
strength together. In the present runs both were held nearly fixed, so $`q`$ varies only because the
lithium actually in the feed differed.

Not in the workbook or the manuscript: $`q`$ is this project's own quantity. It is built from two
quantities the workbook does have: the equivalents transported, $`QN/F`$ (column J, `=I*10/96485`,
summed over the run), and the lithium the diluate started with (`AT8*AR8`).

**Not a model input for the present runs.** The design never set $`q`$: every run was planned to
pass the same charge (1039 to 1056 C) into about 2 L of diluate at a planned 400 mg/L of
lithium. Across the twelve GO-10 runs it still ranges from 0.80 (AW) to 1.13 (BE), because the
lithium actually in the feed differed: BD and BE held about 335 mg/L, AW 464 mg/L. That spread is
an accident of feed preparation, not a chosen setting, and it moves together with the runs'
other differences, so its effect cannot be separated from them. The model's inputs are therefore
current density and feed ratio (see [Step 2](#step-2-look-at-the-data-before-fitting)). $`q`$ is
reported for every run, and becomes an input once runs set the charge on purpose.

##### Charge per lithium offered, in simple terms

> Here it is with run AE's real numbers.
>
> **What q measures:** how much charge you pushed through the stack, compared with how much lithium
> there was to move.
>
> **Think of charge as tickets.** Each unit of charge lets one positive charge cross a membrane. A
> lithium ion (Li⁺) needs 1 ticket. A magnesium ion (Mg²⁺) needs 2, because it carries two charges.
>
> **Step 1: count the tickets.**
> - Run AE passed 1046.9 C of charge through the stack over its 4 hours (the area under the current curve from
>   earlier).
> - Dividing by Faraday's constant turns coulombs into moles of tickets: 1046.9 / 96 485 = 10.85 mmol.
> - The stack has 10 cell pairs, and the same current carries cations across all 10
>   cation-exchange membranes. So each ticket is used 10 times: 10.85 × 10 = **108.5 mmol of
>   tickets**.
>
> **Step 2: count the lithium.**
> - The diluate started with 2.006 L at 403.1 mg/L, so 808.7 mg of lithium.
> - 808.7 / 6.94 = **116.5 mmol of lithium**.
>
> **Step 3: divide.**
> - q = 108.5 / 116.5 = **0.93**
>
> **What 0.93 means.** Run AE was given enough tickets to move 93% of its lithium, if lithium had
> got all of them. It didn't: AE's recovery was only about 38%. Magnesium took many of the tickets,
> two at a time, and some were wasted. So:
>
> - **q = 1:** exactly enough charge for all the lithium, in the ideal case.
> - **q above 1:** extra charge, which ends up spent on magnesium or wasted.
>
> **Why not just use current density or run time?** They don't tell you how big the job was.
> Picture two runs with the same current for the same 4 hours, one with a 2 L tank and one with a
> 4 L tank. The 4 L tank holds twice the lithium, so the same charge is only half as much push per
> lithium. Current density and time can't tell those two runs apart; q can: about 0.93 for the
> first and about 0.47 for the second.
>
> **The same formula, turned around, would give the run length** for future runs that set q on
> purpose:
>
> hours = q × (lithium available, in mol) × F / (N × current, in A) / 3600
>
> For AE's tank at AE's current, q = 1.5 would mean about **6.4 hours**. No run so far went beyond
> q = 1.13, so the model says nothing about what such a run would give.

#### Outputs: what is measured

##### Permselectivity

**Permselectivity, $`P`$ — the model's output**

$$\displaystyle P = \frac{n_{\text{Li}} / n_{\text{Mg}}}{\bar c_{\text{Li}} / \bar c_{\text{Mg}}}$$

$$\displaystyle \bar c = \frac{c_{\text{start}} - c_{\text{end}}}{\ln\left(c_{\text{start}} / c_{\text{end}}\right)}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`n_{\text{Li}}`$, $`n_{\text{Mg}}`$ | moles of each metal the concentrate gained over the run | calculation: [Metal that crossed](#building-blocks) for the `conc` tank, then [Moles](#building-blocks) |
| $`\bar c_{\text{Li}}`$, $`\bar c_{\text{Mg}}`$ | each metal's average concentration in the diluate over the run, in mmol/L: the log-mean of its start and end values (when the two are equal, the start value) | calculation: the second equation above |
| $`c_{\text{start}}`$, $`c_{\text{end}}`$ | the metal's concentration in the diluate's first and last samples, divided by its molar mass (6.94 for Li, 24.305 for Mg) | CSV: `samples.csv` → `li_mg_l`, `mg_mg_l`, tank `dil`<br>Model: `Sample.li_mg_l`, `Sample.mg_mg_l` (reached as `TankReading.sample`) |

The top is the Li/Mg ratio that crossed; the bottom is the Li/Mg ratio the membrane was offered,
averaged over the run because the diluate changes as ions leave it (in run AE its lithium falls from
403 to 262 mg/L). So P says whether the membrane picked lithium out of what it was given:
**P = 1 means no preference**, and above 1 lithium is favoured. Only concentrations are needed for
the bottom, so the diluate's volume plays no part.

Workbook: column BI, `(BE/BF) × (log-mean of AV)/24.305 ÷ (log-mean of AT)/6.94`; whole run in
BI28. For run AE, **P = 5.79**.

**What P is, and is not.** Three points qualify it:

- **It measures net arrival.** The top is what the concentrate *gained* between its first and last
  samples: what crossed, minus anything that diffused back, plus or minus whatever the sampling and
  the stack's own volume moved. It is not the gross flow across the membrane, nor a property of
  the membrane alone. Until the [mass audit](#the-mass-audit) closes, P is an *apparent*
  selectivity.
- **The log-mean makes P exact if P stays the same throughout the run,** the diluate's volume
  barely changes, and what the concentrate gains equals what the diluate loses. Then lithium and
  magnesium leave in a fixed proportion to their concentrations, and summing over the run gives
  exactly the log-means, whatever the shape of the decline. If P changes during the run, the
  whole-run P is an average, and how it is averaged is an assumption: weighting the intermediate
  samples by time instead changes P by at most 2.6 % in these runs, in either direction (BD: 3.25
  instead of 3.34; AE: 5.93 instead of 5.79).
- **Concentrations, not activities.** At these salt levels, P is an operating measure; explaining
  it by transport physics would need activities and the membrane's own uptake of each ion.

The workbook also reports the transport numbers: $`t_{\text{Li}} = n_{\text{Li}} / (n_{\text{Li}} + 2n_{\text{Mg}})`$
(column BG; 0.68 for run AE) and $`t_{\text{Mg}} = 2n_{\text{Mg}} / (n_{\text{Li}} + 2n_{\text{Mg}})`$
(column BH). They are each metal's share of the lithium-plus-magnesium charge that arrived in the
concentrate, not of all the current passed. P does not use them.

**Differs from the manuscript:** the manuscript (Eq 6) states the same comparison the other way up,
as a relative transport number of the competing ion over lithium, so a *lower* value is better; it
is the reciprocal of P. It averages the start and end concentrations arithmetically rather than
logarithmically, and its wording names the concentrate-in and concentrate-out streams rather than
the diluate. For run AE the arithmetic mean gives P = 5.71 against the workbook's 5.79.

##### Lithium recovery

**Lithium recovery (%) — reported in Step 8**

$$\displaystyle \text{recovery} = 100 \times \frac{\Delta m^{\text{conc}}_{\text{Li}}}{m^{\text{dil}}_{\text{Li,start}}}\ \%$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\Delta m^{\text{conc}}_{\text{Li}}`$ | milligrams of lithium the concentrate gained | calculation: [Metal that crossed](#building-blocks) for the `conc` tank |
| $`m^{\text{dil}}_{\text{Li,start}}`$ | milligrams of lithium in the diluate at its first sampled minute | calculation: [Metal in a tank](#building-blocks) for the `dil` tank at its first sampled minute |
| 100 | turns the fraction into a percent | fixed |

How much of the lithium on offer was actually harvested: the share of the diluate's lithium that
ended up in the concentrate tank. It counts only the concentrate: lithium that reached the
electrode rinse is lost to the harvest. A membrane can be highly selective while moving little
lithium, so the recovery of the most selective setup is reported beside it (Step 8).

Workbook: column AZ, `=(AL24*AJ24-AL8*AJ8)*100/(AT8*AR8)`; whole run in AZ28. For run AE,
**38.27 %**.

**Differs from the manuscript:** the manuscript's "Li recovery efficiency" (Eq 4) is
$`(C_{\text{out}} - C_{\text{in}})/C_{\text{in}} \times 100`$ on the concentrate's lithium
concentration: how much the concentrate was enriched, not what share of the feed's lithium was
collected.

##### Lithium flux

**Lithium flux, $`J_{\text{Li}}`$ (mmol/s·m²) — reported in Step 8**

$$\displaystyle J_{\text{Li}} = \frac{n_{\text{Li}}}{N\,A\,\Delta\tau}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`n_{\text{Li}}`$ | moles of lithium the concentrate gained, in mmol | calculation: [Metal that crossed](#building-blocks) for the `conc` tank, turned into moles as in [Moles](#building-blocks) |
| $`N`$ | number of cell pairs | CSV: `runs.csv` → `cell_pairs`<br>Model: `Run.cell_pairs` |
| $`A`$ | membrane area per cell pair, in m² (6 cm² = 6 × 10⁻⁴ m²) | CSV: `runs.csv` → `area_cm2`, × 10⁻⁴<br>Model: `Run.area_cm2` |
| $`\Delta\tau`$ | time between the first and last sampled minutes, the span $`n_{\text{Li}}`$ is measured over, in s | CSV: `tank_readings.csv` → `minute` × 60, for the `conc` tank<br>Model: `TankReading.minute`, over `Run.tank_readings` |

How fast lithium was harvested: the lithium that reached the concentrate, per square metre of
membrane, per second. Lithium crosses the $`N`$ cation-exchange membranes side by side, one per
cell pair, each from its diluate compartment into its concentrate compartment, so the area it
crossed is $`N A`$, not $`A`$. Lithium carries one charge, so 1 mmol/s·m² is also 1 meq/s·m².

P says how *selectively* lithium was moved, recovery how *much* of it, and the flux how *fast*. A
setup can be very selective and still slow, which matters for sizing a stack: the membrane area
needed for a given lithium output is inversely proportional to the flux.

**A check through the current efficiency.** Dividing the flux by what the current could have moved
gives lithium's share of the current:

$$\displaystyle J_{\text{Li}} = \eta_{\text{Li}}\,\frac{i}{F}, \qquad \eta_{\text{Li}} = \frac{F\,n_{\text{Li}}}{N\,Q}$$

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\eta_{\text{Li}}`$ | the current efficiency for lithium: the share of the charge passed through each membrane that lithium carried into the concentrate | calculation: the second equation above |
| $`i`$ | current density, in A/m² (1 mA/cm² = 10 A/m²) | [Current density](#current-density) |
| $`Q`$ | total charge passed over the run, in C | calculation: [Charge passed](#building-blocks) |
| $`F`$ | Faraday constant, 96 485 C/mol | constant |

So the flux rises with the current density unless lithium's share of the current falls faster.
That is why current density, which the chosen model of P leaves out (Step 5), can still matter for
the flux.

**The flux ratio is not a second selectivity.** For magnesium, $`J_{\text{Mg}}`$ is defined the
same way, so $`J_{\text{Li}} / J_{\text{Mg}} = n_{\text{Li}} / n_{\text{Mg}}`$, and with the
[Permselectivity](#permselectivity) equation:

$$\displaystyle \frac{J_{\text{Li}}}{J_{\text{Mg}}} = P \times \frac{\bar c_{\text{Li}}}{\bar c_{\text{Mg}}}$$

The manuscript's selectivity, $`J_{\text{Li}} / J_{\text{Na}}`$, is this flux ratio. Across feeds
it rewards a lithium-rich feed rather than the membrane; for a given feed, it ranks the settings
nearly as P does, since the ratio offered then changes only through how far each run depletes the
diluate. So P stays the measure of selectivity, and the flux is reported for its speed.

Workbook: column BD, `=BE28/($I$2*10^-4*$M$1*(B53-B9)*60)` for run AE: lithium gained (BE, in mol)
over the area per cell pair (I2, cm²), the cell pairs (M1) and the run time in seconds, from the
power log's first to last minute (column B). The power log and the samples span the same minutes in
every GO-10 run. The workbook reports it in mol/s·m²; ×1000 gives mmol/s·m². Column BJ is the
current efficiency for lithium, `=96485*BE28*100/($M$1*I54)`.

**Differs from the manuscript:** the manuscript's "Li flux" (Eq 3) is the equivalents of lithium
recovered times a flow rate, divided by the effective membrane area, with values of 2 to
24 meq/s·m² for GO-10 against 0.04 to 0.94 mmol/s·m² here. Whether its 8 cm² area is one membrane or
all the cell pairs together is not stated, nor how the flow rate enters; until that is settled with
the lab, the two sets of fluxes cannot be compared directly.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: the full results table, one row per run; one run worked by hand beside the program's
answer; each run's P, recovery and lithium flux set beside the workbook's own values; and each
run's mass audit, for lithium and for magnesium.

Defining these quantities has already shown what the progress report must change:

1. **P's definition:** the report's Eq (1) divides $`t_{\text{Li}}/t_{\text{Mg}}`$ by the feed
   ratio, which makes no preference 0.5, while its text says 1. The workbook's definition (mole
   ratio crossed over log-mean ratio offered) is the one to use, and with it no preference is 1.
2. **Feed ratio units:** the report's dataset table says "by mass", as does the manuscript, and
   this plan uses the mass ratio too. Where ions are counted, as in P, the molar ratio is used: ions
   compete for the current per ion, not per gram. The two differ by 24.305 / 6.94 ≈ 3.5, so a mass
   ratio of 60 is a molar ratio of about 17; the report should name which one each table uses.

#### Run AE's P, worked by hand

Real numbers, from the lab's workbook, whole run (row 28):

| Quantity | Working | Value |
|---|---|---|
| Lithium the concentrate gained, $`n_{\text{Li}}`$ | workbook BE28 | 44.60 mmol |
| Magnesium the concentrate gained, $`n_{\text{Mg}}`$ | workbook BF28 | 10.48 mmol |
| Li/Mg ratio that crossed | 44.60 / 10.48 | **4.257** |
| Lithium in the diluate, log-mean | (403.1 − 261.9) / ln(403.1 / 261.9) = 327.4 mg/L, ÷ 6.94 | 47.18 mmol/L |
| Magnesium in the diluate, log-mean | (1657 − 1467) / ln(1657 / 1467) = 1560.1 mg/L, ÷ 24.305 | 64.19 mmol/L |
| Li/Mg ratio offered | 47.18 / 64.19 | **0.7351** |
| P | 4.257 / 0.7351 | **5.791** |

The workbook's own value, BI28, is 5.791: the hand calculation and the workbook agree.

#### Run AE's recovery, worked by hand

Real numbers, from the lab's workbook (run AE's sheet), whole run:

| Quantity | Working | Value |
|---|---|---|
| Lithium in the concentrate at the first sample | 63.56 mg/L (AL8) × 2.0235 L (AJ8) | 128.61 mg |
| Lithium in the concentrate at the last sample | 218.5 mg/L (AL24) × 2.0053 L (AJ24) | 438.16 mg |
| Lithium the concentrate gained, $`\Delta m^{\text{conc}}_{\text{Li}}`$ | 438.16 − 128.61 | **309.54 mg** |
| Lithium in the diluate at the start, $`m^{\text{dil}}_{\text{Li,start}}`$ | 403.1 mg/L (AT8) × 2.0063 L (AR8) | **808.74 mg** |
| Recovery | 100 × 309.54 / 808.74 | **38.27 %** |

The workbook's own value, AZ28, is 38.27 %: the hand calculation and the workbook agree.

#### Run AE's lithium flux, worked by hand

Real numbers, from the lab's workbook (run AE's sheet), whole run:

| Quantity | Working | Value |
|---|---|---|
| Lithium the concentrate gained, $`n_{\text{Li}}`$ | workbook BE28 | 44.60 mmol |
| Membrane area crossed, $`N A`$ | 10 cell pairs × 6 × 10⁻⁴ m² | 6.0 × 10⁻³ m² |
| Run time, $`\Delta\tau`$ | 240 min × 60 | 14 400 s |
| Lithium flux, $`J_{\text{Li}}`$ | 44.60 / (6.0 × 10⁻³ × 14 400) | **0.516 mmol/s·m²** |
| Check: current efficiency, $`\eta_{\text{Li}}`$ | workbook BJ28 | 41.11 % |
| Check: $`\eta_{\text{Li}}\, i / F`$ | 0.4111 × 121.2 A/m² / 96 485 C/mol | 0.516 mmol/s·m² |

The workbook's own value, BD28, is 5.162 × 10⁻⁴ mol/s·m², that is 0.516 mmol/s·m²: the hand
calculation, the check and the workbook agree. Worked out again from the data files, all twelve
runs give the workbook's values. Every other run's P, recovery and lithium flux are in the table
of runs at the top of this plan.

#### The mass audit of the GO-10 runs

![Where the lithium and magnesium that left the diluate were found, run by run](figures/plan/step1-mass-audit.png)

| Run | AJ | AH | AI | AE | BD | BE | AF | AG | AT | AW | AN | AP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lithium: tanks only (%) | 47 | 28 | 26 | −2 | 27 | 23 | 25 | 10 | 70 | 63 | −2 | 21 |
| Lithium: with the rinse (%) | 40 | 5 | 9 | −20 | 12 | 14 | 15 | −4 | 67 | 45 | −10 | 21 |
| Lithium: with the rinse and samples at 10 mL (%) | 33 | −2 | 2 | −27 | 9 | 11 | 6 | −37 | 58 | 17 | −13 | 13 |
| Magnesium: tanks only (%) | 58 | 45 | 71 | 48 | −2 | 25 | 49 | 53 | 61 | 68 | 29 | −48 |
| Magnesium: with the rinse (%) | 54 | 39 | 68 | 35 | −23 | 13 | 38 | 45 | 53 | 61 | 14 | −77 |
| Magnesium: with the rinse and samples at 10 mL (%) | 47 | 22 | 64 | 25 | −36 | 7 | 25 | 30 | 29 | 31 | 8 | −108 |
| Rinse gained, lithium / magnesium (mmol) | 3.5 / 1.8 | 13.3 / 1.6 | 10.0 / 2.0 | 7.7 / 2.7 | 5.7 / 2.9 | 3.4 / 2.5 | 3.0 / 3.8 | 1.5 / 4.5 | 0.4 / 5.4 | 1.7 / 5.0 | 3.1 / 2.9 | −0.1 / 2.5 |

- **The tanks alone do not balance.** In ten runs out of twelve, a quarter to seven-tenths of the
  magnesium that left the diluate is not in the concentrate; lithium shows a gap of 10 to 70 % in
  ten.
- **The electrode rinse takes a real share.** It gains up to 13 mmol of lithium (none in AP) and 1.6 to 5.4 mmol
  of magnesium per run: lithium that crossed into the rinse is lost to the harvest.
- **The audit still does not close.** With the rinse, and the samples at an assumed 10 mL, some runs
  balance (AH and AI for lithium, BE and AN for magnesium), others overshoot (AE and AG for
  lithium, BD and AP for magnesium, where more is found than was lost), and others stay open by
  more than a 2 % analysis error could explain: AJ for both metals, AI for magnesium and AT for
  lithium. The magnesium gaps at ratios 40 and 60 are within that error. No single correction fits
  every run, so something else is also at work: the analysis of the samples, the sample volumes,
  or the order of weighing and sampling.
- **Two end samples break their run's own trend, both in repeat runs.** In AE the last hour's P is
  26.95 against 2.95 to 4.76 in the earlier hours, and the concentrate's weight is the same at 3 and
  4 hours (2101.5 g), as if a reading was copied; AE's P up to 3 hours is 3.92, close to BD and BE.
  In AI the diluate's last sample drops sharply (magnesium from 1653 to 1364 mg/L, lithium from 294
  to 204 mg/L), which gives AI its
  71 % magnesium gap. Both are checked with the lab before the scatter of Step 3 is interpreted.
- **P from the diluate disagrees, run by run.** Computed from what the diluate lost instead of what
  the concentrate gained, P changes by a factor of 0.39 to 1.87 (AI 1.81 instead of 4.70; AP 5.82
  instead of 3.11; AG 0.97,
  below no preference). P stays as the workbook and the GO-10 manuscript define it, from the
  concentrate, but until the audit is resolved the results depend on that choice (Step 5).
- **Questions for the lab:** the volume of each sample; whether tanks are weighed before or after
  sampling; how much solution the stack and tubing hold; and checks of the lab analysis (repeat
  measurements, spiked or diluted standards) at these concentrations.

**Differs from the manuscript:** the manuscript measures what crossed on the concentrate side too,
and reports no mass balance.

</details>

## Step 2: Look at the data before fitting

<details open>
<summary><strong>What</strong></summary>

Before choosing any equation, examine two things: the *design*, meaning which combinations of
settings were actually run, and the *shape* P takes as each input changes.

</details>

<details open>
<summary><strong>Why</strong></summary>

A model can only learn what the design lets it see. A combination of settings that was never run
cannot be estimated; settings that always moved together cannot be separated; an input that hardly
varies cannot be learned at all. And the shapes say which terms an equation needs (straight,
curved, levelling off) and on which scale: $`R`$ or $`\ln R`$. Looking first stops the model from
being given terms the data cannot support.

</details>

<details open>
<summary><strong>How</strong></summary>

**The design.** For the membrane being modelled, a table (or plot) of current density against feed
ratio, one entry per run, beside each run's other conditions: date, starting concentrate, run
length, total charge, the feed actually measured and $`q`$. It shows the combinations that are missing, settings that moved together, conditions
that differ between runs, and which runs are repeats.

**The shapes.** P plotted against each input,
using runs where the other input is held fixed, so that only one thing changes along each plot.
The ratio plots are drawn twice, against $`R`$ and against $`\ln R`$: whichever is closer to a
straight line is the evidence for Step 4's choice. Runs whose other conditions differ are drawn
apart.

In each plot, look for:

- whether the trend is straight, curved, or levelling off, which decides whether a squared term is
  needed;
- any point far from the others, a candidate to check with the lab;
- how far apart repeat runs sit, the noise level everything else is judged against.

</details>

<details open>
<summary><strong>Results</strong></summary>

The design of the GO-10 runs (listed at the top of this plan): current density across, Mg/Li feed
ratio (by mass, as the runs are named) down, one run code per run.

| Mg/Li (mass) ↓ \ current density (mA/cm²) → | 3 | 6 | 12 | 24 |
|---|---|---|---|---|
| 5 | AJ | AH, AI | AE, BD, BE | AN, AP |
| 10 | | | AF | |
| 20 | | | AG | |
| 40 | | | AT | |
| 60 | | | AW | |

![The design of the GO-10 runs: a cross around the base run](figures/plan/step2-design.png)

#### What the design shows

1. **It is a cross, by design.** 12 mA/cm² is the lab's chosen operating current (confirmed by
   the lab). The design varies one factor at a time around the base run AE (12 mA/cm², ratio 5):
   current density was varied at ratio 5, and the ratio at 12 mA/cm². Each arm answers its own
   question: what current density does at ratio 5, and what the ratio does at the operating
   current. No run combines a high current with a high magnesium load, so the model cannot learn
   whether the best current depends on the ratio: the $`i \times R`$ interaction term cannot be
   estimated. An interaction is possible: how much current the membrane can carry before the ions
   next to it run short depends on the feed's composition, and lithium can run short next to the
   membrane sooner when magnesium dominates. Only runs off the cross can tell.
2. **Current density and run length are tied.** Every run passed the same charge per area, so
   3 mA/cm² ran 16 h, 6 ran 8 h, 12 ran 4 h and 24 ran 2 h. Any effect of current density is also
   an effect of run length, and the data cannot separate the two.
3. **The ratio was changed through magnesium alone.** Every run's feed was planned at 400 mg/L of lithium;
   only the magnesium changed (2000, 4000, 8000, 16 000 and 24 000 mg/L for ratios 5, 10, 20, 40
   and 60). So the feed ratio and the magnesium concentration are the same variable here, and the
   data cannot tell an effect of the *ratio* from an effect of *more magnesium*. What the model
   learns about $`R`$ holds for a feed planned at 400 mg/L of lithium; a brine with the same ratio
   but a different lithium concentration is outside what was tested. The lithium actually measured
   in the feeds ranged from 334 to 464 mg/L.
4. **The 24 mA/cm² runs started differently.** Their concentrate began as NaCl at 5 g/L (AN) or
   LiCl at 5 g/L (AP); every other run began with LiCl at 0.5 g/L. A change of concentrate changes
   the concentration differences across the membrane and the stack voltage, so their results cannot
   be told apart from the change of concentrate. **The primary analysis uses the ten
   standard-concentrate runs**; AN and AP are a sensitivity check. So the primary current-density
   range is 3 to 12 mA/cm².
5. **Two groups of repeats,** both at ratio 5: AH and AI at 6 mA/cm², two days apart; and AE, BD
   and BE at 12 mA/cm², where BD and BE were run on the same day, two and a half months after AE,
   and sampled every two hours instead of every hour. Step 3 rests on them.
6. **The high-ratio end rests on one run per ratio:** AT (40) and AW (60).
7. **Charge per lithium offered was not set by the design.** It ranges from 0.80 to 1.13, because
   the feeds held different amounts of lithium, so it is not a model input; see
   [Charge per lithium offered](#charge-per-lithium-offered). The inputs are current density and
   feed ratio.

#### What the shapes show

Because of the cross, each input is seen with the other held fixed: current density at ratio 5,
the ratio at 12 mA/cm².

![Permselectivity against current density, against the ratio and against ln R, for the GO-10 runs](figures/plan/step2-shapes.png)

- **Every run favours lithium:** P, measured from the concentrate's gain, is above 1, the no-preference
  line, in all twelve. Measured from the diluate's loss instead, AG falls to 0.97 (Step 1).
- **Against current density** (ratio 5): 2.14 at 3 mA/cm², 6.19 and 4.70 at 6, 2.96 to 5.79 at 12,
  and 3.11 and 4.49 at 24 (the two runs with a different concentrate). The two runs at 6 mA/cm²
  are the highest, a hint of a peak there; but the three runs at 12 mA/cm² span 2.96 to 5.79, more
  than two-thirds of the whole arm's range, so the hint is weak. The 3 mA/cm² level is a single run, and the 24 mA/cm² runs
  started with a different concentrate, so the arm cannot separate an effect of current density
  from those.
- **Against the ratio** (12 mA/cm²): from 4.03 on average at ratio 5 to 3.33 at 10, then 1.88,
  1.74 and 1.79 at 20, 40 and 60. In these runs P falls as magnesium rises, then levels off near
  1.8.
- **The spread at the base run** (2.96 to 5.79) is as large as any trend; Step 3 measures it.

</details>

## Step 3: Measure the scatter between repeat runs

<details open>
<summary><strong>What</strong></summary>

One number saying how much the P of runs made at the same planned settings scatters. This is the
experiment's own scatter, called the *pure error*.

</details>

<details open>
<summary><strong>Why</strong></summary>

Two runs with every setting the same never give identical results: each feed is made up
separately, membranes age, and every sample and lab analysis carries its own error. No model can
predict a new run more precisely than the experiment repeats itself. So this number is the
yardstick for every later error: a model whose prediction error (Step 5) is close to it is doing
about as well as these runs allow, and one that misses by much more is probably missing something.
It is a yardstick, not a guarantee: runs at the same *planned* settings can still differ in ways
that were not planned, such as a feed made up weaker, and those differences end up in this number
too. The lack-of-fit test in Step 5 cannot be done without it.

</details>

<details open>
<summary><strong>How</strong></summary>

#### Which runs count as repeats

Two runs are repeats, and fall in the same group, only if they match on every one of these
settings. The settings decide which runs are grouped together; once the groups exist, the equation
below never looks at them again.

| Setting | Why it must match | Where it comes from |
|---|---|---|
| Membrane | different membranes move ions differently, so a difference between them is the membrane's effect, not noise | CSV: `runs.csv` → `cem`<br>Model: `Run.cem` |
| Planned feed | the lithium and magnesium the feed was made up with set the ratio, an input of the model, so runs at different ratios are expected to differ | CSV: `runs.csv` → `li_feed_mg_l`, `mg_feed_mg_l`<br>Model: `Run.li_feed_mg_l`, `Run.mg_feed_mg_l` |
| Current density | an input of the model, for the same reason; matched to the nearest design level (3, 6, 12 or 24 mA/cm²), see the note below | calculation: [Current density](#current-density) |
| Starting concentrate | the salt the concentrate starts with sets the concentration difference across the membrane, and so how much diffuses back; runs started differently are not the same experiment | CSV: `runs.csv` → `conc_start_salt`, `conc_start_g_l`<br>Model: `Run.conc_start_salt`, `Run.conc_start_g_l` |
| Run length | a longer run passes more charge and strips more of the diluate, so P moves with it | CSV: `stack_readings.csv` → `minute`, the run's largest<br>Model: `StackReading.minute`, over `Run.stack_readings` |
| Included | a run the lab does not stand behind would put its own problem into the noise estimate | CSV: `runs.csv` → `include`<br>Model: `Run.include` |

Grouping by planned settings is an approximation: the measured current densities of repeats differ
slightly, and feeds made up on different days differ (see Results). For example, among the GO-10
runs:

| Runs | Membrane | Planned feed (Li / Mg, mg/L) | Current density (mA/cm²) | Starting concentrate | Run length | Included | Same group? |
|---|---|---|---|---|---|---|---|
| AH, AI | GO-10 | 400 / 2000 | 6 | LiCl 0.5 g/L | 8 h | yes | **yes**: one group |
| AN, AP | GO-10 | 400 / 2000 | 24 | NaCl 5 g/L against **LiCl 5 g/L** | 2 h | yes | **no**: the starting concentrate differs |
| AE, BA | GO-10 | 400 / 2000 | 12 | LiCl 0.5 g/L | 4 h against **18 h** | yes | **no**: the run length differs |

The intended current is not recorded: `runs.csv` → `set_current_ma` (`Run.set_current_ma`) is
empty for every GO-10 run. So "same current" is judged from the *measured* current density, which
is never exactly equal between repeats (12.1 against 12.0 mA/cm²), by matching it to the nearest
design level. Filling in `set_current_ma` would make the grouping exact, since it records what was
intended rather than what was measured.

#### Pooling the scatter

The scatter within the groups is pooled over all of them:

$$\displaystyle s_{\text{pe}}^2 = \frac{\sum_g \sum_{j \in g} \left(y_j - \bar y_g\right)^2}{\nu_{\text{pe}}}, \qquad \nu_{\text{pe}} = \sum_g \left(n_g - 1\right)$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`s_{\text{pe}}^2`$ | the pure-error variance: the experiment's own noise, squared | calculation: the first equation above |
| $`s_{\text{pe}}`$ | the pure-error standard deviation: the typical scatter of a single run about its group's average, in units of P. Two runs differ from each other by about $`\sqrt{2}\, s_{\text{pe}}`$ | calculation: $`\sqrt{s_{\text{pe}}^2}`$ |
| $`\sum_g`$ | add up over every group of repeats | notation |
| $`g`$ | a group of repeat runs | [Which runs count as repeats](#which-runs-count-as-repeats) |
| $`\sum_{j \in g}`$ | add up over every run $`j`$ belonging to group $`g`$ | notation |
| $`j`$ | one run, counted within its group | the runs of group $`g`$ |
| $`y_j`$ | the P of run $`j`$ | calculation: [Permselectivity](#permselectivity) |
| $`\bar y_g`$ | the average P of the runs in group $`g`$ | calculation: the mean of $`y_j`$ for the runs in $`g`$ |
| $`\left(y_j - \bar y_g\right)^2`$ | how far run $`j`$ sits from its own group's average, squared, so that misses above and below both count | calculation |
| $`\nu_{\text{pe}}`$ | the degrees of freedom: how many independent comparisons the repeats give; each group gives one fewer than its number of runs, because its average was taken from those same runs | calculation: the second equation above |
| $`n_g`$ | the number of runs in group $`g`$ | count |

Step 3 reads nothing new from the files: it reuses Step 1's numbers and groups them.

For a single pair of runs the equations reduce to

$$\displaystyle s_{\text{pe}} = \frac{\left|y_1 - y_2\right|}{\sqrt{2}}, \qquad \nu_{\text{pe}} = 1$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`y_1`$, $`y_2`$ | the P of the two runs in the pair | calculation: as $`y_j`$ above |
| $`\lvert y_1 - y_2 \rvert`$ | the size of their difference, ignoring its sign | calculation |
| $`\sqrt{2}`$ | both runs carry error, so their difference is $`\sqrt{2}`$ times noisier than either run alone | constant |

How far $`s_{\text{pe}}`$ can be trusted depends on $`\nu_{\text{pe}}`$. Its 95 % confidence
interval for the true standard deviation is

$$\displaystyle s_{\text{pe}} \sqrt{\frac{\nu_{\text{pe}}}{\chi^2_{0.975,\,\nu_{\text{pe}}}}} \;\le\; \sigma \;\le\; s_{\text{pe}} \sqrt{\frac{\nu_{\text{pe}}}{\chi^2_{0.025,\,\nu_{\text{pe}}}}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\sigma`$ | the true standard deviation of the experiment's noise, which $`s_{\text{pe}}`$ estimates and which can never be known exactly | unknown; the interval says where it lies |
| $`s_{\text{pe}}`$ | the pure-error standard deviation | calculation: the first equations above |
| $`\nu_{\text{pe}}`$ | its degrees of freedom | calculation: the first equations above |
| $`\chi^2_{\alpha,\,\nu}`$ | the value of the chi-squared distribution with $`\nu`$ degrees of freedom below which a share $`\alpha`$ of its values fall | statistical table |
| $`\chi^2_{0.975,\,\nu_{\text{pe}}}`$ | the upper value, which sets the interval's lower end | statistical table |
| $`\chi^2_{0.025,\,\nu_{\text{pe}}}`$ | the lower value, which sets the interval's upper end | statistical table |
| 0.975, 0.025 | the two tails left outside a 95 % interval, 2.5 % on each side | fixed |

With one degree of freedom that interval runs from about 0.45 to about 32 times the estimate,
which says almost nothing; with four it narrows to about 0.6 to 2.9 times. Several repeats are
needed for the number to be trustworthy, and the most valuable place for them is the base run,
which sits on both arms of the design. More repeats make the *estimate* of the scatter more
certain; they do not make the scatter itself smaller.

The same pooling is also done on $`\ln P`$, the scale the model is fitted on in Step 5; that version
feeds the lack-of-fit test. The scatter is also given relative to the typical size of P:

$$\displaystyle \text{relative scatter} = \frac{s_{\text{pe}}}{\bar y}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`s_{\text{pe}}`$ | the pure-error standard deviation | calculation: the first equations above |
| $`\bar y`$ | the average P of every run in the repeat groups | calculation: the mean of all $`y_j`$ used above |

#### Measuring the scatter, in simple terms

> **The idea.** Weigh yourself twice in a row and the scale might say 70.2 kg, then 70.5 kg. You
> did not change; that 0.3 kg is how precise the scale is. If you weigh yourself after lunch and it
> says 70.4 kg, you cannot claim lunch made a difference: the change is smaller than the scale's
> own wobble.
>
> Runs work the same way. Two runs at exactly the same settings never give exactly the same P:
> each feed is made up separately, the membranes age, and every lab result has its own error. That
> disagreement is the experiment's wobble, the pure error.
>
> **Why it matters.** It is the yardstick for everything after this step:
>
> - **For the model (Step 5):** if the model misses unseen runs by about the wobble, it is doing
>   about as well as the runs allow. If it misses by much more, it is probably missing something.
> - **For the data (Step 2):** two single runs differ, with a standard deviation of about √2 times
>   the wobble, even when nothing changed. Whether a difference is real is judged by a confidence
>   interval (Step 8), not by this number alone.
>
> **Calculating it.** Take AH and AI, two runs at 6 mA/cm² and ratio 5, whose P came out 6.19 and
> 4.70:
>
> - difference = 1.49
> - wobble $`s_{\text{pe}}`$ = 1.49 / √2 = **1.05**
>
> The √2 is there because both runs carry error, so their difference is noisier than either run
> alone. With more repeats, each run's distance from its own group's average is measured, and all
> the groups are combined: that is the formula above.
>
> **How much to trust it.** A wobble estimated from one pair is very unreliable:
>
> | Repeats behind the estimate (degrees of freedom) | True wobble could be anywhere from … to … |
> |---|---|
> | 1 (a single pair) | 0.45× to 32× the estimate |
> | 3 | 0.57× to 3.7× |
> | 4 | 0.6× to 2.9× |
>
> With one pair, the number says almost nothing. Several repeats are needed, and the best place for
> them is the base run (12 mA/cm², ratio 5), because it sits on both arms of the cross.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: $`s_{\text{pe}}`$, its relative size, its degrees of freedom and its 95 % interval, the
groups of repeat runs it came from, and what was actually in each repeat's feed.

#### The GO-10 repeats

![The GO-10 repeat runs, with the date of each, and their group averages](figures/plan/step3-repeats.png)

| Group | Runs (P) | Group average | Squared distances from the average | Sum |
|---|---|---|---|---|
| 6 mA/cm², ratio 5 | AH 6.19, AI 4.70 | 5.44 | 0.55, 0.55 | 1.11 |
| 12 mA/cm², ratio 5 | AE 5.79, BD 3.34, BE 2.96 | 4.03 | 3.10, 0.48, 1.14 | 4.72 |

- Sum over both groups: 1.11 + 4.72 = **5.83**
- Degrees of freedom: (2 − 1) + (3 − 1) = **3**
- $`s_{\text{pe}}^2`$ = 5.83 / 3 = 1.94, so $`s_{\text{pe}}`$ = **1.39**: the scatter of a single run
- Two single runs differ by about $`\sqrt{2}`$ × 1.39 = **1.97**
- 95 % interval for the true value of $`s_{\text{pe}}`$: **0.79 to 5.20**
- Relative to the average P of these five runs (4.60): 1.39 / 4.60 = **30 %** (for lithium
  recovery the same runs give 14 %)
- On $`\ln P`$, the scale of Step 5: sum 0.294, three degrees of freedom, $`s_{\text{pe}}`$ = **0.313**

#### What was actually in each repeat

| Run | Date | Diluate at the start (L) | Lithium in the feed (mg/L) | Measured mass ratio | q | Temperature (°C) | Samples taken at (h) | P |
|---|---|---|---|---|---|---|---|---|
| AH | 2026-07-16 | 1.99 | 400 | 5.08 | 0.95 | 20.5 to 21.4 | 0, 1, 2, 3, 4, 6, 8 | 6.19 |
| AI | 2026-07-18 | 2.00 | 396 | 4.87 | 0.96 | 20.6 to 21.8 | 0, 1, 2, 3, 4, 6, 8 | 4.70 |
| AE | 2026-07-09 | 2.01 | 403 | 4.11 | 0.93 | 21.3 to 21.4 | 0, 1, 2, 3, 4 | 5.79 |
| BD | 2026-09-24 | 2.02 | 334 | 4.72 | 1.11 | 20.2 to 21.1 | 0, 2, 4 | 3.34 |
| BE | 2026-09-24 | 1.96 | 338 | 5.26 | 1.13 | 20.5 to 20.7 | 0, 2, 4 | 2.96 |

Reading it:

- **One comparison suggests a change between sessions, but cannot show it.** BD and BE, run the
  same day, differ by 0.37; AH and AI, two days apart, by 1.49. Pooled, these two pairs give a
  scatter of 0.77 (two degrees of freedom). AE, two and a half months earlier, sits 2.6 above BD
  and BE's average. With two degrees of freedom that gap is not clearly beyond chance, so a change
  between sessions is a hypothesis for Step 9's same-session runs, not a finding.
- **AE's whole-run P rests on its last hour.** Up to 3 hours, AE's P is 3.92, close to BD and BE;
  the last hour, where the concentrate's weight did not change, lifts it to 5.79 (Step 1). That
  reading is the first question for the lab.
- **The base-run "repeats" were not the same experiment.** BD and BE's feeds held about 335 mg/L of
  lithium against AE's 403, so their $`q`$ was about 1.12 against 0.93, and they were sampled every
  two hours instead of every hour, which changes both what the samples remove and the end-point P.
  The temperatures agree within about 1.5 °C, so they are an unlikely cause.
- **So the pooled 1.39 mixes several things:** run-to-run scatter, differences between sessions and
  protocols, and possibly a bad reading. It is used as the yardstick in later steps because it is the
  scatter a new run, made on another day, may meet; but it is not purely the experiment's noise.
- **Three degrees of freedom**, so the true scatter could lie anywhere from 0.8 to 5.2.
- **Not repeats:** AN and AP share a setting but not a starting concentrate; BA ran 18 hours.

</details>

## Step 4: Prepare the inputs

<details open>
<summary><strong>What</strong></summary>

Put the two inputs into the form the fit uses: the feed ratio as its logarithm, and both inputs
rescaled (*coded*) to run from −1 at the lowest tested value to +1 at the highest.

</details>

<details open>
<summary><strong>Why</strong></summary>

**The logarithm of the ratio.** The ratio was varied in doubling steps (5, 10, 20, 40, then 60),
and on a log scale each doubling is an equal step, so the runs are spread evenly instead of
crowding at the low end. It is a reasonable, common choice for a ratio that spans a factor of
twelve, not one that transport physics requires: nothing forces P to be a straight line in
$`\ln R`$, which is why a bend in $`\ln R`$ is one of the candidates in Step 5.

**The logarithm of current density.** Current density was also varied in doubling steps (3, 6, 12),
so it is used on the log scale too, for the same reason. It is now fixed: current density
on its plain scale is not tried, to keep the number of choices made on these few runs small.

**Coding.** Over the tested range, an input and its square rise almost together, so least squares
cannot tell their effects apart, and both coefficients come out unstable with large standard
errors. Centring the input on the middle of its range removes most of that overlap. Coding also
makes the coefficients comparable: each one says how much the output changes from the middle of
the tested range to its edge, whatever the input's units. And the intercept becomes the predicted
output at the centre of the design.

</details>

<details open>
<summary><strong>How</strong></summary>

#### What Step 4 starts from

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`i`$ | current density, in mA/cm² | calculation: [Current density](#current-density) |
| $`R`$ | Mg/Li feed ratio, by mass | calculation: [Feed ratio](#feed-ratio) |
| the runs being fitted | the GO-10 runs that are included, started with the standard concentrate, and whose P could be worked out | CSV: `runs.csv` → `cem`, `include`, `conc_start_salt`, `conc_start_g_l`<br>Model: `Run.cem`, `Run.include`, `Run.conc_start_salt`, `Run.conc_start_g_l`<br>P: [Permselectivity](#permselectivity) |

Step 4 reads nothing new from the files: it reshapes Step 1's two inputs.

#### Taking logarithms

$$\displaystyle v_1 = \ln i, \qquad v_2 = \ln R$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`v_1`$ | current density on the scale the fit uses | calculation: from $`i`$ |
| $`v_2`$ | the feed ratio on the scale the fit uses | calculation: from $`R`$ |
| $`\ln`$ | the natural logarithm: $`\ln 2 = 0.693`$, so every doubling adds 0.693 | notation |

#### Coding

For each input $`v`$, that is $`v_1`$ and then $`v_2`$:

$$\displaystyle x = \frac{v - v_{\text{mid}}}{v_{\text{half}}}, \qquad v_{\text{mid}} = \frac{v_{\max} + v_{\min}}{2}, \qquad v_{\text{half}} = \frac{v_{\max} - v_{\min}}{2}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`x`$ | the coded input: −1 at the lowest value among the fitted runs, 0 at the middle, +1 at the highest. $`x_1`$ is coded current density, $`x_2`$ coded $`\ln R`$ | calculation: the first equation above |
| $`v`$ | the input being coded: $`v_1`$ or $`v_2`$ | calculation: [Taking logarithms](#taking-logarithms) |
| $`v_{\text{mid}}`$ | the middle of the input's range: becomes 0 | calculation: the second equation above |
| $`v_{\text{half}}`$ | half the width of the range: becomes 1 | calculation: the third equation above |
| $`v_{\min}`$, $`v_{\max}`$ | the lowest and highest values of $`v`$ among the runs being fitted | calculation: over the runs being fitted, see [What Step 4 starts from](#what-step-4-starts-from) |

The scales are fixed by the runs being fitted, so they change when runs are added: a new run beyond
the old range moves $`v_{\min}`$ or $`v_{\max}`$, and every coded value with it.

#### Turning a coded value back into a real one

Every prediction is reported in real units:

$$\displaystyle v = v_{\text{mid}} + v_{\text{half}}\, x, \qquad i = e^{v_1}, \qquad R = e^{v_2}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`x`$, $`v_{\text{mid}}`$, $`v_{\text{half}}`$ | as in [Coding](#coding) | calculation |
| $`e^{v}`$ | the exponential, which undoes the natural logarithm: $`e^{\ln i} = i`$ | notation |

#### Checking that coding removed the overlap

For each column $`j`$ of a fitted model:

$$\displaystyle \text{VIF}_j = \frac{1}{1 - r_j^2}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\text{VIF}_j`$ | the variance inflation factor of column $`j`$: how many times larger its coefficient's variance is than it would be with no overlap. 1 means no overlap at all; above about 10, that column's coefficient cannot be trusted | calculation: the equation above |
| $`j`$ | one column of a candidate model, other than the intercept: $`x_1`$, $`x_2`$, $`x_1^2`$ or $`x_2^2`$ | the candidates of Step 5 |
| $`r_j^2`$ | the share of column $`j`$'s variation that the model's other columns explain: the R² of a least-squares fit of column $`j`$ on the other columns | calculation: that fit |

#### Preparing the inputs, in simple terms

> **Logarithms: equal steps for equal factors.** The lab doubled the ratio each time: 5, 10, 20, 40.
> On an ordinary ruler those are unequal steps (5, then 10, then 20 apart). On a log scale every
> doubling is the same step, as each octave on a piano is the same distance up the keyboard:
>
> | R | 5 | 10 | 20 | 40 |
> |---|---|---|---|---|
> | ln R | 1.61 | 2.30 | 3.00 | 3.69 |
>
> Each step is 0.69, which is ln 2. Current density (3, 6, 12) was doubled the same way.
>
> **Coding: one shared ruler from −1 to +1.** On the log scale, current density runs from ln 3 to
> ln 12, and the ratio from ln 5 to ln 60. Coding puts both on the same ruler: the lowest tested
> value becomes −1, the highest +1, the middle 0. For current density that gives 3 → −1, 6 → 0 and
> 12 → +1, because 6 is exactly halfway between 3 and 12 on the log scale.
>
> It helps in two ways. Every coefficient then means the same thing: how much the output changes
> from the middle of what was tested to its edge, so they can be compared. And it untangles an
> input from its square. On the raw scale both rise together (3 → 9, 12 → 144), so least squares
> cannot tell which one deserves the credit. After coding, $`x`$ runs from −1 to +1 while
> $`x^2`$ is high at both ends and low in the middle, so the two move independently.
>
> **VIF: is a column already explained by the others?** If one column can be predicted from the
> others, the fit cannot tell which of them is doing the work, and its coefficient wobbles. A VIF
> of 1 means the column is entirely its own; a VIF of 10 means the others already explain 90 % of
> it.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: the coding formula for each input with its $`v_{\text{mid}}`$ and $`v_{\text{half}}`$, and
the VIFs of the candidate models.

#### The GO-10 inputs, coded

Over the ten standard-concentrate runs:

| Input | $`v_{\min}`$ | $`v_{\max}`$ | $`v_{\text{mid}}`$ | $`v_{\text{half}}`$ | Coded levels |
|---|---|---|---|---|---|
| $`\ln i`$ | 1.117 (AJ, 3.06 mA/cm²) | 2.495 (AE, 12.12 mA/cm²) | 1.806 | 0.689 | 3 → −1, 6 → 0, 12 → +1 |
| $`\ln R`$ | 1.609 (ratio 5) | 4.094 (AW, ratio 60) | 2.852 | 1.242 | 5 → −1, 10 → −0.44, 20 → +0.12, 40 → +0.67, 60 → +1 |

![Current density and its square, before and after coding, for the standard-concentrate runs](figures/plan/step4-coding.png)

- **Coding reduces the overlap** between current density and its square, from a correlation of
  0.99 to 0.44. It cannot remove it fully: current density takes only three levels, and seven of
  the ten runs sit at the top one.
- **The VIFs are all low:** 1.23 for both inputs in the model with ratio and current density; 1.28,
  1.40 and 1.29 for the ratio, current density and its square together; 1.24 for the ratio and its
  square. Each coefficient can be estimated on its own.
- **The ratio arm sits at the top current level.** Every run with a ratio above 5 was run at
  12 mA/cm², where $`x_1`$ = +1, so the two coded inputs have a correlation of 0.43. That is the cross
  design: it is why the interaction cannot be estimated.
- **For the sensitivity check on all twelve runs,** the coding is redone over all of them, so
  current density then runs from 3.06 to 24.11 mA/cm².

</details>

## Step 5: Fit the candidate models and choose one

<details open>
<summary><strong>What</strong></summary>

Fit a small, fixed set of complete equations for the logarithm of P, and choose one by a single
rule, now frozen.

</details>

<details open>
<summary><strong>Why</strong></summary>

Many different polynomials can pass close to a handful of points, so a curve that fits is not, by
itself, evidence that it is right. The reviewers asked why this polynomial; the answer is a
comparison with the other equations the design could support, judged by one rule, now frozen. It
was settled after earlier rules had been tried on these runs, so the choice is exploratory until
Step 9's new runs test it. Fixing the list and the rule matters: choosing terms by trial and error
makes the chosen model look better than it is, because each term was picked for looking
significant.

</details>

<details open>
<summary><strong>How</strong></summary>

#### What Step 5 starts from

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`x_1`$ | coded $`\ln i`$ | calculation: [Coding](#coding), Step 4 |
| $`x_2`$ | coded $`\ln R`$, from the planned ratio | calculation: [Coding](#coding), Step 4 |
| $`y_k`$ | $`\ln P`$ of run $`k`$: the logarithm of its permselectivity | calculation: [Permselectivity](#permselectivity) |
| $`k`$ | one of the runs being fitted, numbered 1 to $`n`$: the ten standard-concentrate runs | the runs being fitted: [What Step 4 starts from](#what-step-4-starts-from) |
| $`s_{\text{pe}}`$, $`\nu_{\text{pe}}`$ | the pure error on $`\ln P`$ (0.313) and its degrees of freedom (3) | calculation: [Pooling the scatter](#pooling-the-scatter), Step 3 |

Step 5 reads nothing new from the files.

**Why the logarithm of P.** P is a ratio: always positive, and it changes by factors rather than
by fixed amounts. A model of $`\ln P`$ can never predict a P below 0, and it lets each step in an
input change P by the same factor. This is now fixed; P on its plain scale is a
sensitivity check.

#### The candidates

| Model | Equation | Coefficients, $`p`$ | The question it answers |
|---|---|---|---|
| C0 | $`\hat y = b_0`$ | 1 | does no setting matter? |
| C1 | $`\hat y = b_0 + b_2 x_2`$ | 2 | does only the ratio matter? |
| C2 | $`\hat y = b_0 + b_2 x_2 + b_1 x_1`$ | 3 | does current density matter as well, in a straight line? |
| C3 | $`\hat y = b_0 + b_2 x_2 + b_1 x_1 + b_3 x_1^2`$ | 4 | does current density matter with a bend, so that P peaks at some current inside the tested range? |
| C4 | $`\hat y = b_0 + b_2 x_2 + b_4 x_2^2`$ | 3 | does the ratio's effect bend, for example level off at high ratios? |

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\hat y`$ | the $`\ln P`$ the model predicts | calculation: the equation |
| $`b_0`$ | the intercept: the predicted $`\ln P`$ at the centre of the design, where $`x_1 = x_2 = 0`$ | fitted, below |
| $`b_1`$, $`b_2`$ | how much $`\ln P`$ changes from the centre to the edge of the tested range of current density and of ratio | fitted, below |
| $`b_3`$, $`b_4`$ | the bend in current density and in ratio | fitted, below |
| $`x_1^2`$, $`x_2^2`$ | the coded inputs squared, which let the line bend | calculation: from $`x_1`$, $`x_2`$ |
| $`p`$ | the number of coefficients in the model, intercept included | count |

Each candidate is complete: a model with a squared term always keeps the straight term of the same
input. There is no $`x_1 x_2`$ term: the cross design cannot estimate it (Step 2). The set covers
the questions the design can answer, and nothing more.

**The set is frozen.** It is not changed again on these runs. New terms, or a different set, wait
for Step 9's runs, which test the choice made here.

#### Fitting by least squares

$$\displaystyle b = \left(X^\top X\right)^{-1} X^\top y$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`b`$ | the model's coefficients $`b_0, b_1, \ldots`$, as one column | calculation: the equation above |
| $`X`$ | the design matrix: one row per run $`k`$, one column per term of the model (a column of 1s for $`b_0`$, then $`x_1`$, $`x_2`$, …) | calculation: from $`x_1`$, $`x_2`$ of each run |
| $`X^\top`$ | $`X`$ turned on its side (rows become columns) | notation |
| $`\left(X^\top X\right)^{-1}`$ | the inverse of $`X^\top X`$, the matrix that undoes it | calculation |
| $`y`$ | the measured values $`y_k`$, as one column | [What Step 5 starts from](#what-step-5-starts-from) |

This is the set of coefficients that makes the sum of squared misses as small as it can be.

#### How well it fits

$$\displaystyle e_k = y_k - \hat y_k, \qquad SS_{\text{res}} = \sum_k e_k^2, \qquad SS_{\text{tot}} = \sum_k \left(y_k - \bar y\right)^2, \qquad s^2 = \frac{SS_{\text{res}}}{n - p}$$

$$\displaystyle R^2 = 1 - \frac{SS_{\text{res}}}{SS_{\text{tot}}}, \qquad R^2_{\text{adj}} = 1 - \left(1 - R^2\right) \frac{n - 1}{n - p}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`e_k`$ | the residual of run $`k`$: how far its measured output is from the fitted one | calculation |
| $`\hat y_k`$ | the fitted output of run $`k`$ | calculation: the model at run $`k`$'s settings |
| $`\sum_k`$ | add up over every run being fitted | notation |
| $`SS_{\text{res}}`$ | the residual sum of squares: what the model leaves unexplained | calculation |
| $`\bar y`$ | the average output over the runs being fitted | calculation |
| $`SS_{\text{tot}}`$ | the total sum of squares: the variation there is to explain, measured from the average | calculation |
| $`n`$ | the number of runs being fitted | count |
| $`n - p`$ | the residual degrees of freedom: runs left over once the coefficients are fitted | calculation |
| $`s^2`$, $`s`$ | the residual variance and its square root, the typical miss on the fitted runs | calculation |
| $`R^2`$ | the share of the variation the model explains; the standard name of the statistic, unrelated to the feed ratio $`R`$ | calculation |
| $`R^2_{\text{adj}}`$ | $`R^2`$ penalised for the number of coefficients, so a term that explains nothing lowers it | calculation |

#### Whether the model, and each term, earns its place

$$\displaystyle F_{\text{overall}} = \frac{\left(SS_{\text{tot}} - SS_{\text{res}}\right) / (p - 1)}{SS_{\text{res}} / (n - p)} \quad \text{compared with } F_{p-1,\,n-p}$$

$$\displaystyle F_{\text{partial}} = \frac{\left(SS_{\text{res,small}} - SS_{\text{res,big}}\right) / \left(p_{\text{big}} - p_{\text{small}}\right)}{SS_{\text{res,big}} / \left(n - p_{\text{big}}\right)} \quad \text{compared with } F_{p_{\text{big}} - p_{\text{small}},\,n - p_{\text{big}}}$$

$$\displaystyle t_j = \frac{b_j}{\operatorname{se}(b_j)}, \qquad \operatorname{se}(b_j)^2 = s^2 \left[\left(X^\top X\right)^{-1}\right]_{jj} \quad \text{compared with } t_{n-p}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`F_{\text{overall}}`$ | the overall F statistic: explained variation per coefficient against unexplained variation per leftover degree of freedom. Large means the model beats predicting the average | calculation: the first equation above |
| $`F_{\text{partial}}`$ | the same comparison between a candidate and a richer one that contains it: how much the added terms cut the misses, against the richer model's leftover misses | calculation: the second equation above |
| small, big | the simpler candidate, and the richer one that contains it | [The candidates](#the-candidates) |
| $`F_{d_1,\,d_2}`$ | the F distribution with $`d_1`$ and $`d_2`$ degrees of freedom; a statistic beyond its 95th percentile has a p-value below 0.05 | statistical table |
| $`t_j`$ | coefficient $`j`$ divided by its standard error: how many standard errors it sits from zero | calculation: the third equation above |
| $`j`$ | one coefficient of the model: 0 for $`b_0`$, 1 for $`b_1`$, … | the model |
| $`\operatorname{se}(b_j)`$ | the standard error of coefficient $`j`$: how much it would vary if the runs were repeated | calculation |
| $`\left[\cdot\right]_{jj}`$ | the entry in row $`j`$, column $`j`$ of the matrix | notation |
| $`t_{n-p}`$ | the t distribution with $`n - p`$ degrees of freedom, read for the p-value | statistical table |

The F and t here are statistics, not Faraday's constant $`F`$ nor the transport numbers
$`t_{\text{Li}}`$, $`t_{\text{Mg}}`$; their subscripts keep them apart.

**The two current-density terms are tested together.** C3 is compared with C1 on both terms at
once, with $`p_{\text{big}} - p_{\text{small}}`$ = 2: a peak can have no straight-line slope at all
near its centre and still a strong bend, so testing the straight term on its own first could miss
it. A lower-order term stays in whenever a higher-order one is in, even if its own p-value is
above 0.05; and the intercept's p-value says nothing about a model, because it depends on where
the coding puts zero.

#### How well it predicts runs it has not seen

$$\displaystyle \text{RMSE}_{\text{LOO}} = \sqrt{\frac{1}{n} \sum_k \left(y_k - \hat y_{(-k)}\right)^2}, \qquad \text{MAE}_{\text{LOO}} = \frac{1}{n} \sum_k \left|y_k - \hat y_{(-k)}\right|, \qquad y_k - \hat y_{(-k)} = \frac{e_k}{1 - h_{kk}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\hat y_{(-k)}`$ | run $`k`$'s output predicted by the model fitted to every run except $`k`$ | calculation: the third equation above |
| $`y_k - \hat y_{(-k)}`$ | the leave-one-out miss of run $`k`$ | calculation |
| $`\text{RMSE}_{\text{LOO}}`$ | the root of the average squared miss: the typical miss on a run the model has not seen, in the output's units | calculation: the first equation above |
| $`\text{MAE}_{\text{LOO}}`$ | the average size of the miss, ignoring its sign; less swayed by one large miss than the RMSE | calculation: the second equation above |
| $`\lvert \cdot \rvert`$ | the size of a number, ignoring its sign | notation |
| $`h_{kk}`$ | the leverage of run $`k`$: how far its settings sit from the others' | calculation: [Leverage](#leverage), Step 6 |

The third equation is why no refitting is needed: for least squares, each leave-one-out miss follows
from the ordinary residual and the leverage. When a run's leverage is 1 (the model passes exactly
through it, whatever it measured), its leave-one-out miss cannot be worked out, and neither can the
model's leave-one-out error.

The misses are worked out on the model's scale, $`\ln P`$, and also turned back into P, where they
mean something to the lab; both are reported.

**An optimistic measure here.** The same twelve runs informed the choices made before this step:
the output scale, the candidate set and the rule for choosing between them, the runs left out. So the leave-one-out error of the
model finally chosen is supporting evidence, not an independent test. The independent test is
Step 9's new runs.

#### Whether it misses by more than the noise

$$\displaystyle F_{\text{lof}} = \frac{\left(SS_{\text{res}} - SS_{\text{pe}}\right) / \left(n_{\text{set}} - p\right)}{SS_{\text{pe}} / \nu_{\text{pe}}} \quad \text{compared with } F_{n_{\text{set}} - p,\,\nu_{\text{pe}}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`F_{\text{lof}}`$ | the lack-of-fit statistic: the misses the noise cannot account for, against the noise | calculation: the equation above |
| $`SS_{\text{pe}}`$ | the pure-error sum of squares, the numerator of $`s_{\text{pe}}^2`$, on the model's own scale, $`\ln P`$ | calculation: [Pooling the scatter](#pooling-the-scatter), Step 3 |
| $`SS_{\text{res}} - SS_{\text{pe}}`$ | the lack-of-fit sum of squares: the part of the misses left once the noise is taken out | calculation |
| $`n_{\text{set}}`$ | the number of distinct settings among the runs being fitted (repeats count once) | count |
| $`\nu_{\text{pe}}`$ | the pure error's degrees of freedom | Step 3 |

Two limits. The test needs runs at *identical* settings, and the repeats here match only in their
planned settings (Step 3). And with three degrees of freedom for the noise, the test is weak: a
p-value above 0.05 means the runs give no evidence against the model, not that the model has
caught everything.

#### Choosing the model

One rule: **among the candidates within 2 AICc units of the lowest, the one with the fewest
coefficients is chosen; between candidates with equally many, the one with the lower AICc.** A
difference of less than 2 is not meaningful support for the more complex model. No candidate may use more than $`n - 2`$
coefficients, so that some degrees of freedom are always left to judge it with.

The F-tests, the leave-one-out error and the lack-of-fit test are reported beside it, as supporting
evidence. They are not further gates: requiring several criteria to agree exactly would let the
choice of criteria decide the answer.

$$\displaystyle \text{AICc} = n \ln \frac{SS_{\text{res}}}{n} + 2K + \frac{2K\,(K + 1)}{n - K - 1}, \qquad K = p + 1$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| AICc | Akaike's information criterion, corrected for few runs: how well the model fits, with a charge for every coefficient. Lower is better; only differences between models on the same output and runs mean anything | calculation: the equation above |
| $`n`$, $`SS_{\text{res}}`$, $`p`$ | the runs, the residual sum of squares, the coefficients | [How well it fits](#how-well-it-fits) |
| $`K`$ | the number of things estimated: the $`p`$ coefficients plus the noise level | calculation |
| $`\ln`$ | the natural logarithm | notation |

If a squared term is kept, its turning point is reported, with where it falls: a turning point
inside the tested range is a result for Step 9 to confirm, not a reason to reject the model.

$$\displaystyle x^\ast = -\frac{b_{\text{linear}}}{2\, b_{\text{squared}}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`x^\ast`$ | the coded value at which the fitted curve turns: its peak or its trough | calculation: the equation above |
| $`b_{\text{linear}}`$, $`b_{\text{squared}}`$ | the input's two coefficients: $`b_1`$ and $`b_3`$ for current density, $`b_2`$ and $`b_4`$ for ratio | fitted |

| Statistic | What it tells the reader | Role |
|---|---|---|
| AICc | which candidate balances fit against the number of terms best | **chooses** |
| R² | share of the variation explained; always rises as terms are added, so never used alone | supporting |
| Adjusted R² | R² penalised for the number of terms | supporting |
| Overall F-test and p-value | whether the model beats predicting the average | supporting |
| Partial F-test against a simpler candidate | whether the terms added earn their place | supporting |
| p-value of each coefficient | whether each term is distinguishable from zero | supporting |
| Leave-one-out RMSE and MAE | how far a prediction of a run left out misses; optimistic here | supporting |
| Lack-of-fit F-test | whether the model misses by more than the repeats scatter; weak here | supporting |

**How this rule was arrived at.** Three earlier versions of this step were tried on these runs, and
the record is kept so that the reader can judge the result. The first added terms in a fixed order,
current density first; the second put the ratio first and took the simpler model whenever two
leave-one-out errors were within one pure error, a yardstick that was wrong, because even a perfect
model misses unseen runs by about one pure error; the third added terms one at a time, keeping
each only if its partial F-test passed. A scientific review then pointed out that stopping when a
straight term fails can miss a peak, and that requiring every coefficient to be significant is not a sound gate. The set and
the rule above replace them, and are frozen. Because the same runs informed these changes, the
results below are exploratory; Step 9 is the test.

**Differs from the manuscript:** the manuscript judged its models on a 75/25 split of the runs and
4-fold cross-validation. With few runs, a quarter held out is two or three runs, and the verdict
depends on which ones. Leave-one-out uses every run for fitting and still tests every run, so it
is used here instead. The manuscript's reported statistics (R², RMSE, MAE, F-statistic and its
p-value) are all included.

#### Choosing between the candidates, in simple terms

> **Five possible answers, now fixed.** Either nothing matters (C0), only the
> ratio matters (C1), current density matters too, in a straight line (C2) or with a best value
> somewhere in the middle (C3), or the ratio's effect bends (C4). Each is fitted to the runs, and
> one score decides.
>
> **The score, AICc,** rewards a model for fitting the runs and charges it for every term it uses.
> A term has to improve the fit by more than its charge to be worth having. Two models whose scores
> are within 2 of each other are treated as equally good, and then the simpler one is taken.
>
> **What the other numbers ask:**
>
> - **R²:** what share of the ups and downs does the model explain? It always goes up when a term
>   is added, even a useless one, so it is never used alone.
> - **F-tests:** is a richer model's improvement bigger than chance alone would give?
> - **Leave-one-out error:** cover up one run, fit the model to the rest, predict the covered run,
>   and note the miss; do that for every run. Here it is a little optimistic, because these runs
>   also shaped the choices.
> - **Lack-of-fit test:** does the model miss by more than repeat runs disagree? With only three
>   degrees of freedom, it can only catch large misses.
>
> **Why freeze it now:** every time a rule is changed after seeing which model wins, the result
> looks better than it is. From here on, only new runs can change the model.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: one table with a row per candidate and a column per statistic above; the sensitivity
checks; and the chosen equation with each coefficient, its standard error and p-value, written both
in coded and in real units.

#### The candidates on the ten standard-concentrate runs

10 runs, 7 distinct settings, pure error 0.313 on the log scale with 3 degrees of freedom.

![AICc and leave-one-out error of each candidate model](figures/plan/step5-candidates.png)

| Model | $`p`$ | R² | Adjusted R² | AICc | Above the lowest | LOO RMSE (in P) | LOO MAE (in P) | Lack-of-fit F (p-value) | The added terms' p-values |
|---|---|---|---|---|---|---|---|---|---|
| C0 | 1 | 0 | 0 | −10.0 | 3.6 | 1.75 | 1.42 | 3.03 (0.20) | |
| **C1** | 2 | 0.547 | 0.491 | **−13.6** | **0** | 1.40 | 1.11 | 1.32 (0.44) | ratio 0.014 |
| C2 | 3 | 0.586 | 0.468 | −8.5 | 5.1 | 2.23 | 1.62 | 1.44 (0.40) | current density 0.44 |
| C3 | 4 | 0.819 | 0.728 | −7.8 | 5.8 | cannot be worked out | cannot be worked out | 0.28 (0.84) | current density 0.089, its square 0.032 |
| C4 | 3 | 0.559 | 0.432 | −7.9 | 5.7 | 1.43 | 1.17 | 1.59 (0.37) | ratio's square 0.68 |

| F-test | F | Degrees of freedom | p-value |
|---|---|---|---|
| C1 against C0: the ratio | 9.67 | 1, 8 | 0.015 |
| C2 against C1: current density, straight | 0.67 | 1, 7 | 0.44 |
| C3 against C1: current density, straight and bent, together | 4.50 | 2, 6 | 0.064 |
| C4 against C1: a bend in the ratio | 0.18 | 1, 7 | 0.68 |

Reading them:

1. **C1, the ratio alone, is chosen.** It has the lowest AICc, and no simpler candidate is within
   2 of it (the average, C0, is 3.6 higher).
2. **Current density: not established, but not ruled out.** The straight term adds nothing
   (p = 0.44). The straight and bent terms together come close (p = 0.064), and C3's curve peaks at
   7.1 mA/cm². But C3 rests on a single run: with only three current levels and one run at
   3 mA/cm², it passes exactly through AJ (leverage 1), so its leave-one-out error cannot be worked
   out, and AICc rates it 5.8 worse than C1. The hint of a best current near 6 to 7 mA/cm² is a
   question for Step 9's runs, not a result.
3. **No bend in the ratio** (p = 0.68).
4. **No candidate fails the lack-of-fit test**, which here is weak evidence (three degrees of
   freedom).
5. **On the log scale,** C1's leave-one-out RMSE is 0.37 (in P, 1.40).

#### Sensitivity checks

| Analysis | Chosen | Ratio law (C1) | Ratio p-value | LOO RMSE of C1 |
|---|---|---|---|---|
| **Primary:** ten standard runs, planned ratio, $`\ln P`$ | C1 | $`P = 7.0\, R^{-0.37}`$ | 0.014 | 1.40 |
| All twelve runs, AN and AP included | C1 | $`P = 6.9\, R^{-0.36}`$ | 0.006 | 1.27 |
| Measured ratio instead of planned | C1 | $`P = 7.1\, R^{-0.39}`$ | 0.014 | 1.39 |
| P on its plain scale | C0: C1 is only 1.4 AICc better | | 0.038 | 1.41 |
| P from the diluate's loss instead of the concentrate's gain | C0 | $`R^{-0.26}`$ | 0.12 | |
| P corrected for the samples taken, at an assumed 10 mL | C1 | $`R^{-0.33}`$ | 0.023 | |
| Whole repeat groups left out at once (leave-one-group-out) | | | | 1.41 |
| The September session (BD and BE) left out at once | | | | 1.43 |
| P from time-weighted concentrations (Step 1) | not refitted: P changes by 2.6 % at most | | | |

The ratio law barely moves between most of the analyses, and leaving whole groups of repeats out
barely changes the prediction error. Two checks disagree. On the plain scale, the gain from the
ratio term is too small to count under the rule. And with P measured from the diluate's loss, the
ratio effect disappears (p = 0.12). So the evidence for the ratio effect is moderate, and it
depends on measuring P from the concentrate, which the unresolved mass audit (Step 1) leaves open.

#### The chosen equation

$$\displaystyle \ln \hat P = 0.903 - 0.455\, x_2, \qquad x_2 = \frac{\ln R - 2.852}{1.242}$$

Standard errors 0.128 and 0.146; the ratio's p-value 0.014. In real units, a power law:

$$\displaystyle \hat P = 7.0 \times R^{-0.37}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\hat P`$ | the predicted whole-run permselectivity: the median of what runs at that ratio would give | calculation: the equations above |
| $`x_2`$ | the coded ratio | [Coding](#coding), Step 4; 2.852 and 1.242 are the standard runs' $`v_{\text{mid}}`$ and $`v_{\text{half}}`$ |
| $`R`$ | the planned Mg/Li feed ratio, by mass | [Feed ratio](#feed-ratio), Step 1 |
| 7.0 | the predicted P at a mass ratio of 1, $`e^{0.903 + 0.455 \times 2.852 / 1.242}`$ | calculation |
| −0.37 | how steeply P falls with the ratio, $`-0.455 / 1.242`$ | calculation |

P = 3.89 at ratio 5, 2.34 at 20, 1.57 at 60. By molar ratio, counting ions, the same law reads
$`4.43 \times R_{\text{molar}}^{-0.37}`$, because the molar ratio is the mass ratio × 6.94 / 24.305.

**Median, not mean.** Turning a predicted $`\ln P`$ back with $`e^{\cdot}`$ gives the *median* P at
that setting. The *mean* is a little higher, by a factor of about 1.05 here, estimated from the
model's own misses.

**What it says.** In these runs, P is lower when the feed holds more magnesium. The fitted power
law lowers P by about 22 % per doubling of the ratio (a factor of $`2^{-0.37}`$ = 0.78); the runs
themselves fall from ratio 5 to 20 and are flat from 20 to 60, a shape these few runs cannot tell
apart from the power law (C4, p = 0.68). This is a finding from these runs, not a
law: P is already normalised for the ratio, so more magnesium lowers lithium's *share* of the charge
even if P stays the same, and P falling as well needs its own explanation (changes in the
membrane's uptake, in concentration polarisation, in ionic strength). The model explains about
half the variation in P (R² = 0.55); the rest may be the differences between sessions seen in Step 3,
other differences between runs that were not recorded, or terms the design cannot estimate.

</details>

## Step 6: Check the chosen model

<details open>
<summary><strong>What</strong></summary>

Check that the chosen equation's errors behave as least squares assumes, and that no single run
decides the result; and produce the figure that shows how well the surrogate performs.

</details>

<details open>
<summary><strong>Why</strong></summary>

The statistics of Step 5 (F, t, p-values) and the intervals of Step 8 assume errors that are
independent (no drift from one run to the next, as a membrane ages), equally spread at every
level, and roughly normal. If the residuals show a pattern, a term may be missing and those numbers
are less trustworthy. With few runs, one unusual run can also pull the
whole surface towards itself. And the predicted-against-measured plot is how the reviewers judge
whether the surrogate is good enough.

</details>

<details open>
<summary><strong>How</strong></summary>

#### What Step 6 starts from

| Symbol | What it is | Where it comes from |
|---|---|---|
| the chosen model | the equation chosen in Step 5, with its $`p`$ coefficients $`b_j`$ | [Choosing the model](#choosing-the-model), Step 5 |
| $`X`$ | the chosen model's design matrix | calculation: [Fitting by least squares](#fitting-by-least-squares), Step 5 |
| $`y_k`$, $`\hat y_k`$, $`e_k`$ | run $`k`$'s measured output, fitted output and residual | calculation: [How well it fits](#how-well-it-fits), Step 5 |
| $`\hat y_{(-k)}`$ | run $`k`$'s output predicted with run $`k`$ left out | calculation: [How well it predicts runs it has not seen](#how-well-it-predicts-runs-it-has-not-seen), Step 5 |
| $`s^2`$, $`s`$, $`n`$, $`p`$, $`\operatorname{se}(b_j)`$ | the residual variance and the typical miss, the number of runs and of coefficients, a coefficient's standard error | calculation: Step 5 |
| $`s_{\text{pe}}`$ | the pure error | calculation: [Pooling the scatter](#pooling-the-scatter), Step 3 |
| the date of each run | the day the run was done, to put the runs in order | CSV: `runs.csv` → `run_date`<br>Model: `Run.run_date` |

Step 6 reads one new column, the run date; everything else comes from Steps 3 and 5.

#### Parity plot

Measured P against the leave-one-out prediction of P, turned back from the log scale, with the line
where they are equal:

$$\displaystyle P_k = \hat P_{(-k)}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`P_k`$ | run $`k`$'s measured P | calculation: [Permselectivity](#permselectivity) |
| $`\hat P_{(-k)}`$ | run $`k`$'s P predicted by the model fitted without it | calculation: [How well it predicts runs it has not seen](#how-well-it-predicts-runs-it-has-not-seen), Step 5 |

The closer the points sit to the line, the better the model predicts runs it has not seen. The
leave-one-out prediction is plotted rather than the fitted value, because a fitted value has
already seen the run it is compared with. No band is drawn around the line: the model's scatter is
on the log scale, so it is wider for high P than for low P, and the prediction intervals of Step 8
show it properly.

#### Standardised residuals

Residuals at the edge of the design are smaller than in the middle, because the fit is pulled
towards runs with high leverage. Dividing each residual by its own standard deviation puts them
all on one scale:

$$\displaystyle r_k = \frac{e_k}{s \sqrt{1 - h_{kk}}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`r_k`$ | the standardised residual of run $`k`$: its residual in units of its own standard deviation | calculation: the equation above |
| $`e_k`$, $`s`$ | the residual and the typical miss | Step 5 |
| $`h_{kk}`$ | the leverage of run $`k`$ | calculation: [Leverage](#leverage) |

If the errors are normal, about 1 run in 20 has $`\lvert r_k \rvert`$ above 2; such runs are
flagged, and checked with the lab.

#### Residual plots

$`r_k`$ against $`\hat y_k`$, against each input $`x_1`$ and $`x_2`$, and against the run date.
Each should scatter evenly around zero:

| Pattern | What it means | What is done |
|---|---|---|
| a curve against $`\hat y_k`$ or an input | a term may be missing | recorded, with the term it points to; the candidate set stays frozen, and the pattern becomes something Step 9's runs should test |
| a funnel: the spread grows with $`\hat y_k`$ | the scatter is not the same everywhere, even on the log scale | reported; the intervals of Step 8 are then too narrow where the spread is large |
| a trend against the run date | the runs drift with time, for example as membranes age or are replaced | reported to the lab; the date cannot be added as an input with so few runs |

#### Why the output is on the log scale

The model is fitted to $`\ln P`$ (Step 5: P is a positive ratio that changes by factors), and each
prediction is turned back into P:

$$\displaystyle \hat P = e^{\widehat{\ln P}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\widehat{\ln P}`$ | the logarithm of P as the model predicts it | calculation: the chosen equation, Step 5 |
| $`\hat P`$ | that prediction turned back into P: the *median* P expected at that setting | calculation: the equation above |
| $`e^{v}`$ | the exponential, which undoes the natural logarithm | notation |

The checks below are therefore made on the log scale, where the model's assumptions apply; the
parity plot and the leave-one-out misses are shown in P, where they mean something to the lab.

#### Normal Q–Q plot

The standardised residuals, sorted from lowest to highest, against the values a normal sample of
the same size would be expected to have:

$$\displaystyle z_k = \Phi^{-1}\!\left(\frac{\text{rank}_k - 0.5}{n}\right)$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`z_k`$ | the value run $`k`$'s residual would be expected to have if the errors were normal | calculation: the equation above |
| $`\text{rank}_k`$ | the place of $`r_k`$ when the residuals are sorted: 1 for the lowest, $`n`$ for the highest | calculation: from $`r_k`$ |
| $`\Phi^{-1}`$ | the inverse of the standard normal distribution: the value below which a given share of a normal population lies. $`\Phi^{-1}(0.5) = 0`$, $`\Phi^{-1}(0.975) = 1.96`$ | statistical table |

The points should lie close to the line $`r = z`$. The Shapiro–Wilk test is reported beside the
plot, a p-value below 0.05 meaning the residuals are unlikely to be normal. A p-value above 0.05 is
weak evidence: with about ten runs, the plot and the test can show only gross departures, such as
one run far off the line. They do not show that the errors are normal, and they say nothing about
whether the runs are independent of each other.

#### Leverage

How far a run's settings sit from the others', and so how strongly the fit is pulled towards it:

$$\displaystyle h_{kk} = \left[X \left(X^\top X\right)^{-1} X^\top\right]_{kk}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`h_{kk}`$ | the leverage of run $`k`$: the share of its own fitted value that comes from its own measurement, between 0 and 1 | calculation: the equation above |
| $`X`$, $`X^\top`$, $`\left(X^\top X\right)^{-1}`$ | as in [Fitting by least squares](#fitting-by-least-squares) | Step 5 |
| $`\left[\cdot\right]_{kk}`$ | the entry in row $`k`$, column $`k`$ of the matrix | notation |
| $`p/n`$ | the average leverage: the leverages always add up to $`p`$ | calculation |

Leverage depends only on the settings, not on the measured values, so it can be worked out before any run
is measured. Runs above $`2p/n`$ are flagged. When $`2p/n`$ is 1 or more, that rule can flag
nothing, and runs above 0.5 are flagged instead: more than half of their fitted value is their own
measurement. A run with $`h_{kk} = 1`$ is fitted exactly whatever it measured, so it cannot be
checked at all: its residual is zero, and its leave-one-out miss and Cook's distance cannot be
worked out. In a cross-shaped design the end of each arm has high leverage by construction; those
runs are expected to be flagged, and deserve the most checking.

#### Cook's distance

How much all the fitted values move when run $`k`$ is left out:

$$\displaystyle D_k = \frac{e_k^2}{p\, s^2} \cdot \frac{h_{kk}}{\left(1 - h_{kk}\right)^2}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`D_k`$ | Cook's distance of run $`k`$: its influence on the whole fit | calculation: the equation above |
| $`e_k^2 / (p\, s^2)`$ | how badly run $`k`$ is fitted | calculation |
| $`h_{kk} / \left(1 - h_{kk}\right)^2`$ | how much pull run $`k`$ has | calculation |
| $`4/n`$, 1 | the levels above which a run is flagged, and above which it is serious | rules of thumb |

A run needs both a large miss and a large pull to have a large $`D_k`$.

#### Refitting without a flagged run

Each flagged run is left out, the chosen model refitted with the coding kept as it was, and each
coefficient's change measured against its own standard error:

$$\displaystyle \Delta_{jk} = \frac{b_j - b_{j(-k)}}{\operatorname{se}(b_j)}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\Delta_{jk}`$ | how far coefficient $`j`$ moves when run $`k`$ is left out, in standard errors | calculation: the equation above |
| $`b_j`$, $`\operatorname{se}(b_j)`$ | coefficient $`j`$ with every run, and its standard error | Step 5 |
| $`b_{j(-k)}`$ | coefficient $`j`$ refitted without run $`k`$ | calculation: [Fitting by least squares](#fitting-by-least-squares), without run $`k`$ |

A shift of more than one standard error means that run, more than the others, decides that
coefficient. The change in the recommended setup (Step 8) is reported too. No run is dropped
without a reason from the lab: an unusual result is a question for the lab, not a reason to delete
a run.

#### Checking the model, in simple terms

> **The residuals are what the model could not explain.** If the model has caught everything real,
> what is left should look like the experiment's own wobble: no pattern, about the same size
> everywhere.
>
> - **Parity plot:** each run's measured value against what the model predicted *without having
>   seen that run*. The closer to the diagonal, the better.
> - **Residual plots:** the misses, plotted against everything that might explain them. A smile or
>   a frown means a bend the model may lack; a fan opening out means the scatter is not the same
>   everywhere; a slope against the date means something changed over time. A pattern is written
>   down and tested with new runs, not fixed by changing the model on these runs.
> - **Q–Q plot:** are the misses shaped like ordinary random noise, mostly small with a few larger
>   ones? Then the points sit on a straight line.
>
> **Leverage and influence: is one run doing all the work?** A seesaw with one child far out at the
> end: that child decides which way it tips. A run at an extreme setting, alone there, is that
> child. Leverage says how far out a run sits; Cook's distance says whether it is actually tipping
> the result. A run far out that agrees with the others is harmless; a run far out that disagrees
> moves everything.
>
> **The test of a worrying run:** fit again without it. If the answer barely moves, the model does
> not depend on it. If it moves by more than its own uncertainty, that one run is carrying the
> conclusion, and it is checked with the lab, or repeated.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: the parity plot, the residual plots and the Q–Q plot with its Shapiro–Wilk p-value; and
a table of each run's leverage, standardised residual and Cook's distance, with the flagged runs
and the coefficient shifts when each is left out.

#### Checks of the chosen model, C1, on the ten standard-concentrate runs

![Parity, misses against current density, Q–Q and influence for the chosen model](figures/plan/step6-checks.png)

| Run | AJ | AH | AI | AE | BD | BE | AF | AG | AT | AW |
|---|---|---|---|---|---|---|---|---|---|---|
| Date (month-day) | 07-22 | 07-16 | 07-18 | 07-09 | 09-24 | 09-24 | 07-11 | 07-12 | 08-29 | 09-03 |
| Measured P | 2.14 | 6.19 | 4.70 | 5.79 | 3.34 | 2.96 | 3.33 | 1.88 | 1.74 | 1.79 |
| Predicted, run left out | 4.32 | 3.58 | 3.76 | 3.62 | 4.00 | 4.08 | 2.98 | 2.44 | 1.86 | 1.38 |
| Leverage $`h_{kk}`$ | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.15 | 0.10 | 0.16 | 0.34 | **0.49** |
| Standardised residual $`r_k`$ | −1.88 | 1.47 | 0.60 | 1.26 | −0.48 | −0.86 | 0.30 | −0.71 | −0.15 | 0.54 |
| Cook's distance $`D_k`$ | 0.32 | 0.19 | 0.03 | 0.14 | 0.02 | 0.07 | 0.01 | 0.05 | 0.01 | 0.14 |

Flagged above $`2p/n`$ = 0.4 for leverage, $`4/n`$ = 0.4 for Cook's distance, and beyond ±2 for the
standardised residual.

Reading them:

- **Parity:** the runs at ratio 5 scatter widely around their prediction, from AJ (2.14 measured,
  4.32 predicted) to AH (6.19 against 3.58); the ratio arm is followed closely.
- **Standardised residuals:** none beyond ±2; AJ comes closest, at −1.88.
- **Against current density:** no straight trend (rank correlation 0.04). At ratio 5, though, the
  6 mA/cm² runs sit above the prediction and the 3 mA/cm² run below it: the same hint of a peak as
  the joint test in Step 5 (p = 0.064). It is recorded as the first thing Step 9's runs should
  test.
- **Against the run date:** no steady drift, but the September repeats (BD, BE) sit below the July
  base run (AE), as Step 3 found.
- **Q–Q:** the points lie close to the line; Shapiro–Wilk p = 0.93. With ten runs, that only rules
  out gross departures.
- **Leverage:** AW (0.49), the far end of the ratio arm, is flagged, as expected by construction.
  Refitting without it moves each coefficient by under half a standard error.
- **Cook's distance:** no run reaches 0.4; the largest is AJ's, 0.32.

No single run decides the result. The pattern worth testing is at ratio 5, across current density.

</details>

## Step 7: Compare with a flexible model

<details open>
<summary><strong>What</strong></summary>

Fit a far more flexible model, one that assumes no equation shape at all, to the same runs, and
compare its predictions of runs left out with the polynomial's, run by run. This step is a check:
it can be skipped without changing the model.

</details>

<details open>
<summary><strong>Why</strong></summary>

A polynomial can only follow the shapes its terms allow. If a far more flexible model
predicts runs left out no better, there is no sign that the polynomial misses a shape these runs
could reveal, and its simplicity and readability win. That is not proof that no better model
exists: one flexible model, with fixed settings, on ten runs, can only flag a problem, not rule one
out. The manuscript makes the same comparison.

</details>

<details open>
<summary><strong>How</strong></summary>

#### What Step 7 starts from

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`i`$, $`R`$ | the two inputs, in their own units: trees need neither logarithms nor coding (below) | calculation: [Current density](#current-density), [Feed ratio](#feed-ratio) |
| $`y_k`$, $`k`$, $`n`$ | the measured P of run $`k`$ (in this step $`y_k`$ is P itself, not its logarithm), and the number of runs being fitted: the trees are fitted to P, since they need no transformation, and every statistic in this step is in P | [What Step 5 starts from](#what-step-5-starts-from) |
| $`\hat y_{(-k)}`$ of the polynomial, $`\text{RMSE}_{\text{LOO}}`$, $`\text{MAE}_{\text{LOO}}`$ | the chosen polynomial's leave-one-out predictions, turned back into P, and its errors | calculation: [How well it predicts runs it has not seen](#how-well-it-predicts-runs-it-has-not-seen), [How well it fits](#how-well-it-fits), Step 5 |

Step 7 reads nothing new from the files. The trees are given the planned current-density levels
(3, 6, 12 mA/cm²) rather than the measured ones, which differ only by measurement noise (12.03 to
12.12 for the 12 mA/cm² runs): a tree would otherwise split on that noise.

#### One tree

A regression tree asks a few yes-or-no questions about the inputs, such as "is $`i`$ below 9?",
and each combination of answers leads to a leaf with one value:

$$\displaystyle f(i, R) = w_\ell \quad \text{when } (i, R) \text{ falls in leaf } \ell$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`f`$ | one tree: a rule that turns a setting into a number | calculation: grown as below |
| $`\ell`$ | one leaf of the tree: a rectangle of settings, bounded by the thresholds of the questions above it | the tree |
| $`w_\ell`$ | the value the tree gives every setting in leaf $`\ell`$ | calculation: [Growing the trees](#growing-the-trees) |

A tree of depth 2 asks at most two questions in a row, so it has at most four leaves. Its
prediction is flat inside each leaf and jumps at each threshold.

#### Boosting: adding trees one at a time

$$\displaystyle \hat y^{(0)} = \bar y, \qquad \hat y^{(u)} = \hat y^{(u-1)} + \eta\, f_u(i, R), \qquad u = 1, 2, \ldots, n_{\text{trees}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\hat y^{(u)}`$ | the prediction after $`u`$ trees; $`\hat y^{(n_{\text{trees}})}`$ is the model's prediction | calculation: the equation above |
| $`\bar y`$ | the starting prediction: the average output of the runs it learns from | calculation |
| $`f_u`$ | tree number $`u`$, grown to predict what the first $`u - 1`$ trees still miss, $`y_k - \hat y^{(u-1)}_k`$ | calculation: [Growing the trees](#growing-the-trees) |
| $`\eta`$ | the learning rate: the share of each tree's correction that is kept | setting, below |
| $`n_{\text{trees}}`$ | the number of trees | setting, below |

Each tree corrects part of what the trees before it left over, so the prediction is built up in
many small steps.

#### Growing the trees

Each question is the threshold that most reduces the squared misses, and each leaf's value is the
average leftover miss of its runs, pulled towards zero:

$$\displaystyle w_\ell = \frac{S_\ell}{n_\ell + \lambda}, \qquad S_\ell = \sum_{k \in \ell} \left(y_k - \hat y^{(u-1)}_k\right)$$

$$\displaystyle \text{gain} = \frac{1}{2} \left[\frac{S_{\text{left}}^2}{n_{\text{left}} + \lambda} + \frac{S_{\text{right}}^2}{n_{\text{right}} + \lambda} - \frac{\left(S_{\text{left}} + S_{\text{right}}\right)^2}{n_{\text{left}} + n_{\text{right}} + \lambda}\right] - \gamma$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`S_\ell`$ | the sum of the leftover misses of the runs in leaf $`\ell`$ | calculation: the first line above |
| $`k \in \ell`$ | the runs whose settings fall in leaf $`\ell`$ | the tree |
| $`n_\ell`$ | the number of runs in leaf $`\ell`$ | count |
| $`\lambda`$ | the shrinkage of each leaf value towards zero, so a leaf holding one run does not copy it in full | setting, below |
| gain | how much a candidate question reduces the squared misses; the question with the largest gain is asked, and none is asked if no gain is positive | calculation: the second line above |
| left, right | the runs on either side of a candidate threshold: below it and above it | the candidate question |
| $`\gamma`$ | the least gain a question must bring to be asked | setting, below |

The settings, as in the manuscript, with XGBoost's own values for the ones the manuscript does not
state:

| Setting | Value | Source |
|---|---|---|
| Number of trees, $`n_{\text{trees}}`$ | 100 | manuscript |
| Depth of each tree | at most 2 | manuscript |
| Learning rate, $`\eta`$ | 0.3 | XGBoost's default |
| Leaf shrinkage, $`\lambda`$ | 1 | XGBoost's default |
| Least gain, $`\gamma`$ | 0 | XGBoost's default |
| Fewest runs in a leaf | 1 | XGBoost's default |
| Starting prediction, $`\hat y^{(0)}`$ | the average output | XGBoost's default since version 2.0 |

Nothing is tuned: tuning the settings on the same few runs that judge the model would flatter it.

**No logarithms, no coding.** A tree only asks whether a value is above or below a threshold, so
any change of scale that keeps the order of the values, such as $`i`$ against $`\ln i`$, coded or not, gives the
same questions and the same predictions.

#### Judging it the same way

Leave-one-out as in Step 5, but by refitting: the trees are grown on every run but $`k`$, run
$`k`$ is predicted, and this is repeated for every run. The leverage shortcut of Step 5 holds only
for least squares. Then $`\text{RMSE}_{\text{LOO}}`$ and $`\text{MAE}_{\text{LOO}}`$ as in Step 5,
and the cross-validated R² that the manuscript reports:

$$\displaystyle Q^2 = 1 - \frac{\sum_k \left(y_k - \hat y_{(-k)}\right)^2}{SS_{\text{tot}}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`Q^2`$ | the share of the variation the model predicts on runs it has not seen. 1 is perfect, 0 is no better than predicting the average, and below 0 is worse than that | calculation: the equation above |
| $`\hat y_{(-k)}`$ | run $`k`$'s P predicted by the model fitted without it: for the trees, by refitting; for the polynomial, as in Step 5, turned back into P | calculation |
| $`SS_{\text{tot}}`$ | the variation of P around its average, in P | calculation |

$`Q^2`$ is worked out for the polynomial too, so the two are compared on the same three numbers.

#### How the two are compared

Run by run: for each run left out, which model came closer to the measured P, and by how much. The
totals, $`\text{RMSE}_{\text{LOO}}`$, $`\text{MAE}_{\text{LOO}}`$ and $`Q^2`$, are reported beside
the run-by-run comparison. There is no pass mark. If the trees come closer in most runs, and by
wide margins, that is reported as a sign that the polynomial may miss a shape, with the runs that
show it, and it becomes something Step 9's new runs should test. It does not change the model on
these runs, because the candidate set is frozen.

The trees are a check on the polynomial, never the basis of a recommendation. They predict in
steps, so their optimum is a whole leaf rather than a point; and their prediction for a run at the
edge of the design, left out, is the value of the nearest runs still in, because a tree cannot
predict beyond the runs it was grown on. Their settings are the manuscript's, and are not tuned:
tuning them on these runs would need its own validation.

**Differs from the manuscript:** the manuscript compared the two models on a 75/25 split and
4-fold cross-validation; here, leave-one-out, as in Step 5. The manuscript's statistics, R² on
unseen runs, that is $`Q^2`$, RMSE and MAE, are all reported.

#### The flexible model, in simple terms

> **One tree is a game of twenty questions, cut down to two.** "Is the current density below 9?
> Is the ratio below 15?" Two answers put a setting in one of four boxes, and every setting in a
> box gets the same prediction, the average of the runs in it.
>
> **Boosting is a team of a hundred such players, taking turns.** The first predicts the average.
> Each next one looks only at what the team still gets wrong and corrects a part of it (30 %),
> never the whole, so that no single player can chase one odd run. Together they can follow
> many shapes, with no equation chosen in advance.
>
> **Why compare with it?** If this free-form team cannot predict runs left out better than the
> simple curve, there is no sign that the curve misses something the runs could show. If it can,
> the runs it predicts better show where to look next.
>
> **Its weakness:** every prediction is an average of runs it has seen, so beyond the last run it
> can only repeat that run. Asked about a setting past the end of the tested range, it answers
> with the edge value, however the trend was heading.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: each run's leave-one-out prediction by the polynomial and by the trees, which came closer,
and the totals.

#### The ten standard-concentrate runs

![The size of each run's leave-one-out miss for the polynomial and the trees, and both models along the ratio](figures/plan/step7-comparison.png)

| Run | AJ | AH | AI | AE | BD | BE | AF | AG | AT | AW |
|---|---|---|---|---|---|---|---|---|---|---|
| Measured P | 2.14 | 6.19 | 4.70 | 5.79 | 3.34 | 2.96 | 3.33 | 1.88 | 1.74 | 1.79 |
| Polynomial (C1) | 4.32 | 3.58 | 3.76 | 3.62 | 4.00 | 4.08 | 2.98 | 2.44 | 1.86 | 1.38 |
| Boosted trees | 5.44 | 4.70 | 6.19 | 3.15 | 4.38 | 4.56 | 4.03 | 3.33 | 1.88 | 1.74 |
| Closer | polynomial | trees | polynomial | polynomial | polynomial | polynomial | polynomial | polynomial | polynomial | trees |

| Model | LOO RMSE | LOO MAE | $`Q^2`$ |
|---|---|---|---|
| Polynomial (C1) | 1.40 | 1.11 | 0.21 |
| Boosted trees | 1.69 | 1.39 | −0.16 |

All in P.

Reading it:

- **The polynomial comes closer in 8 runs of 10.** The trees copy a neighbour when a run is
  left out: AJ is given the average of the 6 mA/cm² runs (5.44), AH the value of AI (4.70) and AI
  that of AH (6.19), and AW, beyond every other ratio, the value of AT (1.74).
- **The trees do not reveal a missing shape, but they could hardly reveal one.** With ten runs and
  fixed settings, each leaf holds only a few runs. The possible current-density peak of Step 5 is
  left to Step 9's runs.
- **Neither predicts P well:** $`Q^2`$ is 0.21 for the polynomial. The scatter between runs
  (Step 3) limits what any model can do with these runs.
- **The manuscript's own comparison** (GO-10, Na/Li brines, modelling lithium flux rather than P)
  found the same order: cross-validated R² of 0.68 for the polynomial and −0.21 for XGBoost.

</details>

## Step 8: Find the most selective setup for a given feed

<details open>
<summary><strong>What</strong></summary>

For a feed of a given Mg/Li ratio (and, as tested, about 400 mg/L of lithium), the current density,
and the run length that goes with it, with the highest predicted P, inside the tested range and
with the measured stack voltage at or below 20 V; together with the lithium recovery and lithium
flux that setup is predicted to give. Every prediction comes
with its confidence and prediction intervals.

</details>

<details open>
<summary><strong>Why</strong></summary>

This is the question the model is built to answer, as in the GO-10 manuscript: how to run the stack
to move lithium most selectively past the competing ion. The lab cannot choose its brine; it can
choose the current density and the run length. So the answer is given *for a feed*. Saying that a
feed with less magnesium separates more easily is a finding about feeds, not a way of running the
stack. If diluting or treating the brine first is an option, its cost and its lithium losses belong
in that comparison; the model does not cover it. The recovery and the lithium flux are reported
beside the answer, because a very selective setup can still move very little lithium, or move it
slowly, and the lab needs to see all three.

</details>

<details open>
<summary><strong>How</strong></summary>

#### What Step 8 starts from

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\hat P`$ | the chosen equation for $`\ln P`$, turned back into P | [Choosing the model](#choosing-the-model), Step 5; [Why the output is on the log scale](#why-the-output-is-on-the-log-scale), Step 6 |
| $`n`$, $`p`$, $`s`$, $`X`$, $`\left(X^\top X\right)^{-1}`$ | the chosen model's runs, coefficients, typical miss, design matrix and the matrix from the fit | calculation: [Fitting by least squares](#fitting-by-least-squares), [How well it fits](#how-well-it-fits), Step 5 |
| $`v_{\text{mid}}`$, $`v_{\text{half}}`$, $`v_{\min}`$, $`v_{\max}`$ | the coding of each input, and the lowest and highest tested values | calculation: [Coding](#coding), Step 4 |
| $`\widehat{\text{recovery}}`$ | the recovery model: Steps 3 to 7 applied in the same way to [lithium recovery](#lithium-recovery), on the logit scale, which keeps a fraction between 0 and 1 (see [The recovery that goes with it](#the-recovery-that-goes-with-it)) | calculation: the same steps |
| $`\hat J_{\text{Li}}`$ | the lithium flux model: Steps 3 to 7 applied in the same way to [lithium flux](#lithium-flux), on the log scale (see [The lithium flux that goes with it](#the-lithium-flux-that-goes-with-it)) | calculation: the same steps |
| $`Q`$, $`A`$ | the charge each run passed, and the membrane area per cell pair | calculation: [building blocks](#building-blocks), Step 1<br>CSV: `runs.csv` → `area_cm2`<br>Model: `Run.area_cm2` |
| each run's highest stack voltage | the highest voltage across the stack during the run, in V | CSV: `stack_readings.csv` → `meter_voltage_v`, the run's highest<br>Model: `StackReading.meter_voltage_v`, over `Run.stack_readings` |
| each run's starting concentrate | the salt and strength the concentrate began with | CSV: `runs.csv` → `conc_start_salt`, `conc_start_g_l`<br>Model: `Run.conc_start_salt`, `Run.conc_start_g_l` |

Step 8 reads one new column, the stack voltage, to check the 20 V limit against what was measured.

#### The question, as an equation

For a feed of ratio $`R_{\text{feed}}`$:

$$\displaystyle \max_{i}\; \hat P(i, R_{\text{feed}}) \quad \text{subject to} \quad i_{\min} \le i \le i_{\max}, \qquad U_{\max}(i, R_{\text{feed}}) \le 20\ \text{V}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\max_{i}`$ | the current density that makes what follows as large as it can be | notation |
| $`\hat P(i, R_{\text{feed}})`$ | the chosen equation at that current density and feed: coded as in Step 4, the prediction turned back into P | calculation |
| $`R_{\text{feed}}`$ | the feed's planned (recipe) Mg/Li ratio by mass, as in the fitted runs: one of the tested ratios, or between them. For a brine known only by analysis, the measured-ratio model of Step 5 is the one to use, $`P = 7.1\, R^{-0.39}`$; measured ratios in these runs averaged about 9 % below planned | the feed |
| $`U_{\max}(i, R_{\text{feed}})`$ | the highest stack voltage at that setting, as measured (below) | [The 20 V limit](#the-20-v-limit) |
| $`i_{\min}`$, $`i_{\max}`$ | the lowest and highest current densities tested with the standard concentrate: a polynomial is not to be trusted beyond the runs it was fitted to | Step 4: $`v_{\min}`$, $`v_{\max}`$ |

The current densities are searched every 0.1 mA/cm². Only ratio 5 was tested at more than one
current density, so at any other ratio the answer rests on the cross design's assumption that
current density acts the same at every ratio (Step 2). Such answers are proposals for experiments,
not tested settings.

#### The 20 V limit

20 V is the lab's operating limit for this stack, not a measure of the limiting current or of where
a membrane fails. There is no model of the voltage yet, so the limit is checked against what was
measured: a current density is allowed for a feed if it lies within the tested currents, and runs
at the nearest tested current at or above it, with the same concentrate, flow and temperature and
a similar ratio, stayed at or below 20 V over the whole run. Passing the limit at one ratio does
not establish it at another: more magnesium makes the feed more conductive and lowers the voltage,
and a weaker feed raises it.

#### The uncertainty of the prediction

Every prediction carries two 95 % intervals, worked out on the log scale and turned back:

$$\displaystyle \text{confidence: } \hat y_0 \pm t_{0.975,\,n-p}\; s \sqrt{h_0}, \qquad \text{prediction: } \hat y_0 \pm t_{0.975,\,n-p}\; s \sqrt{1 + h_0}, \qquad h_0 = x_0^\top \left(X^\top X\right)^{-1} x_0$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| confidence interval | where the *typical* $`\ln P`$ at that setting lies: the uncertainty of the fitted equation alone | calculation: the first expression above |
| prediction interval | where *one new run's* $`\ln P`$ is expected to land, 19 times in 20: the equation's uncertainty plus the run's own scatter | calculation: the second expression above |
| $`\hat y_0`$ | the predicted $`\ln P`$ at the setting being considered | calculation: the chosen equation |
| $`x_0`$ | that setting, coded and written as one row of the design matrix: 1, then the model's terms | calculation: [Coding](#coding), Step 4 |
| $`h_0`$ | the leverage of that setting: how far it is from the tested runs | calculation: the third expression above; the same as [Leverage](#leverage), Step 6, for a setting not yet run |
| $`t_{0.975,\,n-p}`$ | the t value that leaves 2.5 % in each tail, with $`n - p`$ degrees of freedom | statistical table |
| $`s`$ | the typical miss of the model, on the log scale | Step 5 |
| the 1 under the root | the new run's own scatter | |

Both ends are turned back with $`e^{\cdot}`$, so the intervals are wider above the prediction than
below it, and the prediction itself is the median P.

#### Comparing two settings

Two settings, 1 and 2, are told apart by the confidence interval of their difference:

$$\displaystyle \left(x_1 - x_2\right)^\top b \;\pm\; t_{0.975,\,n-p}\; s \sqrt{\left(x_1 - x_2\right)^\top \left(X^\top X\right)^{-1} \left(x_1 - x_2\right)}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`x_1`$, $`x_2`$ | the two settings, coded and written as rows of the design matrix | calculation: [Coding](#coding), Step 4 |
| $`b`$ | the model's coefficients | Step 5 |
| $`\left(x_1 - x_2\right)^\top b`$ | the predicted difference in $`\ln P`$ between them: turned back, the ratio of their predicted P | calculation |

Setting 1 is preferred only if this interval lies above zero. Whether the difference is also
large enough to matter is the lab's call: the plan asks the lab to state the smallest change in P
worth acting on, and does not choose it.

#### When the model cannot choose

If the chosen equation has no term for current density, it predicts the same P at every current
density, and no current is recommended from the model. The plan then reports what the runs
themselves show, as a hint and not as a result, and proposes the runs that would decide it
(Step 9).

#### The recovery that goes with it

Recovery is a fraction between 0 and 1, so its model is fitted on the logit scale, which keeps
every prediction inside those limits:

$$\displaystyle \operatorname{logit}(\text{recovery}) = \ln \frac{\text{recovery}}{1 - \text{recovery}}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| recovery | the share of the lithium on offer collected in the concentrate tank, as a fraction | [Lithium recovery](#lithium-recovery), Step 1 |
| logit | the log of the odds: from minus to plus infinity as recovery goes from 0 to 1 | calculation: the equation above |

The same candidates and the same rule (Step 5) choose its equation, and its predictions carry the
same two intervals.

Recovery cannot be worked out from P alone. With the definitions of Step 1, it satisfies exactly

$$\displaystyle \text{recovery} = q\, \eta_{\text{net}}\, \frac{P}{P + 2\bar R}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`q`$ | the charge per lithium offered | [Charge per lithium offered](#charge-per-lithium-offered), Step 1 |
| $`\eta_{\text{net}}`$ | the share of the charge passed that is found as lithium and magnesium gained by the concentrate: $`(n_{\text{Li}} + 2 n_{\text{Mg}}) F / (Q N)`$ | calculation |
| $`P / (P + 2\bar R)`$ | lithium's transport number: its share of the lithium-plus-magnesium charge that arrived | calculation |
| $`\bar R`$ | the molar Mg/Li ratio offered: the log-mean magnesium over the log-mean lithium in the diluate | calculation: as in [Permselectivity](#permselectivity) |

Because P and recovery share the same measured lithium gain, this is a consistency check on the
numbers, not independent evidence. Predicting recovery from P would also need $`q`$ and
$`\eta_{\text{net}}`$, which is why recovery has its own model; like P's, it holds only at the tested
charge per lithium, with $`q`$ about 0.8 to 1.1: a feed planned at 400 mg/L of lithium, about 2 L of
diluate and the standard charge per area.

#### The lithium flux that goes with it

The flux is always positive and, like P, changes by factors (0.039 to 0.516 mmol/s·m² across the
ten standard runs, a thirteenfold range), so its model is fitted on the log scale, $`\ln J_{\text{Li}}`$,
with the same candidates C0 to C4, the same coding and the same rule for choosing between them. As
for P, the prediction turned back with $`e^{\cdot}`$ is the median flux at that setting.

Unlike P, the flux is expected to depend on current density: by the
[check through the current efficiency](#lithium-flux), $`J_{\text{Li}} = \eta_{\text{Li}}\, i / F`$,
so doubling the current doubles the flux unless lithium's share of the current halves. Within the
ratio-5 runs it rises from 0.079 at 3 mA/cm² to 0.24 at 6 and 0.31 to 0.52 at 12. So the
current-density terms, C2 or C3, may earn their place for the flux where they did not for P, and
the most selective setup and the fastest one need not be the same. Reporting the flux beside P
shows that trade-off rather than hiding it.

Not fitted yet: the flux model's results are to be added under Results, once the program works
the flux out from the data files.

#### Run length

The tested runs all passed about the same charge per membrane area, so each current density was
tested with one run length, and P is a whole-run result at that charge. A current density therefore
comes with its run length:

$$\displaystyle t_{\text{run}} = \frac{Q / A}{i}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`t_{\text{run}}`$ | the run length that goes with current density $`i`$, in hours here (Step 1 uses the same quantity in seconds) | calculation: the equation above |
| $`Q / A`$ | the charge per membrane area the tested runs passed, in mA·h/cm² (1 mA·h = 3.6 C) | calculation: [building blocks](#building-blocks), Step 1 |
| $`i`$ | the current density, in mA/cm² | [The question, as an equation](#the-question-as-an-equation) |

#### Conditions stated with the answer

- **For one feed at a time.** The answer is a current density for a given ratio, not a choice of
  feed, and for a feed like those tested: about 400 mg/L of lithium, about 2 L of diluate and the
  standard charge per area. Another lithium concentration changes $`q`$ and the recovery, and was
  not tested.
- **Run length comes with it.** A setup is a current density *and* its run length; a longer run at
  the same current density passes more charge, and its P was never tested.
- **Off the two arms of the cross, the model assumes no interaction:** that current density has
  the same effect at every ratio. Answers there are proposals for experiments.
- **The voltage limit is checked by measurement, not predicted**, and only at the ratios where it
  was measured.
- **Nothing outside the tested range is recommended**, and P is an apparent selectivity until the
  mass audit closes (Step 1).

#### Finding the most selective setup, in simple terms

> **The question: for the brine you have, how should the stack be run?** The brine's magnesium is
> given; what can be chosen is the current density, and with it the run length. Try every current
> density the runs cover, in small steps, and take the one with the highest predicted P. Then say
> how much lithium that setup recovers.
>
> **Two error bars.** The narrower one says where the *typical* run at that setting would land; the
> wider one says where *your next* run will land, 19 times in 20. A plan for a single run should
> use the wider one.
>
> **When the answer is flat:** if the model predicts the same P at every current density, it has
> nothing to choose with. Then the honest answer is "not yet": show what the runs hint at, and run
> the experiments that would settle it.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: for each feed, the most selective current density, its run length, its predicted P,
recovery and lithium flux with both intervals, and the voltage measured at each tested current
density. The lithium flux model is not fitted yet ([The lithium flux that goes with it](#the-lithium-flux-that-goes-with-it)).

#### The GO-10 runs

![Predicted P by feed with its intervals, P at ratio 5 by current density, and the measured highest voltage of each run](figures/plan/step8-setup.png)

**1. The model cannot yet choose a current density, for any feed.** The chosen equation (C1) has no
current-density term, so at each feed it predicts the same P at every current density from 3.06 to
12.12 mA/cm²:

| Feed ratio (mass) | Predicted P (median) | Typical run, 95 % | One new run, 95 % | Predicted recovery (median) | Typical run, 95 % | One new run, 95 % |
|---|---|---|---|---|---|---|
| 5 | 3.89 | 2.86 to 5.29 | 1.66 to 9.08 | 31.9 % | 27.4 to 36.7 % | 20.6 to 45.8 % |
| 10 | 3.02 | 2.35 to 3.87 | 1.32 to 6.91 | 17.1 % | 14.8 to 19.8 % | 10.4 to 26.9 % |
| 20 | 2.34 | 1.70 to 3.22 | 1.00 to 5.49 | 8.4 % | 6.8 to 10.2 % | 4.8 to 14.2 % |
| 40 | 1.82 | 1.15 to 2.87 | 0.73 to 4.53 | 3.9 % | 2.8 to 5.3 % | 2.1 to 7.1 % |
| 60 | 1.57 | 0.90 to 2.72 | 0.60 to 4.11 | 2.4 % | 1.7 to 3.5 % | 1.3 to 4.7 % |

The recovery model chosen by the same rule is also the ratio alone (C1, on the logit scale): it
explains 96 % of the variation in the logit of recovery, and its typical miss on runs left out is
5.3 points of recovery (the largest, AJ, 10.8). As for P, the joint current-density test comes
close, here closer (p = 0.031); but C3 again passes exactly through AJ, and AICc rates it 3.4
worse, so it is one more reason for the 3 mA/cm² repeat in Step 9, not a result.

**2. The interval at ratio 5, worked:** the predicted $`\ln P`$ is 1.358. With
$`t_{0.975,\,8}`$ = 2.31, $`s`$ = 0.343 and the setting's leverage $`h_0`$ = 0.152, the confidence
half-width is 2.31 × 0.343 × √0.152 = 0.31, giving P from $`e^{1.049}`$ = 2.86 to $`e^{1.666}`$ = 5.29;
the prediction half-width is 2.31 × 0.343 × √1.152 = 0.85, giving 1.66 to 9.08.

**3. What the runs hint at, at ratio 5,** the only feed tested at more than one current density:

| Current density | Run length | P of each run | Average P | Recovery of each run (%) | Highest voltage |
|---|---|---|---|---|---|
| 3 mA/cm² | 16 h | 2.14 | 2.14 | 22.9 | 6.6 V |
| 6 mA/cm² | 8 h | 6.19, 4.70 | **5.44** | 36.6, 37.7 | 10.0 and 10.2 V |
| 12 mA/cm² | 4 h | 5.79, 3.34, 2.96 | 4.03 | 38.3, 29.1, 28.1 | 15.9, 15.9 and 16.2 V |

6 mA/cm² has the highest average, and its voltage is far below 20 V. The joint test of current
density in Step 5 comes close (p = 0.064), and its curve peaks at 7.1 mA/cm²; but that curve rests
on AJ, the single run at 3 mA/cm², and the runs at 12 mA/cm² differ among themselves as much as
the levels differ. At the other feeds only 12 mA/cm² was run, so there is nothing to compare.

**4. The voltage:** with the standard concentrate, every tested run stayed under 20 V (6.6 V at
3 mA/cm², 10.0 to 10.2 V at 6, 12.4 to 16.2 V at 12, lower at higher ratios). Nothing above
12 mA/cm² was run with the standard concentrate: AN and AP reached 18.3 and 16.8 V at 24 mA/cm²
with a stronger, more conductive concentrate. A straight line through the standard runs at ratio 5
would reach 20 V near 16 mA/cm², but that is not a prediction: the voltage can rise faster than a
straight line as the limiting current is approached.

**5. The recovery identity holds as a check:** $`\eta_{\text{net}}`$ lies between 0.50 and 0.66 in
every run. So between a third and a half of the charge passed is not found as lithium and
magnesium gained by the concentrate. Ions leaking back, other ions, current bypassing the
membranes, losses to the electrode rinse or measurement error could each contribute; these numbers
alone cannot say which.

**6. So no setup is recommended yet.** The model supports an association, in these runs, between
more magnesium and lower P, and a proposal to test 6 mA/cm² (8 h) for a ratio-5 feed. It does not
establish a most selective setup; Step 9's runs are designed to.

</details>

## Step 9: Test on runs the model has never seen

<details open>
<summary><strong>What</strong></summary>

Predict the P of runs whose lab results have not arrived yet, write the predictions down with
their intervals and the date before the results exist, and compare when they arrive.

</details>

<details open>
<summary><strong>Why</strong></summary>

Leave-one-out still tests on runs the modeller had seen while choosing the model. A prediction
written down before the result exists cannot have been tuned to it, so it is the strongest test
there is.

</details>

<details open>
<summary><strong>How</strong></summary>

#### What Step 9 starts from

| Symbol | What it is | Where it comes from |
|---|---|---|
| the chosen equation and its interval | as in Step 8 | [The uncertainty of the prediction](#the-uncertainty-of-the-prediction), Step 8 |
| $`\text{RMSE}_{\text{LOO}}`$ | the chosen model's leave-one-out error | Step 5 |
| a new run's planned settings | the feed it will be made up with, and the current it will be run at | CSV: `runs.csv` → `li_feed_mg_l`, `mg_feed_mg_l`, `set_current_ma`, `area_cm2`<br>Model: `Run.li_feed_mg_l`, `Run.mg_feed_mg_l`, `Run.set_current_ma`, `Run.area_cm2` |
| a new run's measured P | worked out exactly as for the fitted runs, once its lab results arrive | calculation: [Permselectivity](#permselectivity), Step 1 |

#### Writing the predictions down first

For each new run, before its lab results exist: its ratio $`R`$ from the planned feed
([Feed ratio](#feed-ratio)), its planned current density from the planned current and the area,
both coded as in Step 4; then its P predicted with its 95 % prediction interval (Step 8). The
predictions are committed to the repository with their date, so the record shows they came first.

**The same protocol as the runs the model was built on**, so that a miss tests the model and not a
change of method: the standard starting concentrate, the same flow, tank volumes and charge per
area. The runs are made in a random order, and each run's date, membrane piece and its history,
sample volumes and weighing order are recorded.

Once the run is done, its measured current density may differ a little from the planned one. The
prediction is then also worked out at the measured current density: that uses only an input, not
an output, so it is still blind.

#### Checking each run

$$\displaystyle \text{inside if } \; \hat P_{\text{lower}} \le P_0 \le \hat P_{\text{upper}}, \qquad e_0 = \ln P_0 - \widehat{\ln P}_0$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`P_0`$ | the new run's measured P | calculation: Step 1 |
| $`\hat P_{\text{lower}}`$, $`\hat P_{\text{upper}}`$ | the ends of the prediction interval written down before the run | Step 8 |
| $`e_0`$ | the miss on the new run, on the log scale, where the interval is symmetric | calculation: the equation above |
| $`\widehat{\ln P}_0`$ | the predicted $`\ln P`$ written down before the run | Step 8 |

Because the interval is not symmetric once turned back into P, a run is checked against its two
ends, not against a distance from the prediction.

#### Is the model overconfident?

If the intervals are honest, each new run lands outside its interval with a probability of 5 %. So
the number of misses among the new runs follows, roughly, a binomial distribution, and a count that
would be unlikely if the intervals were honest is a warning:

$$\displaystyle \Pr\left(\text{at least } n_{\text{miss}} \text{ misses}\right) = \sum_{a = n_{\text{miss}}}^{n_{\text{new}}} \binom{n_{\text{new}}}{a}\, 0.05^{a}\, 0.95^{\,n_{\text{new}} - a}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`n_{\text{new}}`$ | the number of new runs inside the fitted range | count |
| $`n_{\text{miss}}`$ | how many of them fell outside their interval | count |
| $`a`$ | a possible number of misses, counted up from $`n_{\text{miss}}`$ to $`n_{\text{new}}`$ | notation |
| $`\binom{n_{\text{new}}}{a}`$ | the number of ways of choosing which $`a`$ of the $`n_{\text{new}}`$ runs miss | calculation |
| 0.05, 0.95 | the chance that one run misses its 95 % interval, and that it does not | the interval's definition |

If that probability is below 5 %, either the intervals are too narrow, or the protocol or the
membrane changed. The binomial is an approximation:
the new runs share the same fitted coefficients, and runs made in one session may share a batch
effect, so their misses are not fully independent. Several misses call for checking both the model
and whether the protocol changed. What a count of misses means:

| New runs | 1 miss or more | 2 or more | 3 or more |
|---|---|---|---|
| 3 | 14 %: not unusual | 0.7 %: unlikely | |
| 4 | 19 % | 1.4 %: unlikely | |
| 6 | 26 % | 3.3 %: unlikely | 0.2 % |
| 10 | 40 % | 8.6 % | 1.2 %: unlikely |

So one miss in a handful of runs is not unusual; two in a handful are unlikely if the intervals are
honest, and call for checking both the intervals and whether anything about the runs changed.

#### Was leave-one-out honest?

$$\displaystyle \text{RMSE}_{\text{new}} = \sqrt{\frac{1}{n_{\text{new}}} \sum e_0^2}$$

Variables:

| Symbol | What it is | Where it comes from |
|---|---|---|
| $`\text{RMSE}_{\text{new}}`$ | the typical miss on the new runs inside the fitted range | calculation: the equation above |
| $`\sum`$ | add up over the new runs inside the fitted range | notation |

It is worked out on the log scale, like $`e_0`$, and set beside the chosen model's leave-one-out RMSE
on the same scale (0.37 for C1, Step 5); both are also reported in P. If it is much larger,
leave-one-out was optimistic: the model was chosen, in part, to suit the runs it was then tested
on.

#### Which new runs, by priority

- **First, a confirmation run at the recommended setup**, or, while there is none, at the
  most promising candidate (Step 8): the one prediction the plan's conclusion would rest on.
- **Repeats at the settings that carry the hints,** at ratio 5, so that differences between
  current densities can be told from the scatter.
- **A pair of runs at a higher ratio, made in the same session:** one off the cross, at a lower
  current density, and one repeating the ratio arm's 12 mA/cm². It challenges the assumption that
  current density acts the same at every ratio, but one pair estimates an interaction only
  roughly.
- **Two runs at the same setting in the same session**, to measure the scatter within a session
  directly.
- **A repeat at the far end of the ratio arm**, where leverage is highest (Step 6).
- **Runs outside the fitted range test extrapolation** and are reported apart: the model makes no
  promise there, so a miss is information, not a failure.

Runs that must share a session are kept together; the order of the sessions, and of the runs
within each, is drawn at random. Afterwards the new runs join the data, the candidate set of Step 5 may be revisited once, with the
reasons recorded, and Steps 1 to 8 are repeated: the coding of Step 4 changes, and so may the
chosen model.

#### Testing on unseen runs, in simple terms

> **A forecast in a sealed envelope.** Write down "tomorrow: 18 °C, give or take 2" before
> tomorrow comes. It can only be checked fairly because it could not be adjusted after the fact.
> Leave-one-out is a good rehearsal, but the model was chosen while every run was in view; a
> prediction dated before the result is the real test.
>
> **One miss is not a failure.** A 95 % interval is meant to miss 1 time in 20. With four new
> runs, one miss happens about one time in five by chance alone. Two misses out of four happen
> less than 2 times in 100, so then something needs checking: the error bars, or the runs.
>
> **The run that matters most** is the one at the most promising candidate, 6 mA/cm² for a ratio-5
> feed. Once a setup is recommended, a run there is the test the recommendation rests on.

</details>

<details open>
<summary><strong>Results</strong></summary>

To show: a table with one row per new run: its settings, whether it is inside the fitted range,
the predicted P with its interval and the date it was written down, the measured P, and whether it
fell inside; the count of misses with its binomial probability; and $`\text{RMSE}_{\text{new}}`$
beside $`\text{RMSE}_{\text{LOO}}`$.

#### The next GO-10 runs

No GO-10 run is waiting for its results: AW's are in the workbook and have been used. So the test
needs new runs, made with the standard concentrate in a random order. Their predictions, to be
written down and dated before they are run:

| New run | Why this one | Predicted P (95 % prediction interval) | Predicted recovery (95 % prediction interval) |
|---|---|---|---|
| 6 mA/cm², ratio 5 | the candidate from Step 8, 8 h; a third run at the setting with the highest P | 3.89 (1.66 to 9.08) | 31.9 % (20.6 to 45.8 %) |
| 12 mA/cm², ratio 5 | a fourth run at the base settings, 4 h, in the same session as the 6 mA/cm² run, so the two current densities are compared without a change of session | 3.89 (1.66 to 9.08) | 31.9 % (20.6 to 45.8 %) |
| 3 mA/cm², ratio 5 | repeats AJ, 16 h, the run the hint of a peak rests on: is P really lower at a low current density? | 3.89 (1.66 to 9.08) | 31.9 % (20.6 to 45.8 %) |
| 6 mA/cm², ratio 20 | off the cross, 8 h: does current density act the same at a high ratio? | 2.34 (1.00 to 5.49) | 8.4 % (4.8 to 14.2 %) |
| 12 mA/cm², ratio 20 | its pair, 4 h, in the same session; it also repeats AG's settings | 2.34 (1.00 to 5.49) | 8.4 % (4.8 to 14.2 %) |
| 12 mA/cm², ratio 60 | repeats AW, 4 h, the run with the most leverage: tests the high-ratio end | 1.57 (0.60 to 4.11) | 2.4 % (1.3 to 4.7 %) |
| 12 mA/cm², ratio 5, a second run | a duplicate of the base run in the same session: measures the scatter within a session directly | 3.89 (1.66 to 9.08) | 31.9 % (20.6 to 45.8 %) |

- **The model predicts the same P for the three ratio-5 runs**, because it has no current-density
  term. After the runs, C3 is refitted and the current-density contrast (6 against 3 and 12 mA/cm²)
  is judged by its 95 % confidence interval on the log scale, as in Step 8's
  [comparing two settings](#comparing-two-settings), and against the smallest change in P the lab
  declares worth acting on.
- **The pair at ratio 20 is a first test of the interaction.** Made in the same session, its
  difference is not blurred by any change between sessions (Step 3); one pair still measures it
  only roughly.
- **Every run gets the mass audit of Step 1**, with its sample volumes and weighing order recorded,
  before its P is used.
- **A lithium-free starting concentrate** would make the lithium gain easier to measure at high
  ratios, where the concentrate gains only about 13 mg/L of lithium on top of the 75 mg/L it starts
  with. But it changes the concentration differences across the membrane, so it is a separate,
  paired experiment on the protocol, not one of these blind tests.
- **24 mA/cm² with the standard concentrate is not proposed** until its voltage is known to stay
  under 20 V (Step 8).

</details>
