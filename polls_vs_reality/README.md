# Polls vs. Reality

**BUS216F — Python and Applications to Business Analytics II**  
**Project:** 2024 U.S. Presidential Polling Accuracy Dashboard
**Lynca Saito, Jeremy Schneider, Benjamin Schwartz**

## Project overview

Polls vs. Reality is an interactive Python and Streamlit application that compares pre-election presidential polling estimates with official 2024 election results in seven competitive states: Arizona, Georgia, Michigan, Nevada, North Carolina, Pennsylvania, and Wisconsin.

The application addresses three questions:

1. **Polling accuracy:** How far did final pre-election polling margins differ from the actual margins?
2. **Error direction:** Were estimates more favorable to Harris or Trump relative to the final outcome?
3. **Accuracy over time:** Did polling estimates move closer to the eventual election results as Election Day approached?

This is a retrospective descriptive analysis, not a forecast of future elections.

## Data sources

- **Electoral-Vote.com:** 2024 presidential polling archive, `data/pres_polls.csv`. [Archive and download information](https://www.electoral-vote.com/evp2024/Info/data.html)
- **Federal Election Commission (FEC):** Official 2024 presidential results, `data/2024presgeresults.xlsx`. [FEC election results](https://www.fec.gov/introduction-campaign-finance/election-results-and-voting-information/)

The original source files are included in the project. The dashboard reads these local files; it does not require live web requests during the demo.

The study filters polling records to the seven states, excludes archive rows labeled `Election 2024`, and uses polls ending from July 22 through November 4, 2024. The original polling CSV has generic `Dem` and `GOP` labels; the date cutoff and selected cross-checks support interpreting this period as Harris–Trump polling, but not every row has independently verified candidate identification.

## Setup in VS Code

Open the folder containing `app.py`, `analysis.py`, `data_loader.py`, and `requirements.txt` in VS Code. In a terminal opened in that folder:

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

**Windows PowerShell:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL displayed in the terminal (usually `http://localhost:8501`). Use the sidebar to choose a polling lookback window (7, 14, or 21 days) and a state for the time-series detail chart.

## Dashboard features

- **A · Polling accuracy:** Grouped chart and table comparing final polling margins with actual margins, including state-specific absolute errors.
- **B · Error direction:** Horizontal bar chart of signed errors and an automatically generated description of their direction.
- **C · Accuracy over time:** Seven-state mean absolute error over time, a selected state's polling margin against its eventual result, and an early-versus-late comparison.
- **Method & data:** Data sources, formulas, cleaning counts, a sensitivity comparison across 7/14/21-day windows, limitations, and downloadable final comparison CSV.

The early-versus-late comparison always uses the fixed 14-day baseline, even when the sidebar changes the window used by the other charts. Its periods are August 15–31, 2024 and October 19–November 4, 2024. Only dates with qualifying estimates for all seven states are used.

## Calculations

Define the margin as **Harris minus Trump**, in percentage points:

```text
Polling margin       = Harris polling % − Trump polling %
Actual margin        = (Harris votes − Trump votes) / total presidential votes × 100
Signed polling error = Polling margin − Actual margin
Absolute error       = |Signed polling error|
```

A positive signed error means the polling estimate was more favorable to Harris than the eventual result; a negative signed error means it was more favorable to Trump. A smaller absolute error means a polling estimate was closer to the eventual result.

Each polling record receives equal weight within its state's trailing window, and each state contributes equally to seven-state average error. A 14-day window is the baseline; 7- and 21-day windows provide a sensitivity check. Missing coverage is not treated as zero error.

## Example results (14-day baseline)

The current included datasets produce the following descriptive findings:

- Final seven-state **mean absolute error: 2.83 percentage points** using **83** polls in the final 14-day window.
- Final signed error: **+2.83 percentage points** across the seven-state average.
- Window comparison: **7 days = 2.91 pp** (44 polls), **14 days = 2.83 pp** (83 polls), **21 days = 2.79 pp** (104 polls).
- Early versus late average absolute error: **4.16 pp** (14 qualifying dates) versus **2.67 pp** (17 qualifying dates), a **1.49 pp reduction** in late-period error.

The dashboard computes these statistics from the data rather than hardcoding the displayed findings.

## Project structure

```text
polls_vs_reality/
├── app.py                         # Streamlit interface and plots
├── analysis.py                    # Snapshots, errors, and time comparisons
├── data_loader.py                 # Read, filter, clean, and validate datasets
├── requirements.txt               # Python dependencies
├── README.md
├── data/
│   ├── pres_polls.csv
│   └── 2024presgeresults.xlsx
└── tests/
    ├── __init__.py
    ├── test_analysis.py           # Automated pytest checks
    ├── show_polling_windows.py    # Prints sensitivity comparison
    └── show_early_late.py         # Prints early/late comparison
```

## Testing and demonstration scripts

Run automated checks from the project root:

```bash
python -m pytest tests/ -v
```

The project currently contains six automated tests, including checks for input/state coverage, margin calculations, daily time-series output, invalid polling-window lengths, window comparisons, and early-versus-late comparisons.

To print the two comparisons separately in the terminal:

```bash
python -m tests.show_polling_windows
python -m tests.show_early_late
```

The scripts display calculated results; they are distinct from the automated `pytest` assertions.

## Assumptions and limitations

- The CSV does not explicitly name both candidates in every record. Selected transition-period polls were cross-checked, but candidate identities were not verified individually for the whole archive.
- All poll records receive equal weight, regardless of sample size, pollster, or survey mode. This is not a professionally weighted polling model.
- The time series uses poll fieldwork ending dates, not necessarily publication dates; it does not reconstruct precisely what was publicly known on each date.
- Comparing an earlier poll with the final election outcome combines potential measurement error with real changes in voter preferences. It cannot establish whether polling methodology itself improved.
- Survey availability varies by state and date. Seven-state time-series averages require all seven states to have recent observations.
- Rolling daily averages overlap and are not statistically independent.
- Results are restricted to seven states and one election cycle and should not be generalized to all U.S. polls or elections.

## Future improvements

Possible extensions include verifying each transition-period poll against its original release, comparing additional election cycles, analyzing individual pollsters or sample-size weighting, and using release timestamps when available to reconstruct the real-time information environment.

## AI-assisted development and human review

Python code was developed with AI assistance and then reviewed and refined through manual examination, local execution, and testing. Human refinements included: checking candidate-label assumptions; making filtering decisions explicit; adding a data-quality report; validating polling-window inputs; checking sensitivity to alternative windows; and refining chart labels and interpretations. AI-generated output was not treated as sufficient evidence that the calculations were correct.