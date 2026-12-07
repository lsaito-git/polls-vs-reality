"""Streamlit app: explore 2024 presidential polling accuracy across seven states."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Import the functions that perform our statistical analyses.
# Keeping these calculations in analysis.py separates the
# business logic from the Streamlit dashboard interface.
from analysis import (
    polling_snapshot,
    error_over_time,
    state_error_over_time,
    compare_polling_windows,
    compare_early_late
)
from data_loader import STATES, END_DATE, load_polls, load_results

st.set_page_config(page_title="Polls vs. Reality", layout="wide")


@st.cache_data
def get_data():
    return load_polls(), load_results()


try:
    polls, results = get_data()
except (OSError, ValueError, KeyError) as exc:
    st.error(f"Could not load or validate the files in the data folder: {exc}")
    st.stop()

st.title("Polls vs. Reality")
st.caption(
    "2024 U.S. presidential election · Seven competitive states · Historical, not predictive")
st.write(
    "Explore how pre-election polling margins compared with certified election results, "
    "whether errors favored one candidate, and how accuracy changed over time."
)

with st.sidebar:
    st.header("Analysis settings")
    window = st.selectbox("Polling lookback window", [7, 14, 21], index=1,
                          format_func=lambda n: f"Last {n} days")
    state = st.selectbox("State to explore", STATES, index=5)
    st.caption(
        "Each poll record receives equal weight. Dates refer to the end of fieldwork.")

snapshot = polling_snapshot(polls, results, as_of=END_DATE, window_days=window)
valid = snapshot.dropna(subset=["poll_margin"])
if valid.empty:
    st.error("No polls in the selected final window.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("States with final polls", f"{len(valid)} / 7")
c2.metric("Final average absolute error",
          f"{valid['absolute_error'].mean():.2f} pp")
c3.metric("Final mean signed error", f"{valid['signed_error'].mean():+.2f} pp")
c4.metric("Polls in final window", f"{int(valid['poll_count'].sum())}")

tab_a, tab_b, tab_c, tab_method = st.tabs([
    "A · Polling accuracy", "B · Error direction", "C · Accuracy over time", "Method & data"
])


# ---------------------------------------------------------
# ANALYSIS A: POLLING VS. ACTUAL ELECTION MARGINS
# ---------------------------------------------------------
with tab_a:
    st.subheader("How close were the final polling estimates?")
    st.caption(
        f"Equal-weight average of polls ending during the final {window} days through Nov. 4, 2024.")

    # Convert the polling and actual margin columns into
    # a format suitable for a grouped bar chart.
    #
    # Each state will have two rows:
    # one for the polling estimate and one for the actual result.
    #
    # This allows Plotly to display two bars side by side.
    long = valid.melt(
        id_vars="state",
        value_vars=["poll_margin", "actual_margin"],
        var_name="series",
        value_name="margin"
    )

    # Replace the Python column names with clearer labels
    # that are easier for dashboard users to understand.
    long["series"] = long["series"].map({
        "poll_margin": "Polling Estimate",
        "actual_margin": "Actual Result"
    })

    # Create two-decimal labels for polling and actual margins.
    long["margin_label"] = long["margin"].apply(
        lambda x: f"{x:+.2f}"
    )

    # Define consistent colors for the two data series.
    # Light blue represents polling estimates.
    # Gray represents the actual election results.
    #
    # These colors distinguish the data sources rather
    # than representing political parties.
    chart_colors = {
        "Polling Estimate": "#69B6F5",
        "Actual Result": "#B7BCC7"
    }

    # Create a grouped bar chart comparing the polling
    # margins with the actual election margins.
    fig = px.bar(
        long,
        x="state",
        y="margin",
        color="series",
        barmode="group",

        # Use our manually selected colors.
        color_discrete_map=chart_colors,

        # Keep polling estimates first in the legend.
        category_orders={
            "series": ["Polling Estimate", "Actual Result"]
        },
        text="margin_label",

        # Improve the labels displayed on the chart.
        labels={
            "state": "State",
            "margin": "Harris - Trump Margin (pp)",
            "series": ""
        }
    )

    # Show the margin value directly on each bar.
    # The + sign indicates a positive margin.
    # Negative values automatically display a minus sign.
    #
    # Labels outside the bars are easier to read,
    # especially when bars are relatively short.
    fig.update_traces(
        texttemplate="%{text}",
        textposition="outside",
        textfont_size=13,
        cliponaxis=False,
        hovertemplate=(
            "Margin: %{y:+.2f} pp"
            "<extra>%{fullData.name}</extra>"
        )
    )

    # Add a horizontal reference line at zero.
    #
    # Above zero: Harris has the larger percentage.
    # Below zero: Trump has the larger percentage.
    fig.add_hline(
        y=0,
        line_color="gray",
        line_width=1
    )

    # Improve the chart layout and legend placement.
    fig.update_layout(
        height=400,

        # Put the legend above the chart to save space.
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            title_text=""
        ),

        # Give the bars and their numerical labels room.
        margin=dict(t=65, b=40, l=40, r=30),

        # Remove unnecessary white borders around bars.
        bargap=0.25
    )

    # Display the updated chart in Streamlit.
    st.plotly_chart(fig, use_container_width=True)

    # Explain how to interpret the positive and negative
    # margins without requiring statistical knowledge.
    st.caption(
        "Positive margins indicate a larger Harris percentage; "
        "negative margins indicate a larger Trump percentage. "
        "Light blue shows the polling estimate, while gray shows "
        "the actual election result. All margins are expressed "
        "in percentage points."
    )

    st.dataframe(valid[["state", "poll_count", "poll_margin", "actual_margin", "absolute_error"]]
                 .rename(columns={"state": "State", "poll_count": "Polls", "poll_margin": "Poll margin (pp)",
                                  "actual_margin": "Actual margin (pp)", "absolute_error": "Abs. error (pp)"})
                 .style.format({"Poll margin (pp)": "{:+.2f}", "Actual margin (pp)": "{:+.2f}",
                                "Abs. error (pp)": "{:.2f}"}), hide_index=True, use_container_width=True)

    # ---------------------------------------------------------
    # ANALYSIS A: AUTOMATIC INTERPRETATION
    # ---------------------------------------------------------

    # Calculate the average absolute polling error
    # across the states with available polling estimates.
    average_error = valid["absolute_error"].mean()

    # Identify the state with the largest polling error.
    # idxmax() returns the index of the largest value.
    largest_error_row = valid.loc[
        valid["absolute_error"].idxmax()
    ]

    # Display an interpretation using calculated results.
    # This text automatically updates if the user changes
    # the polling window in the sidebar.
    st.markdown("#### Key Takeaways")

    st.write(
        f"Across the {len(valid)} states, the final "
        f"{window}-day polling estimates differed from the "
        f"actual election margins by an average of "
        f"**{average_error:.2f} percentage points**."
    )

    st.write(
        f"The largest absolute polling error occurred in "
        f"**{largest_error_row['state']}**, where the polling "
        f"margin differed from the actual result by "
        f"**{largest_error_row['absolute_error']:.2f} "
        f"percentage points**."
    )

# ---------------------------------------------------------
# ANALYSIS B: DIRECTION OF POLLING ERRORS
# ---------------------------------------------------------
with tab_b:
    st.subheader("In which direction were estimates off?")

    st.write(
        "Positive errors mean polling estimates were more favorable "
        "to Harris than the actual election results. Negative errors "
        "mean estimates were more favorable to Trump."
    )

    # Sort states by their signed polling errors.
    # This makes it easier to compare the largest and
    # smallest discrepancies across states.
    sorted_errors = valid.sort_values("signed_error").copy()
    sorted_errors["error_label"] = sorted_errors["signed_error"].apply(
        lambda x: f"{x:+.2f}"
    )

    # Assign a direction label to each state's polling error.
    # These labels determine the colors used in the chart.
    def classify_error(error):
        if error > 0:
            return "More favorable to Harris"
        elif error < 0:
            return "More favorable to Trump"
        else:
            return "No error"

    # Apply the classification function to each state's error.
    sorted_errors["error_direction"] = (
        sorted_errors["signed_error"].apply(classify_error)
    )

    # Define consistent colors for the three possible outcomes.
    # Blue represents positive error, red represents negative
    # error, and gray represents an exact match.
    error_colors = {
        "More favorable to Harris": "#65B5F6",
        "More favorable to Trump": "#E88989",
        "No error": "#B7BCC7"
    }

    # Create a horizontal bar chart showing the signed
    # polling error for each state.
    #
    # A horizontal chart makes state names easier to read.
    # The zero line separates positive and negative errors.
    fig = px.bar(
        sorted_errors,
        x="signed_error",
        y="state",
        orientation="h",
        color="error_direction",
        color_discrete_map=error_colors,

        text="error_label",

        labels={
            "signed_error": "Signed Margin Error (pp)",
            "state": "State",
            "error_direction": "Error Direction"
        }
    )

    # Add the exact error value at the end of each bar.
    # Positive numbers display a + sign.
    # Negative numbers display a - sign.
    fig.update_traces(
        texttemplate="%{text}",
        textposition="outside",
        textfont_size=13,
        cliponaxis=False,
        hovertemplate=(
            "Signed error: %{x:+.2f} pp"
            "<extra>%{fullData.name}</extra>"
        )
    )

    # Add a reference line at zero.
    # This helps viewers distinguish the direction
    # of the error, especially if some values are negative.
    fig.add_vline(
        x=0,
        line_color="gray",
        line_width=1
    )

    # Improve readability and positioning of the chart.
    fig.update_layout(
        height=460,

        # Keep the legend above the chart.
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            title_text=""
        ),

        margin=dict(t=65, b=40, l=30, r=85),

        # Remove unnecessary spacing between bars.
        bargap=0.25
    )

    # Display the chart in Streamlit.
    st.plotly_chart(fig, use_container_width=True)

    # ---------------------------------------------------------
    # ANALYSIS B: AUTOMATIC INTERPRETATION
    # ---------------------------------------------------------

    st.markdown("#### Key Takeaways")

    # Count how many states have positive, negative, or zero errors.
    # This helps determine whether the polling discrepancies
    # followed a consistent direction across the states.
    positive_count = (valid["signed_error"] > 0).sum()
    negative_count = (valid["signed_error"] < 0).sum()
    zero_count = (valid["signed_error"] == 0).sum()

    # Calculate the average signed polling error across all states.
    # Positive: estimates were more favorable to Harris.
    # Negative: estimates were more favorable to Trump.
    mean_signed_error = valid["signed_error"].mean()

    # Check whether every state had an error in the same direction.
    # If all errors were positive or negative, highlight that
    # pattern as the main finding instead of only listing counts.
    if positive_count == len(valid):
        st.write(
            f"**All {len(valid)} states showed polling errors "
            "in the same direction:** estimates were more "
            "favorable to Harris than the actual election results."
        )

    elif negative_count == len(valid):
        st.write(
            f"**All {len(valid)} states showed polling errors "
            "in the same direction:** estimates were more "
            "favorable to Trump than the actual election results."
        )

    else:
        # If the errors are mixed, show how many states
        # had positive, negative, or zero errors.
        st.write(
            f"Of the {len(valid)} states analyzed, "
            f"**{positive_count} had positive errors**, "
            f"**{negative_count} had negative errors**, "
            f"and **{zero_count} had no error**."
        )

    # Display the average signed error across the states.
    # The + sign appears automatically for positive values.
    st.write(
        f"The mean signed polling error was "
        f"**{mean_signed_error:+.2f} percentage points**."
    )

    # Explain how signed error is calculated.
    # This makes the analysis easier for viewers to understand.
    st.caption(
        "Signed error = polling margin minus actual election margin. "
        "These results describe discrepancies in historical polling "
        "estimates, not endorsements or predictions."
    )


# ---------------------------------------------------------
# ANALYSIS C: POLLING ACCURACY OVER TIME
# ---------------------------------------------------------
with tab_c:
    st.subheader(
        "Did polling estimates get closer as Election Day approached?"
    )

    st.write(
        "This analysis tracks how closely polling estimates "
        "matched the eventual election results throughout "
        "the 2024 presidential campaign."
    )

    # Calculate the average polling errors for every day.
    # The lookback window is selected in the sidebar.
    daily = error_over_time(
        polls,
        results,
        window_days=window
    )

    # ---------------------------------------------------------
    # CHART 1: SEVEN-STATE AVERAGE POLLING ERROR
    # ---------------------------------------------------------

    st.markdown("#### Seven-State Average Polling Error")

    st.caption(
        "Lower values indicate polling estimates were "
        "closer to the eventual election results."
    )

    # Make a copy of the daily results for plotting.
    # We require estimates from all seven states so that
    # the average represents the same states over time.
    chart_daily = daily.copy()

    # If a date does not have all seven states represented,
    # mark its error as missing rather than treating it as zero.
    #
    # Keeping these dates in the DataFrame allows Plotly
    # to display gaps instead of joining unrelated periods.
    chart_daily.loc[
        chart_daily["states_covered"] != len(STATES),
        "mean_absolute_error"
    ] = float("nan")

    # Check whether any dates have complete state coverage.
    if chart_daily["mean_absolute_error"].notna().any():

        # Create a line chart showing average absolute error.
        fig = px.line(
            chart_daily,
            x="date",
            y="mean_absolute_error",

            labels={
                "date": "Date",
                "mean_absolute_error": "Average Absolute Error (pp)"
            }
        )

        # Use a consistent light-blue line.
        # connectgaps=False prevents missing observations
        # from being treated as continuous data.
        fig.update_traces(
            line=dict(
                color="#69B6F5",
                width=3
            ),
            connectgaps=False
        )

        # Improve the chart's horizontal date axis.
        fig.update_xaxes(
            tickformat="%b %d",
            title_text="Date"
        )

        # Make the vertical axis more intuitive.
        # Absolute polling errors cannot be negative.
        fig.update_yaxes(
            title_text="Average Absolute Error (pp)",
            rangemode="tozero",
            gridcolor="rgba(255,255,255,0.10)"
        )

        # Adjust chart spacing for classroom presentation.
        fig.update_layout(
            height=420,
            margin=dict(t=30, b=40, l=40, r=30),
            showlegend=False,
            hovermode="x unified"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.caption(
            f"Each point uses a {window}-day rolling polling "
            "average. Only dates with recent polling estimates "
            "from all seven states are displayed. "
            "Missing coverage appears as a gap, not zero error."
        )

    else:
        st.warning(
            "No dates have complete seven-state polling coverage "
            "for the selected window."
        )

    # ---------------------------------------------------------
    # CHART 2: INDIVIDUAL STATE POLLING MARGINS
    # ---------------------------------------------------------

    st.divider()

    st.markdown(f"#### State Focus: {state}")

    st.write(
        f"Compare how polling estimates for {state} changed "
        "throughout the campaign against its eventual "
        "election margin."
    )

    # Calculate the daily polling margin for the state
    # selected in the sidebar.
    state_daily = state_error_over_time(
        polls,
        results,
        state,
        window_days=window
    )

    # Create a figure with two separate lines.
    fig_state = go.Figure()

    # Line 1: Historical polling estimates.
    # Use light blue as in Analysis A.
    fig_state.add_trace(
        go.Scatter(
            x=state_daily["date"],
            y=state_daily["poll_margin"],
            name="Polling Estimate",
            mode="lines",
            line=dict(
                color="#69B6F5",
                width=3
            ),
            connectgaps=False
        )
    )

    # Line 2: The actual election margin.
    # Use a gray dashed line to distinguish it
    # from the historical polling estimates.
    #
    # The actual margin is constant across dates
    # because it represents the final election result.
    fig_state.add_trace(
        go.Scatter(
            x=state_daily["date"],
            y=state_daily["actual_margin"],
            name="Actual Election Margin",
            mode="lines",
            line=dict(
                color="#B7BCC7",
                width=2,
                dash="dash"
            )
        )
    )

    # Add a horizontal zero reference line.
    # Positive margins favor Harris; negative margins favor Trump.
    fig_state.add_hline(
        y=0,
        line_color="gray",
        line_width=1
    )

    # Improve axis labels, date formatting, and the legend.
    fig_state.update_layout(
        height=420,

        xaxis=dict(
            title="Date",
            tickformat="%b %d"
        ),

        yaxis=dict(
            title="Harris - Trump Margin (pp)",
            gridcolor="rgba(255,255,255,0.10)"
        ),

        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        ),

        margin=dict(t=65, b=40, l=40, r=30),

        hovermode="x unified"
    )

    # Display the state-specific chart.
    st.plotly_chart(fig_state, use_container_width=True)

    # Explain the meaning of the two lines.
    st.caption(
        "The light-blue line shows historical polling estimates. "
        "The gray dashed line shows the eventual election margin "
        "as a retrospective benchmark. That outcome was not "
        "known during the campaign."
    )

    # ---------------------------------------------------------
    # EARLY VS. LATE CAMPAIGN COMPARISON
    # ---------------------------------------------------------

    # Add a divider to visually separate the existing charts
    # from our new numerical comparison.
    st.divider()

    st.subheader("Early vs. Late Campaign Accuracy")

    st.write(
        "Were polling estimates closer to the eventual election "
        "results during the final weeks of the campaign?"
    )

    # Run our early-versus-late comparison function.
    # The selected window comes from the sidebar, meaning
    # the comparison updates when the user changes it.
    early_late = compare_early_late(
        polls,
        results,
        window_days=14
    )

    # Extract the average absolute error for each period.
    # .loc filters the table by campaign period.
    # .iloc[0] retrieves the first matching value.
    early_error = early_late.loc[
        early_late["Period"] == "Early Campaign",
        "Mean Absolute Error"
    ].iloc[0]

    late_error = early_late.loc[
        early_late["Period"] == "Late Campaign",
        "Mean Absolute Error"
    ].iloc[0]

    # Calculate the difference in average polling error.
    # A negative value means the late period had lower error.
    change = late_error - early_error

    # Display the results using three Streamlit metric cards.
    # st.columns(3) arranges the cards horizontally.
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Early Campaign Error",
            f"{early_error:.2f} pp"
        )

    with col2:
        st.metric(
            "Late Campaign Error",
            f"{late_error:.2f} pp"
        )

    with col3:
        st.metric(
            "Change in Error",
            f"{change:+.2f} pp",
            delta=f"{change:+.2f} pp",
            delta_color="inverse"
        )

    # Display the detailed comparison table.
    # Rounding makes the results easier to read.
    st.dataframe(
        early_late.round(2),
        hide_index=True,
        use_container_width=True
    )

    # ---------------------------------------------------------
    # ANALYSIS C: EARLY VS. LATE INTERPRETATION
    # ---------------------------------------------------------
    st.markdown("#### Key Takeaway")

    # Determine whether polling estimates became closer to
    # or farther from the eventual results between the
    # early and late campaign periods.
    #
    # A negative change means average absolute error decreased.
    # A positive change means average absolute error increased.
    if change < 0:
        st.write(
            f"Polling estimates were, on average, "
            f"**{abs(change):.2f} percentage points closer** "
            "to the eventual election results during the "
            "late campaign period."
        )

    elif change > 0:
        st.write(
            f"Polling estimates were, on average, "
            f"**{change:.2f} percentage points farther** "
            "from the eventual election results during "
            "the late campaign period."
        )

    else:
        st.write(
            "Average absolute polling error was unchanged "
            "between the early and late campaign periods."
        )

    # Explain the comparison periods and the limitations
    # of interpreting changes in polling error over time.
    st.caption(
        "Early period: August 15–31, 2024 (14 qualifying days). "
        "Late period: October 19–November 4, 2024 (17 qualifying days). "
        "Both use 14-day polling windows and require estimates "
        "from all seven states. Daily errors may fluctuate, and "
        "closeness to the eventual election result does not "
        "necessarily indicate improved polling methodology."
    )


with tab_method:

    # ---------------------------------------------------------
    # METHOD & DATA: PROJECT METHODOLOGY
    # ---------------------------------------------------------

    st.subheader("Methodology & Data Sources")

    st.write(
        "This section explains where our data came from, "
        "how polling errors were calculated, and the "
        "assumptions and limitations of our analysis."
    )

    # ---------------------------------------------------------
    # SECTION 1: DATA SOURCES
    # ---------------------------------------------------------

    st.markdown("#### 1. Data Sources")

    # Explain the two original datasets used by the project.
    # Providing source information allows users to verify
    # the data and understand where the numbers originate.
    st.markdown("""
    **Historical polling data**

    - Source: [Electoral-Vote.com](https://www.electoral-vote.com/evp2024/Info/data.html)
    - File: `pres_polls.csv`
    - Contains polling dates, states, candidate percentages,
      and pollster information.
    - Our study includes seven competitive states and
      polls ending July 22–November 4, 2024.

    **Official election results**

    - Source: [Federal Election Commission](https://www.fec.gov/introduction-campaign-finance/election-results-and-voting-information/)
    - File: `2024presgeresults.xlsx`
    - Contains official vote totals for presidential candidates.
    - We use the results to calculate the actual election
      margin in each of the seven states.
    """)

    # ---------------------------------------------------------
    # SECTION 2: ANALYTICAL METHODOLOGY
    # ---------------------------------------------------------

    st.divider()
    st.markdown("#### 2. How We Calculate Polling Accuracy")

    st.write(
        "Our analysis compares the estimated margin between "
        "Harris and Trump with the actual election margin. "
        "All margins and errors are expressed in percentage points."
    )

    # Display the key formulas in a compact format.
    # These are the same calculations used in analysis.py.
    st.markdown("""
    **Polling Margin**

    Harris polling percentage − Trump polling percentage

    **Actual Election Margin**

    (Harris votes − Trump votes) / Total presidential votes × 100

    **Signed Polling Error**

    Polling margin − Actual election margin

    **Absolute Polling Error**

    Absolute value of signed polling error
    """)

    # Explain the interpretation of signed errors.
    st.caption(
        "A positive signed error means the polling estimate "
        "was more favorable to Harris than the actual result. "
        "A negative signed error means it was more favorable "
        "to Trump."
    )

    st.markdown("**Polling Average Method**")

    st.write(
        "For each state, we calculate a simple average of polls "
        "ending within a selected lookback window. Every poll "
        "record receives equal weight, regardless of sample size "
        "or pollster. Our default window is 14 days."
    )

    st.write(
        "For the seven-state summary, each state's polling error "
        "receives equal weight. Analysis C only displays "
        "seven-state averages on dates when all seven states "
        "have qualifying polling estimates."
    )

    # ---------------------------------------------------------
    # SECTION 3: DATA QUALITY REPORT
    # ---------------------------------------------------------
    st.divider()

    # Show how the original polling data was cleaned.
    # This provides transparency about excluded observations
    # and allows users to evaluate our data preparation process.
    st.markdown("#### 3. Data Quality Report")

    # Request both the cleaned polls and cleaning summary.
    cleaned_polls, quality_report = load_polls(return_report=True)

    # Display the cleaning steps in an interactive table.
    st.dataframe(quality_report, hide_index=True)

    # Summarize the original and final number of records.
    original_rows = quality_report.iloc[0]["Rows Before"]
    final_rows = len(cleaned_polls)

    st.write(
        f"Of the {original_rows} original polling records, "
        f"{final_rows} were retained for our analysis."
    )

    st.caption(
        "Most exclusions reflect our selected states and study dates, "
        "not errors in the original source data."
    )

    # ---------------------------------------------------------
    # SECTION 4: POLLING WINDOW SENSITIVITY ANALYSIS
    # ---------------------------------------------------------
    st.divider()
    st.markdown("#### 4. Polling Window Sensitivity Analysis")
    st.write(
        "Our baseline analysis uses polls from the final 14 days. "
        "However, changing the number of days included could "
        "change the polling estimates and their accuracy. "
        "This comparison tests whether our findings depend "
        "heavily on that assumption."
    )

    # Calculate polling errors using 7-, 14-, and 21-day windows.
    # All three windows end on November 4, 2024.
    window_comparison = compare_polling_windows(
        polls,
        results
    )

    # Display the comparison in a Streamlit table.
    # Highlight the 14-day window because it is our baseline.
    st.dataframe(
        window_comparison.style
        .format({
            "Mean Absolute Error": "{:.2f}",
            "Mean Signed Error": "{:+.2f}"
        })
        .apply(
            lambda row: [
                "font-weight: bold"
                if row["Window (Days)"] == 14 else ""
                for _ in row
            ],
            axis=1
        ),
        hide_index=True,
        use_container_width=True
    )

    # Find the largest and smallest mean absolute errors
    # across the three polling windows.
    highest_error = window_comparison[
        "Mean Absolute Error"
    ].max()

    lowest_error = window_comparison[
        "Mean Absolute Error"
    ].min()

    # The difference tells us how much the final error
    # estimate changes when the window length changes.
    error_range = highest_error - lowest_error

    # Automatically interpret the sensitivity results.
    st.write(
        f"Across the three polling windows, average absolute "
        f"error ranges from {lowest_error:.2f} to "
        f"{highest_error:.2f} percentage points. "
        f"The difference is {error_range:.2f} percentage points."
    )

    st.caption(
        "Each poll receives equal weight. "
        "The 14-day window is our baseline methodology. "
        "We compare alternative windows to assess sensitivity, "
        "not to select whichever happens to fit the election "
        "results most closely."
    )

    # ---------------------------------------------------------
    # SECTION 5: METHODOLOGICAL LIMITATIONS
    # ---------------------------------------------------------

    st.divider()
    st.markdown("#### 5. Limitations & Assumptions")

    # Explain important limitations of our analysis.
    # These points reflect assumptions identified during
    # our manual review of the AI-assisted Python code.
    with st.expander("View methodological limitations"):
        st.markdown("""
        **1. Candidate identification**

        The original Electoral-Vote.com CSV uses generic labels
        (`Dem` and `GOP`) rather than explicitly identifying
        candidates in every record.

        To address this, we restricted our analysis to surveys
        ending July 22–November 4, 2024, checked their estimated
        fieldwork start dates, and cross-referenced selected
        transition-period polls with historical polling reports.

        These checks support interpreting the retained observations
        as Harris–Trump polling, although not every individual
        survey was independently verified.

        **2. Equal weighting**

        Each polling record receives equal weight, regardless
        of pollster, sample size, or survey methodology.
        Therefore, our averages are descriptive estimates,
        not professionally weighted polling forecasts.

        **3. Polling dates**

        The dataset provides poll ending dates rather than
        publication timestamps. Consequently, the historical
        chart is not an exact reconstruction of which polling
        information was publicly available on each date.

        **4. Accuracy over time**

        Comparing an earlier poll with the eventual November 5
        election result does not isolate polling methodology.
        Changes in voter preferences may also explain why
        estimates moved closer to or farther from the result.

        **5. Uneven polling coverage**

        Some states have more polls than others. We require
        all seven states to have eligible polling estimates
        when calculating the seven-state time-series average.
        Each state then contributes equally to that average.

        **6. Overlapping rolling windows**

        Consecutive daily polling averages often include many
        of the same surveys. These observations are therefore
        not statistically independent.

        **7. Scope of the analysis**

        Our project focuses on seven competitive states in
        the 2024 presidential election. Its findings should
        not automatically be generalized to every state,
        election cycle, or polling organization.
        """)

        # This project uses human review alongside AI-assisted
        # coding to check assumptions, validate calculations,
        # and identify limitations that may affect interpretation.
        st.caption(
            "These limitations help explain how the analysis "
            "should be interpreted and where future improvements "
            "could strengthen the project."
        )

    st.download_button("Download final comparison as CSV", valid.to_csv(index=False),
                       file_name="final_polling_comparison.csv", mime="text/csv")
