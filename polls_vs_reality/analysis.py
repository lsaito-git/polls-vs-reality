"""
Analysis Module for the Polls vs. Reality project.

This file contains the calculations used to compare
historical presidential election polls with actual results.

The functions support three main analyses:

A. Polling Accuracy:
   How close were polling estimates to actual election results?

B. Directional Error:
   Were polling estimates more favorable to Harris or Trump
   compared with the eventual election results?

C. Accuracy Over Time:
   Did polling estimates become closer to the actual results
   as Election Day approached?

All calculations use pandas DataFrames prepared by data_loader.py.
"""

import pandas as pd

# Import the list of seven states and our study dates.
# Using the same constants as data_loader.py ensures
# that our analysis covers the same states and time period.
from data_loader import STATES, START_DATE, END_DATE


def polling_snapshot(polls, results, as_of=END_DATE, window_days=14):
    """
    Calculate polling averages and errors for each state
    at a particular point in time.

    Parameters:
        polls: Cleaned polling DataFrame from data_loader.py.
        results: Official election results DataFrame.
        as_of: The final date included in the calculation.
        window_days: Number of days of polling data to include.

    Returns:
        A DataFrame with each state's average polling margin,
        number of polls, actual margin, signed error,
        and absolute error.

    Each poll receives equal weight in the average.
    """
    # Validate that the polling window is a positive whole number.
    # A zero or negative value would create an invalid date range.
    # Decimal values, strings, and booleans are also rejected.
    #
    # This prevents the function from producing misleading
    # results when the user provides an incorrect input.
    if (
        not isinstance(window_days, int)
        or isinstance(window_days, bool)
        or window_days <= 0
    ):
        raise ValueError(
            "window_days must be a positive whole number."
        )

    # Convert the selected date into a pandas Timestamp.
    # This allows us to compare dates consistently.
    as_of = pd.Timestamp(as_of)

    # Calculate the start of the polling window.
    # We subtract window_days - 1 because both the
    # beginning and ending dates are included.
    #
    # Example: For a 14-day window ending November 4,
    # the first included day is October 22.
    beginning = as_of - pd.Timedelta(days=window_days - 1)

    # Select only polls whose ending dates fall
    # within the specified polling window.
    #
    # .between() includes both the start and end dates.
    # .copy() creates a separate DataFrame for analysis.
    recent = polls[
        polls["end_date"].between(beginning, as_of)
    ].copy()

    # Group the selected polls by state.
    #
    # For each state, calculate:
    # 1. Mean polling margin (average Harris minus Trump margin)
    # 2. Number of poll records included in the average
    #
    # Each poll is equally weighted, regardless of sample size,
    # pollster, or how many days before the selected date it ended.
    #
    # as_index=False keeps "state" as a regular DataFrame column.
    means = recent.groupby("state", as_index=False).agg(
        poll_margin=("poll_margin", "mean"),
        poll_count=("poll_margin", "size")
    )

    # Merge the polling averages with the actual election results.
    #
    # The "state" column connects the two datasets.
    #
    # how="left" keeps every state from the election results,
    # even if there are no eligible polls for that state.
    #
    # If a state has no polls, its polling margin will be NaN.
    merged = results.merge(
        means,
        on="state",
        how="left"
    )

    # Calculate signed polling error in percentage points.
    #
    # Positive error:
    # Polling was more favorable to Harris than the actual result.
    #
    # Negative error:
    # Polling was more favorable to Trump than the actual result.
    #
    # Zero:
    # The polling margin exactly matched the actual margin.
    merged["signed_error"] = (
        merged["poll_margin"] - merged["actual_margin"]
    )

    # Calculate absolute polling error.
    #
    # .abs() removes the negative sign, if present.
    # This measures how far the poll was from the actual result,
    # regardless of which candidate the error favored.
    merged["absolute_error"] = merged["signed_error"].abs()

    # Sort states alphabetically and reset the row index.
    # Return the completed comparison DataFrame.
    return (
        merged
        .sort_values("state")
        .reset_index(drop=True)
    )


def error_over_time(polls, results, window_days=14):
    """
    Calculate polling accuracy for each day of the study period.

    For every date, this function calculates the average
    absolute and signed errors across states with eligible polls.

    Returns:
        A DataFrame containing the date, mean absolute error,
        mean signed error, number of states covered,
        and number of polls used.
    """

    # Create an empty list to store the daily results.
    # Each loop will add one dictionary representing one day.
    output = []

    # Generate every calendar date from the start to end
    # of our study period, including both endpoints.
    #
    # freq="D" means the dates increase one day at a time.
    for day in pd.date_range(START_DATE, END_DATE, freq="D"):

        # Calculate the polling averages and errors as of this day.
        # The same polling_snapshot() function is reused,
        # keeping the calculations consistent with Analyses A and B.
        snap = polling_snapshot(
            polls,
            results,
            as_of=day,
            window_days=window_days
        )

        # Remove states that have no polling estimate for this day.
        #
        # Missing polling data should NOT be treated as zero error.
        # A state without a poll does not mean its polls were accurate.
        available = snap.dropna(subset=["poll_margin"])

        # Save the daily summary statistics in a dictionary.
        output.append({
            "date": day,

            # Average absolute polling error across available states.
            # Lower values mean polling averages were closer
            # to the eventual election results.
            "mean_absolute_error": available[
                "absolute_error"
            ].mean(),

            # Average signed error across available states.
            # This indicates the overall direction of polling errors.
            "mean_signed_error": available[
                "signed_error"
            ].mean(),

            # Count how many states have usable polling estimates.
            # This is important because some dates may have
            # incomplete polling coverage.
            "states_covered": len(available),

            # Count the total polls contributing to the daily result.
            # Convert the sum to an integer for a clean output.
            "polls_used": int(available["poll_count"].sum()),
        })

    # Convert the list of daily dictionaries into a DataFrame.
    # Each row represents one date in our study period.
    return pd.DataFrame(output)


