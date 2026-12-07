"""
Demonstration: Early vs. Late Campaign Polling Accuracy

This script compares how close polling estimates were to the
actual 2024 election results during two campaign periods:

Early campaign: August 15–31, 2024
Late campaign: October 19–November 4, 2024

Unlike test_analysis.py, this script displays the calculated
results rather than automatically checking them with assertions.
"""

# Import the functions needed to load and analyze our data.
from data_loader import load_polls, load_results
from analysis import compare_early_late


def main():
    """
    Run the early-versus-late comparison and print the results.
    """

    # Load the cleaned polling data and official election results.
    polls = load_polls()
    results = load_results()

    # Run the comparison using our default 14-day polling window.
    comparison = compare_early_late(polls, results)

    # Print a heading to organize the terminal output.
    print("\nEARLY VS. LATE CAMPAIGN POLLING ACCURACY")
    print("-" * 85)

    # Display the comparison table.
    # Round numerical values to two decimal places.
    # index=False hides the pandas row index.
    print(comparison.round(2).to_string(index=False))

    # Extract the average absolute error for the early campaign.
    early_error = comparison.loc[
        comparison["Period"] == "Early Campaign",
        "Mean Absolute Error"
    ].iloc[0]

    # Extract the average absolute error for the late campaign.
    late_error = comparison.loc[
        comparison["Period"] == "Late Campaign",
        "Mean Absolute Error"
    ].iloc[0]

    # Calculate how much average polling error changed.
    # A negative value means errors became smaller.
    # A positive value means errors became larger.
    change = late_error - early_error

    # Print the change in percentage points.
    # The + sign in the format displays positive or negative signs.
    print(f"\nChange in average error: {change:+.2f} percentage points")

    # Interpret the change based on its direction.
    if change < 0:
        print(
            "Polling estimates were closer to the final results "
            "late in the campaign."
        )

    elif change > 0:
        print(
            "Polling estimates were farther from the final results "
            "late in the campaign."
        )

    else:
        print(
            "Average polling error was unchanged between the two periods."
        )


# Only run the demonstration when this file is executed directly.
if __name__ == "__main__":
    main()
