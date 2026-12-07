"""Run with: python -m pytest -q"""
import pandas as pd
import pytest
from data_loader import load_polls, load_results, STATES
from analysis import (
    polling_snapshot,
    error_over_time,
    compare_polling_windows,
    compare_early_late
)


def test_input_files_and_seven_states():
    polls = load_polls()
    results = load_results()
    assert set(polls["state"]) == set(STATES)
    assert set(results["state"]) == set(STATES)
    assert not polls["pollster"].str.contains("Election 2024").any()
    assert polls["end_date"].max() <= pd.Timestamp("2024-11-04")


def test_margin_and_error_math():
    polls = pd.DataFrame({"state": ["Arizona", "Arizona"],
                          "end_date": [pd.Timestamp("2024-11-01")] * 2,
                          "poll_margin": [2.0, -2.0]})
    results = pd.DataFrame({"state": ["Arizona"], "actual_margin": [-3.0]})
    result = polling_snapshot(polls, results, as_of="2024-11-04")
    assert result.iloc[0]["poll_margin"] == 0
    assert result.iloc[0]["signed_error"] == 3
    assert result.iloc[0]["absolute_error"] == 3


def test_time_series_has_one_day_per_date():
    data = error_over_time(load_polls(), load_results())
    assert data["date"].is_unique
    assert len(data) == 106


def test_invalid_polling_window():
    """
    Test that polling_snapshot rejects invalid window lengths.

    This ensures that zero, negative, and non-integer values
    cannot be used to calculate polling averages.
    """

    # Load the cleaned polling data and official election results.
    polls = load_polls()
    results = load_results()

    # Test several invalid window values.
    # pytest.raises() checks whether the expected error occurs.
    for invalid_window in [-5, 0, 2.5, "14", True]:

        # The test passes if polling_snapshot raises a ValueError.
        with pytest.raises(ValueError):
            polling_snapshot(
                polls,
                results,
                window_days=invalid_window
            )


def test_compare_polling_windows():
    """
    Test whether the sensitivity analysis correctly compares
    the 7-, 14-, and 21-day polling windows.
    """

    # Load the cleaned polling data and actual election results.
    polls = load_polls()
    results = load_results()

    # Run the sensitivity analysis.
    comparison = compare_polling_windows(polls, results)

    # Check that the function returns exactly three rows,
    # representing the three polling windows.
    assert len(comparison) == 3

    # Verify that the correct window lengths are included.
    assert comparison["Window (Days)"].tolist() == [7, 14, 21]

    # Absolute polling errors cannot be negative.
    assert (comparison["Mean Absolute Error"] >= 0).all()

    # The final election comparison should include all seven states.
    assert (comparison["States Covered"] == 7).all()

    # Longer windows should include at least as many polls
    # because they cover all dates from the shorter windows.
    assert comparison["Polls Used"].is_monotonic_increasing


def test_compare_early_late():
    """
    Test whether the early-versus-late comparison
    produces valid results for both campaign periods.
    """

    # Load the cleaned polling data and official election results.
    polls = load_polls()
    results = load_results()

    # Calculate early and late campaign polling accuracy.
    comparison = compare_early_late(polls, results)

    # Verify that the function returns two rows.
    assert len(comparison) == 2

    # Confirm that both expected periods are included.
    assert comparison["Period"].tolist() == [
        "Early Campaign",
        "Late Campaign"
    ]

    # Both periods should contain at least one usable date.
    assert (comparison["Days Analyzed"] > 0).all()

    # There cannot be more than 17 days in either period
    # because each defined period spans 17 calendar days.
    assert (comparison["Days Analyzed"] <= 17).all()

    # Absolute polling errors must be nonnegative.
    assert (comparison["Mean Absolute Error"] >= 0).all()

    # Verify the expected number of qualifying dates
    # using our current dataset and 14-day window.
    assert comparison["Days Analyzed"].tolist() == [14, 17]