def state_error_over_time(polls, results, state, window_days=14):
    """
    Calculate polling margins and errors over time
    for one selected swing state.

    Parameters:
        polls: Cleaned polling DataFrame.
        results: Official election results DataFrame.
        state: Name of the state to analyze.
        window_days: Number of days included in each polling average.

    Returns:
        A DataFrame containing daily polling margins,
        actual margins, absolute errors, and poll counts.
    """

    # Verify that the requested state is part of our study.
    # Raise a clear error if an invalid state name is given.
    if state not in STATES:
        raise ValueError(f"Unknown state: {state}")

    # Create an empty list to store daily results.
    output = []

    # Loop through every date in the study period.
    for day in pd.date_range(START_DATE, END_DATE, freq="D"):

        # Calculate the polling snapshot for this date.
        # This includes all seven states before we select one.
        snap = polling_snapshot(
            polls,
            results,
            as_of=day,
            window_days=window_days
        )

        # Find the row corresponding to the selected state.
        #
        # .loc filters the DataFrame by state name.
        # .iloc[0] extracts the first matching row.
        #
        # There should be one row for each state because
        # load_results() provides one official result per state.
        row = snap.loc[
            snap["state"] == state
        ].iloc[0]

        # Store the selected state's values for this date.
        output.append({
            "date": day,

            # Average polling margin during the lookback window.
            "poll_margin": row["poll_margin"],

            # Actual election margin, used as our reference.
            # This stays constant across all dates.
            "actual_margin": row["actual_margin"],

            # Absolute difference between the polling margin
            # and the actual election margin.
            "absolute_error": row["absolute_error"],

            # Number of eligible polls in this window.
            # This can be missing if no polls were available.
            "poll_count": row["poll_count"],
        })

    # Convert daily observations into a DataFrame.
    return pd.DataFrame(output)


def compare_polling_windows(polls, results, as_of=END_DATE):
    """
    Compare polling accuracy using 7-, 14-, and 21-day windows.

    This function performs a sensitivity analysis to see
    whether our choice of polling window changes the results.

    Returns:
        A DataFrame with the mean absolute error,
        mean signed error, number of polls, and
        number of states covered for each window.
    """

    # Define the three polling windows we want to compare.
    windows = [7, 14, 21]

    # Create an empty list to store each window's results.
    comparison = []

    # Repeat the analysis for each polling window.
    for days in windows:

        # Calculate the polling averages and errors for
        # the selected window as of the same ending date.
        snapshot = polling_snapshot(
            polls,
            results,
            as_of=as_of,
            window_days=days
        )

        # Remove states that have no polling estimates.
        # Missing data should not count as zero polling error.
        available = snapshot.dropna(subset=["poll_margin"])

        # Calculate summary statistics for this window.
        # Each state contributes equally to the mean errors.
        comparison.append({
            "Window (Days)": days,

            # Average size of the polling errors.
            "Mean Absolute Error": available[
                "absolute_error"
            ].mean(),

            # Average direction of the polling errors.
            "Mean Signed Error": available[
                "signed_error"
            ].mean(),

            # Total number of individual poll records.
            "Polls Used": int(available["poll_count"].sum()),

            # Number of states included in the comparison.
            "States Covered": len(available)
        })

    # Convert the results into a pandas DataFrame.
    # Each row represents one polling-window assumption.
    return pd.DataFrame(comparison)


def compare_early_late(polls, results, window_days=14):
    """
    Compare polling accuracy between the early and late
    stages of the 2024 presidential election campaign.

    Early period: August 15–31, 2024
    Late period: October 19–November 4, 2024

    Both periods contain 17 calendar days.

    Only dates with polling estimates for all seven
    swing states are included in the comparison.

    Returns:
        A DataFrame showing the mean absolute error,
        mean signed error, and number of dates analyzed
        for each campaign period.
    """

    # Define the early and late campaign periods.
    # These periods have equal lengths for comparison.
    periods = {
        "Early Campaign": ("2024-08-15", "2024-08-31"),
        "Late Campaign": ("2024-10-19", "2024-11-04")
    }

    # Calculate daily polling errors using the existing
    # error_over_time() function.
    # This keeps our methodology consistent with Analysis C.
    daily_errors = error_over_time(
        polls,
        results,
        window_days=window_days
    )

    # Include only dates where all seven states have
    # usable polling estimates.
    #
    # This ensures the early and late comparisons
    # are based on the same group of states.
    daily_errors = daily_errors[
        daily_errors["states_covered"] == len(STATES)
    ].copy()

    # Store the summary statistics for each campaign period.
    comparison = []

    for period_name, (start_date, end_date) in periods.items():

        # Select daily observations within the period.
        period_data = daily_errors[
            daily_errors["date"].between(start_date, end_date)
        ].copy()

        # If no complete observations are available,
        # stop rather than return misleading results.
        if period_data.empty:
            raise ValueError(
                f"No complete seven-state data for {period_name}."
            )

        # Calculate the average error across the dates
        # included in the selected campaign period.
        comparison.append({
            "Period": period_name,

            # Number of daily observations used.
            "Days Analyzed": len(period_data),

            # Average absolute error across these dates.
            "Mean Absolute Error": period_data[
                "mean_absolute_error"
            ].mean(),

            # Average signed error across these dates.
            "Mean Signed Error": period_data[
                "mean_signed_error"
            ].mean()
        })

    # Convert the summary list into a DataFrame.
    return pd.DataFrame(comparison)
