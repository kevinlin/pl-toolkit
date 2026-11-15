"""Weekly timesheet gap chart (target minus booked hours) from a Vertec export."""

import argparse
from datetime import date, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from timesheet_review import (  # noqa: E402
    extract_date_col_mappings,
    extract_user_row_mappings,
    read_timesheet_entries_by_users,
)

FONT, FONT_MED = "AA Zuehlke", "AA Zuehlke Medium"
INK, MUTED, FAINT = "#1f2328", "#57606a", "#eef0f2"
SHORT_BG, SHORT_INK = "#d1242f", "#82071e"  # red: under-booked
OVER_BG, OVER_INK = "#bf8700", "#6b4500"  # amber: over-booked
DAY_TARGET = 8  # full-day tint reference


def last_week_days(today=None):
    """Mon-Fri of the previous week as 'Nov-02' style keys."""
    today = today or date.today()
    monday = today - timedelta(days=today.weekday() + 7)
    return [(monday + timedelta(days=i)).strftime("%b-%d") for i in range(5)]


def weekly_gaps(df, days):
    """Per-user gap per day plus a 'Week' total, sorted worst first."""
    users, _ = extract_user_row_mappings(df)
    cols = {
        k: v
        for k, v in extract_date_col_mappings(df).items()
        if k.split(", ")[1] in days
    }
    ts = read_timesheet_entries_by_users(df, users, cols)
    submitted = ts.pop("Submitted?")
    gap = ts.astype(float)  # target - booked: + short, - over
    gap["Week"] = gap.sum(axis=1)
    return gap.sort_values("Week", ascending=False, kind="stable"), submitted


def _cell(ax, x, y, v, scale, bold=False):
    if v == 0:
        bg, alpha, ink, label = FAINT, 1, MUTED, "–"
    else:
        short = v > 0
        bg, ink = (SHORT_BG, SHORT_INK) if short else (OVER_BG, OVER_INK)
        alpha = 0.12 + 0.28 * min(abs(v) / scale, 1)  # light tint keeps text >= 4.5:1
        label = f"{abs(v):g}h {'short' if short else 'over'}"
    ax.add_patch(
        FancyBboxPatch(
            (x + 0.06, y + 0.1),
            0.88,
            0.8,
            boxstyle="round,pad=0,rounding_size=0.12",
            fc=bg,
            alpha=alpha,
            lw=0,
        )
    )
    ax.text(
        x + 0.5,
        y + 0.5,
        label,
        ha="center",
        va="center",
        color=ink,
        fontsize=10.5,
        family=FONT_MED if (bold or v) else FONT,
    )


def _nice(md):
    """'Nov-02' -> 'Nov 2'."""
    month, day = md.split("-")
    return f"{month} {int(day)}"


def plot_gaps(gap, submitted, out):
    n_rows, n_days = gap.shape[0], gap.shape[1] - 1
    fig, ax = plt.subplots(figsize=(12, 1.6 + 0.62 * n_rows))
    for i, user in enumerate(gap.index):
        for j, day in enumerate(gap.columns[:-1]):
            _cell(ax, j, i, gap.at[user, day], DAY_TARGET)
        week = gap.at[user, "Week"]
        _cell(ax, n_days + 0.3, i, week, DAY_TARGET * n_days, bold=True)
        ax.text(
            -0.15,
            i + 0.45,
            user,
            ha="right",
            va="center",
            color=INK,
            fontsize=11,
            family=FONT,
        )
        if submitted[user]:
            ax.text(
                -0.15,
                i + 0.78,
                "submitted",
                ha="right",
                va="center",
                color=MUTED,
                fontsize=8,
                family=FONT,
            )

    for j, day in enumerate(gap.columns[:-1]):
        weekday, md = day.split(", ")
        ax.text(
            j + 0.5,
            -0.3,
            f"{weekday} {int(md.split('-')[1])}",
            ha="center",
            color=MUTED,
            fontsize=10,
            family=FONT,
        )
    ax.text(
        n_days + 0.8, -0.3, "Week", ha="center", color=INK, fontsize=10, family=FONT_MED
    )

    short, over = gap["Week"][gap["Week"] > 0], gap["Week"][gap["Week"] < 0]
    first, last = gap.columns[0].split(", ")[1], gap.columns[-2].split(", ")[1]
    fig.text(
        0.02,
        0.97,
        f"Timesheet gaps, {_nice(first)} to {_nice(last)}",
        fontsize=17,
        family=FONT_MED,
        color=INK,
        va="top",
    )
    summary = f"{len(short)} of {n_rows} people short by {short.sum():g}h in total"
    if len(over):
        summary += f"  ·  {len(over)} over by {-over.sum():g}h"
    fig.text(
        0.02,
        0.97 - 0.42 / fig.get_figheight(),
        summary + "  ·  target minus booked hours",
        fontsize=10.5,
        family=FONT,
        color=MUTED,
        va="top",
    )

    ax.set_xlim(-0.1, n_days + 1.35)
    ax.set_ylim(n_rows, -0.6)
    ax.axis("off")
    fig.subplots_adjust(
        left=0.2, right=0.98, top=1 - 0.95 / fig.get_figheight(), bottom=0.02
    )
    fig.savefig(out, dpi=200, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file_path", help="Vertec timesheet export (.xlsx)")
    parser.add_argument("output", help="PNG path to write")
    parser.add_argument(
        "--days",
        help="comma-separated days like Nov-02,Nov-03 (default: last Mon-Fri)",
    )
    args = parser.parse_args()

    days = args.days.split(",") if args.days else last_week_days()
    df = pd.read_excel(args.file_path, sheet_name="Sheet2")
    gap, submitted = weekly_gaps(df, days)
    if gap.shape[1] == 1:
        parser.error(f"none of {days} found in the export")
    plot_gaps(gap, submitted, args.output)
    print(gap.to_string())


if __name__ == "__main__":
    main()
