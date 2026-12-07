"""
Data Loader for the Polls vs. Reality project.

This file reads and cleans two datasets:
1. Historical 2024 presidential election polls from Electoral-Vote.com
2. Official 2024 presidential election results from the FEC

The goal is to prepare both datasets in a consistent format
so they can be compared later in analysis.py.
"""

from pathlib import Path
import pandas as pd


# Locate the folder containing our original CSV and Excel files.
# __file__ refers to this Python file, so the program can find
# the data folder regardless of where the terminal is opened.
DATA_DIR = Path(__file__).resolve().parent / "data"


# Define the seven swing states included in our analysis.
# This keeps the project focused on the same states throughout.
STATES = [
    "Arizona",
    "Georgia",
    "Michigan",
    "Nevada",
    "North Carolina",
    "Pennsylvania",
    "Wisconsin",
]


# The FEC workbook uses state abbreviations, while our
# polling dataset uses full state names.
# This dictionary allows us to standardize both datasets.
STATE_CODES = {
    "AZ": "Arizona",
    "GA": "Georgia",
    "MI": "Michigan",
    "NV": "Nevada",
    "NC": "North Carolina",
    "PA": "Pennsylvania",
    "WI": "Wisconsin",
}


# Our study focuses on the Harris-Trump election period.
# Electoral-Vote.com began transitioning to Harris-Trump
# polling after Biden withdrew from the election on July 21.
#
# We use July 22 as the starting cutoff to exclude earlier
# Biden-era polling data as much as possible.
#
# Important limitation:
# The original CSV labels candidates only as "Dem" and "GOP".
# Therefore, this date filter does not independently confirm
# which Democratic candidate was surveyed in every poll.
START_DATE = pd.Timestamp("2024-07-22")

# November 5 was Election Day.
# End the study on November 4 to avoid including
# observations from Election Day or afterward.
END_DATE = pd.Timestamp("2024-11-04")


def load_polls(path=DATA_DIR / "pres_polls.csv", return_report=False):
    """
    Load and clean the historical presidential polling data.

    The function filters the dataset to our seven swing states
    and selected study period, removes invalid records,
    and calculates each poll's Harris-Trump margin.

    If return_report=True, the function also returns a
    summary of how many rows were removed at each step.
    """

    # STEP 1: Read the original CSV file into a DataFrame.
    raw = pd.read_csv(
        path,
        dtype={"State": str, "Date": str, "Pollster": str}
    )

    # Verify that all columns needed for our analysis exist.
    # Stop with an error if the source file is missing a column.
    needed = {"State", "Dem", "GOP", "Date", "Pollster"}

    if not needed.issubset(raw.columns):
        raise ValueError(
            f"Polling CSV missing columns: {needed - set(raw.columns)}"
        )

    # Create an empty list to track the data-cleaning process.
    # Each entry will describe a cleaning step and its row counts.
    cleaning_report = []

    # Define a small helper function to record cleaning results.
    def record_step(step_name, before, after):
        cleaning_report.append({
            "Cleaning Step": step_name,
            "Rows Before": before,
            "Rows After": after,
            "Rows Removed": before - after
        })

    # Record the initial number of rows in the original dataset.
    original_count = len(raw)

    # Rename the source columns to make them easier to understand.
    # Within our selected study period, we treat "Dem" and "GOP"
    # as Harris and Trump estimates, respectively.
    #
    # Limitation: The source CSV does not explicitly identify
    # the Democratic candidate surveyed in each individual poll.
    df = raw.rename(columns={
        "State": "state",
        "Dem": "harris_pct",
        "GOP": "trump_pct",
        "Date": "end_date",
        "Pollster": "pollster",
        "Len": "poll_length"
    }).copy()

    # STEP 2: Keep only the seven swing states.
    before = len(df)

    df = df[df["state"].isin(STATES)].copy()

    record_step("Keep seven swing states", before, len(df))

    # STEP 3: Remove special election-result records.
    # The source includes rows labeled "Election 2024",
    # which contain election results rather than actual polls.
    # Including these would distort our polling analysis.
    before = len(df)

    df = df[
        ~df["pollster"].str.contains(
            "Election 2024", case=False, na=False
        )
    ].copy()

    record_step("Remove election-result rows", before, len(df))

    # STEP 4: Convert dates and percentages into usable types.
    # The CSV stores dates without a year, such as "Oct 31".
    # We append 2024 before converting them to pandas dates.
    #
    # errors="coerce" converts invalid values to missing values
    # rather than stopping the program immediately.
    df["end_date"] = pd.to_datetime(
        df["end_date"].str.strip() + " 2024",
        format="%b %d %Y",
        errors="coerce"
    )

    df["harris_pct"] = pd.to_numeric(
        df["harris_pct"], errors="coerce"
    )

    df["trump_pct"] = pd.to_numeric(
        df["trump_pct"], errors="coerce"
    )

    # STEP 5: Restrict the polling data to the study period.
    # July 22 is our cutoff for the Harris-era analysis.
    # November 4 is the day before the actual election.
    before = len(df)

    df = df[
        df["end_date"].between(START_DATE, END_DATE)
    ].copy()

    record_step("Keep selected study dates", before, len(df))

    # STEP 6: Remove polls with missing essential information.
    # A poll must have a valid date and both candidate
    # percentages to calculate a meaningful polling margin.
    before = len(df)

    df = df.dropna(
        subset=["end_date", "harris_pct", "trump_pct"]
    ).copy()

    record_step("Remove missing values", before, len(df))

    # STEP 7: Check whether polling percentages are reasonable.
    # Each percentage must be between 0 and 100.
    # The two candidates' combined share cannot exceed 100%.
    before = len(df)

    valid_percentages = (
        df["harris_pct"].between(0, 100)
        & df["trump_pct"].between(0, 100)
        & ((df["harris_pct"] + df["trump_pct"]) <= 100)
    )

    df = df[valid_percentages].copy()

    record_step("Remove invalid percentages", before, len(df))

    # STEP 8: Calculate each poll's candidate margin.
    # Positive margin = estimate favors Harris.
    # Negative margin = estimate favors Trump.
    df["poll_margin"] = df["harris_pct"] - df["trump_pct"]

    # Keep only the columns used by our analysis.
    # Sort by state and date to organize the records.
    df = (
        df[
            [
                "state",
                "end_date",
                "pollster",
                "harris_pct",
                "trump_pct",
                "poll_margin"
            ]
        ]
        .sort_values(["state", "end_date"])
        .reset_index(drop=True)
    )

    # STEP 9: Calculate the total rows removed.
    # This includes intentional exclusions and invalid records.
    total_removed = original_count - len(df)

    # Convert the cleaning report list into a DataFrame
    # so it can be printed or displayed in Streamlit.
    report_df = pd.DataFrame(cleaning_report)

    # Print a warning if no usable polls remain.
    # This helps detect unexpected data problems.
    if df.empty:
        print("Warning: No valid polling records remain.")

    # Return both objects when a report is requested.
    # Otherwise, return only the cleaned polling DataFrame
    # to remain compatible with the existing application.
    if return_report:
        return df, report_df

    return df


