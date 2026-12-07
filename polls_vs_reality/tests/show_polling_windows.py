"""
Demonstration: Polling Window Sensitivity Analysis

This script compares the accuracy of the final polling
estimates using 7-, 14-, and 21-day lookback windows.

Unlike test_analysis.py, this script displays the results
rather than checking them with assertions.
"""

# Import functions from the main project folder.
# Import the data-loading functions and comparison function.
from data_loader import load_polls, load_results
from analysis import compare_polling_windows


def main():
    """Run and display the polling-window comparison."""

    # Load the cleaned historical polls and election results.
    polls = load_polls()
    results = load_results()

    # Calculate the results for the three polling windows.
    comparison = compare_polling_windows(polls, results)

    # Print a heading to make the output easier to read.
    print("\nPOLLING WINDOW SENSITIVITY ANALYSIS")
    print("-" * 85)

    # Display the comparison table with numbers rounded
    # to two decimal places for readability.
    print(comparison.round(2).to_string(index=False))

    # Explain the purpose of the comparison.
    print(
        "\nThis comparison shows how the final polling errors "
        "change when the polling lookback window changes."
    )


# Run this demonstration only when the file is
# executed directly, not when imported by another file.
if __name__ == "__main__":
    main()
