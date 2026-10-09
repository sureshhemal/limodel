# limodel

[![tests](https://github.com/sureshhemal/limodel/actions/workflows/tests.yml/badge.svg)](https://github.com/sureshhemal/limodel/actions/workflows/tests.yml)

A model for finding the best electrodialysis setup for separating lithium from magnesium.

**The question:** for a feed with a given Mg/Li ratio, which current density and which membrane give the best Li selectivity?

**What counts as "best":**

- **Maximise** permselectivity `P = (t_Li / t_Mg) / (c_Li / c_Mg)`
  - `t` is each ion's share of the charge carried: `t_Li = n_Li / (n_Li + 2·n_Mg)`, using moles gained by the concentrate
  - `c` is the feed concentration at the start of the run (dilute, t = 0), in mol/m³
- **Safety gate:** starting supply voltage ≤ 20 V (membranes break above it)
- **Usefulness gate:** Li recovery at the end of the run ≥ 35% (provisional)

The approach follows §2.5 of the GO-10 manuscript: a second-order polynomial surrogate model, with XGBoost fitted only as a comparison.

**Where it is now:** the data is converted from the workbook, `limodel verify` compares it cell by cell with that workbook, and `limodel check` reports everything wrong with it. `limodel analyze` leaves out the runs it cannot use and clears the readings that cannot be right, naming every one. The calculations come next.

## Setup and running

### 1. Install uv (once per computer)

[uv](https://docs.astral.sh/uv/) manages Python itself, the project's virtual environment (`.venv/`) and its packages. It works like Composer for PHP.

- **macOS:** `brew install uv`
- **Windows (PowerShell):** `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

Check it with `uv --version`.

### 2. Get the project

Clone or copy the project folder, then open a terminal in it:

```
cd Li-Research
```

### 3. Choose the Python version (recommended)

```
uv python pin 3.13
```

This writes `.python-version`. uv downloads Python 3.13 for this project if it isn't installed, and it doesn't affect any other Python on the computer. 3.13 is safer than the newest release for the scientific packages.

### 4. Install everything

```
uv sync
```

This creates `.venv/`, installs the dependencies and dev tools, installs `limodel` from `src/`, and writes `uv.lock` with the exact versions. Run it again after pulling changes, or whenever `pyproject.toml` changes.

### 5. Run

```
uv run limodel --help     # the commands
uv run limodel convert    # rebuild the data files from the workbook
uv run limodel check      # list everything wrong with the data
uv run limodel verify     # compare every value with the workbook
uv run limodel analyze    # calculate, fit, and report the best setup
```

`uv run` always uses the project's `.venv`, so there's no need to activate it.

`check` never fails, even on unreadable data — that is the point of it. The commands that compute results refuse invalid data instead; see [Everyday workflow](#everyday-workflow).

> `convert`, `check`, `verify` and `analyze` exist so far; `analyze` reports what the modelling can use, and grows a stage as each module is written. Each new command is an `@app.command()` function in `src/limodel/cli/main.py`.

### 6. Tests and notebooks

```
uv run pytest            # run the tests in tests/
uv run pytest -v         # one line per test
uv run jupyter lab       # then open notebooks/explore.ipynb
```

`notebooks/explore.ipynb` loads the runs through `DataLoader` and shows, cell by cell: one
run as objects, the settings of every run, how conductivity and weight move, the chemistry
worked through for a single run, the same table for all of them, the two arms of the design
plotted, and the weights that cannot be true. Run it top to bottom.

The tests also run on every pull request, through `.github/workflows/tests.yml`.

### Everyday workflow

1. **`uv run limodel convert`** — rebuilds the four files in `data/` from the workbook. It asks first, because it replaces them.
2. **`uv run limodel check`** — lists every problem in the data. It never fails, so it can be run at any time.
3. Fix those in the workbook and convert again.
4. **`uv run limodel verify`** — confirms the files still hold exactly what the workbook holds.
5. Repeat until `check` reports nothing.
6. **`uv run limodel analyze`** — the modelling. It names the runs it cannot use, then reports what it found.

### Adding packages

```
uv add xgboost           # a dependency the app needs
uv add --dev ruff        # a tool only for development
```

Both update `pyproject.toml` and `uv.lock`. Commit those two files.

### PyCharm

- *Settings → Project → Python Interpreter* → select the project's `.venv/bin/python` (created by `uv sync`)
- Right-click `src` → *Mark Directory as* → *Sources Root*

## Project structure

```
Li-Research/
├── .gitignore                  ← ignores .venv, output/, .env, .idea, Excel lock files
├── data/
│   ├── runs.csv                ← one row per experiment
│   ├── stack_readings.csv      ← power log for every run
│   ├── tank_readings.csv       ← conductivity, pH, temp, weight per tank
│   └── samples.csv             ← lab results for every sample
├── docs/
│   ├── plan-for-building-the-model.md  ← the model: every step and decision (the only source)
│   └── plan-scientific-review.md       ← an independent scientific review of the plan
├── output/                     ← generated reports (git-ignored)
├── notebooks/
│   └── explore.ipynb           ← load the runs and see every number, cell by cell
├── src/limodel/
│   ├── config.py               ← settings, read once from .env
│   ├── data_loader.py          ← the front door: the only thing the app depends on
│   ├── sources/
│   │   └── csv_source.py       ← reads data/, validated against the schema
│   ├── schema/                 ← one pandera model per file: what a CSV must look like
│   │   ├── run.py
│   │   ├── stack_reading.py
│   │   ├── tank_reading.py
│   │   └── sample.py
│   ├── models/                 ← one pydantic model per thing: what the app works with
│   │   ├── run.py              ← a run, with its readings inside it
│   │   ├── stack_reading.py
│   │   ├── tank_reading.py     ← carries the sample drawn from it, if there was one
│   │   └── sample.py
│   ├── analyzer/               ← the modelling
│   │   ├── analyzer.py         ← drives the modelling, returns data
│   │   ├── journal.py          ← what was left out of the modelling, and why
│   │   ├── thresholds.py       ← every number the checks compare against
│   │   └── preprocess/         ← getting the runs ready
│   │       ├── preprocessor.py ← every step in order, each on what the last returned
│   │       └── steps/          ← one class per step: the runs marked not to be used,
│   │           │                 the readings that cannot be right, the runs the lab
│   │           │                 cannot answer for
│   │           ├── inspectors/ ← one per tank, and one for the power log
│   │           └── checks/     ← one rule each: readings in, the worst offender out
│   ├── checks.py               ← finds every data problem, without raising
│   ├── workbook/               ← the experiment workbook, in and out
│   │   ├── cells.py            ← where everything sits in a run sheet
│   │   ├── convert.py          ← the workbook → the four CSV files
│   │   └── compare.py          ← the four CSV files → every difference from the workbook
│   └── cli/                    ← terminal-only, replaced in phase 2
│       ├── main.py             ← the terminal app: which commands it has, and their options
│       ├── settings.py         ← a setting turned into a value, or a plain message and exit
│       ├── commands/           ← one class per command, holding what it does
│       │   ├── convert.py
│       │   ├── check.py
│       │   ├── verify.py
│       │   └── analyze.py       ← prints what the analyzer found
└── tests/
    ├── conftest.py             ← fixtures
    ├── fixtures/*.csv          ← small test data, independent of any workbook
    ├── commands/                ← one file per command
    ├── sources/                ← loader, source and checks tests
```

## How the pieces fit

```
                 ┌─ raw_tables() ─► checks ───────────────────────► `limodel check`
data/*.csv ─► DataLoader
                 └─ load() ─► list[Run] ─► analyzer ─────────────────► cli ─► output/
```

Everything reads its data through `DataLoader`, which picks a source from `config.DATA_SOURCE`.

- **`load()`** validates every table against its schema and returns the runs as objects, so the modelling can never run on bad data.
- **`raw_tables()`** hands the tables over unchecked, which is how `check` reports problems instead of refusing to open the files.

The objects are the shape the science reads:

```python
run = DataLoader().load()[0]

run.id                              # "AE"
run.cem, run.cell_pairs             # "GO-10", 10
run.stack_readings[0].supply_voltage_v
run.tank_readings[0].weight_g       # the tank at that minute
run.tank_readings[0].sample.li_mg_l # the sample drawn from it, or None
```

A sample belongs to the tank reading it was drawn from, so weight and concentration — the two halves of "how many moles" — sit on the same object. Every object also has a derived `id` (`AE`, `AE:60`, `AE:conc:60`, `AE1`) and its foreign keys (`run_id`, `tank_id`), computed from the natural keys rather than stored.

The modelling turns those objects into **one summary row per run**, and from there it is pandas again: a 21-row table is what gets handed to scikit-learn.

### `data/`: raw values only, and not in git

The CSV files hold only what was set, measured at the rig, or reported by the lab. Every derived number is calculated by the code. To correct a value, fix the workbook and re-run the converter; everything downstream updates.

| File | One row per | Contents | Recorded |
|---|---|---|---|
| `runs.csv` | experiment | How the run was set up | before the run |
| `stack_readings.csv` | time mark of a run | The power log | during the run |
| `tank_readings.csv` | tank at a time mark | Conductivity, pH, temperature, weight | during the run |
| `samples.csv` | sample | Li, Mg, Na, K, Ca (ICP) and TOC | by the lab, later |

The files themselves are **git-ignored**: it is experimental data, regenerated from the workbook with `limodel convert`, so a clone starts with an empty `data/` folder.

**[docs/plan-for-building-the-model.md](docs/plan-for-building-the-model.md) is the only source for the model. Its Step 1 says which CSV column, and which workbook cell, every quantity comes from.**

## The code

### `src/limodel/`: the science

Pure Python. It never prints, saves files or draws charts. Every function returns plain data (numbers, pandas tables, dataclasses), so the same code can later serve a Django API and a Vue frontend unchanged.

| Module | Job |
|---|---|
| `config.py` | Settings, read once from the environment and `.env`: where the data comes from, where it lives, and where the workbook is. |
| `data_loader.py` | The front door. Everything else asks it for tables and never learns where they came from. |
| `sources/csv_source.py` | Reads the four CSV files, caches each one, and names the file when it is missing. |
| `schema/` | One [pandera](https://pandera.readthedocs.io) model per file: types, required values, ranges, uniqueness, no unexpected columns. Every table is validated as it is handed out. |
| `models/` | One [pydantic](https://docs.pydantic.dev) model per thing — `Run`, `StackReading`, `TankReading`, `Sample` — with the nesting, the computed ids and the foreign keys. This is what `load()` returns. |
| `checks.py` | Finds every problem in one pass without raising, and explains each in plain words. Still to add: cross-table rules such as mass balance and samples still waiting on the lab. |
| `analyzer/` | The modelling. `Analyzer.analyze()` is the one public entry: it loads the runs, sets aside the ones it cannot use, and runs each stage in order. It returns an `Analysis`, writes what it left out to the `Journal` it was given, and prints nothing. Preprocessing is a tuple of steps; the reading checks are one inspector per tank plus one for the power log, each holding the rules its own readings get. Every number those rules compare against is in `thresholds.py`. |
| `workbook/` | The experiment workbook: `convert.py` builds the four CSV files from it, copying every value as recorded and reporting rather than correcting; `compare.py` walks the sheets and reports every value the CSV files do not match, including a reading that never arrived. `cells.py` holds the sheet layout both of them read. |

### `src/limodel/cli/`: the terminal interface

The only part that prints, draws or writes files. It is replaced by Django + Vue in phase 2.

`main.py` defines the `limodel` terminal app: each command is an `@app.command()` function that asks `settings.py` for what it needs and hands the work to a class in `commands/`, one file per command. A setting that is missing or wrong is explained and exits, rather than raising. So far there are three:

| Command | Does |
|---|---|
| `limodel convert` | Rebuilds the four data files from the workbook. Asks before replacing them, unless `--force` |
| `limodel check` | Lists every problem in the data, and never fails |
| `limodel verify` | Compares every value with the cell it came from in the workbook, named by `WORKBOOK` in `.env` |
| `limodel analyze` | Runs the modelling: names the runs it cannot use, then each stage as it is written |

`analyze` gains a stage as each part of the modelling is written.

### `tests/`

Fixture CSV files under `tests/fixtures/` stand in for real data, so the tests do not depend on any workbook.

| File | Covers |
|---|---|
| `sources/test_csv_source.py` | loading, types, caching, and every kind of rejection |
| `sources/test_data_loader.py` | choosing the source, and the shape of what `load()` returns |
| `sources/test_find_problems.py` | each kind of problem, reported once, with the right run and column |
| `commands/test_check.py` | the command prints the list and exits 0 even when the data is unreadable |
| `commands/test_convert.py` | the four files written from a workbook, a value copied as recorded, a warning instead of a correction, and the question before replacing files |
| `commands/test_verify.py` | a workbook built in the test, matching and mismatching, and a missing `WORKBOOK` |
| `commands/test_analyze.py` | the runs it counts, and the ones it names as still waiting on the lab |
| `analyzer/test_analyzer.py` | which runs the modelling works from, returned as data and printing nothing |

## Phases

1. **Phase 1 (now):** pure Python, run from the terminal, reading CSV files on one computer.
2. **Phase 2:** Django (API) + Vue frontend. `src/limodel/` carries over unchanged; `cli/` is replaced and the data source can change behind `DataLoader`.