def load_results(path=DATA_DIR / "2024presgeresults.xlsx"):
    """
    Load official 2024 presidential election results.

    Selects the seven swing states and calculates the
    actual Harris-Trump voting margin using total votes
    for all presidential candidates as the denominator.

    Returns:
        A pandas DataFrame containing each state's
        official vote totals and actual margin.
    """

    # Read the relevant worksheet from the FEC Excel file.
    raw = pd.read_excel(
        path,
        sheet_name="OFFICIAL 2024 PRES GE RESULTS"
    )

    # Check for the columns required in our calculations.
    needed = {"STATE", "HARRIS", "TRUMP", "TOTAL VOTES"}

    if not needed.issubset(raw.columns):
        raise ValueError(
            f"FEC workbook missing columns: {needed - set(raw.columns)}"
        )

    # Select only the seven states using their abbreviations.
    df = raw[raw["STATE"].isin(STATE_CODES)].copy()

    # Convert state abbreviations to full names so they
    # match the polling dataset when we merge them later.
    df["state"] = df["STATE"].map(STATE_CODES)

    # Convert vote totals to numeric values.
    # Non-numeric or invalid values become NaN.
    for col in ["HARRIS", "TRUMP", "TOTAL VOTES"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Make sure we found exactly seven state records
    # and none of the required vote totals are missing.
    # Otherwise, stop rather than producing incomplete results.
    if (
        len(df) != len(STATES)
        or df[["HARRIS", "TRUMP", "TOTAL VOTES"]].isna().any().any()
    ):
        raise ValueError(
            "Expected complete FEC vote totals for all seven states"
        )

    # Total votes must be positive because they serve
    # as the denominator when calculating vote shares.
    if (df["TOTAL VOTES"] <= 0).any():
        raise ValueError(
            "Total presidential votes must be positive"
        )

    # Calculate the official election margin in percentage points.
    # We divide by ALL presidential votes, including votes
    # for third-party candidates, rather than only Harris
    # and Trump votes.
    df["actual_margin"] = (
        (df["HARRIS"] - df["TRUMP"])
        / df["TOTAL VOTES"]
        * 100
    )

    # Keep only the columns required for later analysis.
    # Rename them to match our consistent naming convention.
    # Sort alphabetically by state and reset the index.
    return (
        df[
            [
                "state",
                "HARRIS",
                "TRUMP",
                "TOTAL VOTES",
                "actual_margin",
            ]
        ]
        .rename(columns={
            "HARRIS": "harris_votes",
            "TRUMP": "trump_votes",
            "TOTAL VOTES": "total_votes",
        })
        .sort_values("state")
        .reset_index(drop=True)
    )
