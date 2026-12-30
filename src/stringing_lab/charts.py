"""Every chart in the report, in one shared style.

Each chart is drawn twice, for laptops and for phones, so its text is the same readable
size on both. Titles live in the page, where they can wrap and be read aloud.
"""

import logging
from collections.abc import Callable
from pathlib import Path

import matplotlib

matplotlib.use("svg")
# The social card lists several fonts, and no computer has all of them.
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

# These match report/styles.scss.
HEADER = "#0e4534"
INK = "#14233f"
SOFT = "#54607a"
GRID = "#dde2ea"
CONTEXT = "#b0b9c4"
ACCENT = "#2857b8"
# One color per string across the whole report. Every other string is gray.
STRING_COLORS = {"AB": "#14704c", "BG66U": "#c9581a"}

WIDTHS = {"laptop": 720, "phone": 358}  # CSS pixels
PIXELS_PER_INCH = 96
STYLE = {
    "font.size": 10.5,  # 14 CSS pixels
    "text.color": INK,
    "axes.edgecolor": GRID,
    "axes.labelcolor": SOFT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "xtick.color": SOFT,
    "ytick.color": INK,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "svg.fonttype": "none",  # keep text as text
    "svg.hashsalt": "stringing-lab",  # the same data always gives the same file
}


def save(draw: Callable[[dict, bool], Figure], result: dict, name: str, folder: Path) -> None:
    for size in WIDTHS:
        with plt.rc_context(STYLE):
            figure = draw(result, size == "phone")
            save_svg(figure, folder / f"{name}-{size}.svg", transparent=True)


def save_svg(figure: Figure, path: Path, transparent: bool) -> None:
    figure.savefig(path, metadata={"Date": None}, transparent=transparent)
    plt.close(figure)
    # Laid out with matplotlib's own wide font, shown in the reader's system font.
    svg = path.read_text(encoding="utf-8").replace("'DejaVu Sans'", "system-ui, Arial")
    path.write_text(svg, encoding="utf-8")


def save_readme_chart(result: dict, path: Path) -> None:
    """The stock chart on white, so it is readable on GitHub's dark theme too."""
    with plt.rc_context(STYLE):
        save_svg(stock(result, phone=False), path, transparent=False)


def save_social_card(result: dict, path: Path) -> None:
    """The picture shown when someone shares a link to the report: 1200 by 630 pixels."""
    rows = [row for row in result["stock"]["strings"] if row["string"] != "Other"]
    fonts = {"font.family": ["Arial", "Liberation Sans", "DejaVu Sans"]}
    with plt.rc_context(STYLE | fonts):
        figure = plt.figure(figsize=(12, 6.3), facecolor="white")
        title = "What should a badminton\nstringing business stock next?"
        band = plt.Rectangle((0, 0.62), 1, 0.38, color=HEADER, transform=figure.transFigure)
        figure.add_artist(band)
        figure.text(
            0.06,
            0.81,
            title,
            fontsize=40,
            weight="bold",
            va="center",
            color="white",
            linespacing=1.15,
        )
        subtitle = "Sets of string to expect using in the next three months"
        figure.text(0.06, 0.565, subtitle, fontsize=19, color=SOFT, va="top")
        axes = figure.add_axes((0.15, 0.12, 0.79, 0.36))
        for position, row in enumerate(rows):
            color = STRING_COLORS.get(row["string"], CONTEXT)
            axes.barh(position, row["expected_sets"], height=0.62, color=color)
            axes.text(
                row["expected_sets"] + 0.25,
                position,
                row["expected_sets"],
                va="center",
                fontsize=19,
                weight="bold",
            )
        horizontal_axis(axes, [row["string"] for row in rows])
        axes.tick_params(axis="y", labelsize=19)
        axes.set_xticks([])
        figure.text(0.06, 0.04, "Brandon Lee  |  Stringing Lab", fontsize=16, color=SOFT)
        figure.savefig(path, dpi=100)
        plt.close(figure)


def new_figure(phone: bool, height: int, **options):
    width = WIDTHS["phone" if phone else "laptop"]
    size = (width / PIXELS_PER_INCH, height / PIXELS_PER_INCH)
    return plt.subplots(figsize=size, layout="constrained", **options)


def horizontal_axis(axes: Axes, names: list[str]) -> None:
    axes.set_yticks(range(len(names)), names)
    axes.invert_yaxis()
    axes.set_xlim(left=0)
    axes.spines["bottom"].set_visible(False)
    axes.set_axisbelow(True)


def stock(result: dict, phone: bool) -> Figure:
    """Expected sets of each string, with the likely range."""
    rows = result["stock"]["strings"]
    figure, axes = new_figure(phone, 330)
    end = max(row["high"] for row in rows)
    expect, likely = end * 1.08, end * (1.36 if phone else 1.24)
    for position, row in enumerate(rows):
        color = STRING_COLORS.get(row["string"], SOFT)
        axes.plot([row["low"], row["high"]], [position] * 2, color=color, linewidth=5, alpha=0.35)
        axes.plot(row["expected_sets"], position, "o", color=color, markersize=10)
        axes.text(expect, position, f"{row['expected_sets']}", va="center", weight="bold")
        axes.text(likely, position, f"{row['low']} to {row['high']}", va="center", color=SOFT)
    axes.text(expect, -0.75, "Expect", color=SOFT)
    axes.text(likely, -0.75, "Range", color=SOFT)
    horizontal_axis(axes, [row["string"] for row in rows])
    axes.set_ylim(len(rows) - 0.5, -1)
    axes.set_xlim(0, end * (1.72 if phone else 1.42))
    axes.set_xticks(range(0, end + 1, 10))
    axes.grid(axis="x", color=GRID, linewidth=0.75)
    axes.set_xlabel("Sets of string", loc="left")
    return figure


def jobs_over_time(result: dict, phone: bool) -> Figure:
    """Jobs per half-year, with the first low half picked out."""
    rows = result["half_years"]
    figure, axes = new_figure(phone, 320)
    names = [row["half_year"] for row in rows]
    top = max(row["jobs"] for row in rows) * 1.12
    for position, row in enumerate(rows):
        color = ACCENT if row["half_year"] == "2024 H2" else CONTEXT
        axes.bar(position, row["jobs"], width=0.5, color=color)
        axes.text(position, row["jobs"] + top * 0.015, row["jobs"], ha="center", weight="bold")
    halves = {"H1": "Jan–Jun", "H2": "Jul–Dec"}
    ticks = []
    for name in names:
        year, half = name.split()
        ticks.append(f"{halves[half]}\n{year}")
    axes.set_xticks(range(len(rows)), ticks, fontsize=8 if phone else None)
    axes.set_xlim(-0.5, len(rows) - 0.5)
    axes.set_ylim(0, top)
    axes.set_yticks([])
    return figure


def dependence(result: dict, phone: bool) -> Figure:
    """The share of jobs from the busiest customers, measured two ways."""
    years = [str(row["year"]) for row in result["years"]]
    figure, axes = new_figure(phone, 320)
    lines = [
        ("top_10_share", "Top 10\ncustomers", CONTEXT, -1),
        ("busiest_30_percent_share", "Busiest\n30%", ACCENT, 1),
    ]
    for key, name, color, side in lines:
        values = [row[key] * 100 for row in result["years"]]
        axes.plot(years, values, "o-", color=color, linewidth=2, markersize=8)
        for position, value in enumerate(values):
            if position == 0 and side < 0:
                continue  # both lines start at the same point
            offset = 10 if side > 0 else -21
            axes.annotate(
                f"{value:.0f}%",
                (position, value),
                (0, offset),
                textcoords="offset points",
                ha="center",
                weight="bold",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1},
            )
        axes.annotate(
            name, (len(years) - 1, values[-1]), (22, 0), textcoords="offset points", va="center"
        )
    axes.set_ylim(0, 100)
    axes.set_yticks([0, 50, 100], ["0%", "50%", "100%"], color=SOFT)
    axes.set_xlim(-0.25, len(years) - 1 + (0.95 if phone else 0.45))
    axes.grid(axis="y", color=GRID, linewidth=0.75)
    axes.set_axisbelow(True)
    return figure


def string_shares(result: dict, phone: bool) -> Figure:
    """Each string's share of jobs in the first and latest year."""
    years = [result["years"][0], result["years"][-1]]
    shape = {"nrows": 2} if phone else {"ncols": 2}
    figure, both = new_figure(phone, 500 if phone else 300, sharex=True, **shape)
    longest = max(row["share"] for year in years for row in year["strings"]) * 100
    for axes, year in zip(both, years, strict=True):
        rows = year["strings"]
        for position, row in enumerate(rows):
            color = STRING_COLORS.get(row["string"], CONTEXT)
            axes.barh(position, row["share"] * 100, height=0.55, color=color)
            label = f"{row['share'] * 100:.0f}%"
            axes.text(row["share"] * 100 + longest * 0.02, position, label, va="center")
        horizontal_axis(axes, [row["string"] for row in rows])
        axes.set_ylim(max(len(each["strings"]) for each in years) - 0.5, -0.5)
        axes.set_xlim(0, longest * 1.18)
        axes.set_xticks([])
        axes.set_title(f"{year['year']}", loc="left", weight="bold", fontsize=11)
    return figure


def returns(result: dict, phone: bool) -> Figure:
    """How many new customers had come back by each day, with 95% ranges."""
    rows = result["returned_within_days"]
    figure, axes = new_figure(phone, 230)
    for position, (days, row) in enumerate(rows.items()):
        color = ACCENT if days == "60" else CONTEXT
        axes.barh(position, row["rate"] * 100, height=0.5, color=color)
        axes.plot([row["low"] * 100, row["high"] * 100], [position] * 2, color=INK, linewidth=1.5)
        label = f"{row['rate'] * 100:.0f}%"
        axes.text(row["high"] * 100 + 2, position, label, va="center", weight="bold")
    horizontal_axis(axes, [f"{days} days" for days in rows])
    axes.set_xlim(0, 100)
    axes.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    axes.grid(axis="x", color=GRID, linewidth=0.75)
    return figure


METHOD_NAMES = {
    "average_of_last_3_months": "Last 3 months'\naverage",
    "average_of_all_earlier_months": "Average of all\nearlier months",
    "same_as_last_month": "Same as\nlast month",
    "same_month_last_year": "Same month\nlast year",
}


def forecast_misses(result: dict, phone: bool) -> Figure:
    """The average miss of each way to forecast a month."""
    rows = result["methods"]
    figure, axes = new_figure(phone, 270)
    for position, row in enumerate(rows):
        color = ACCENT if position == 0 else CONTEXT
        axes.barh(position, row["average_miss"], height=0.5, color=color)
        axes.text(row["average_miss"] + 0.2, position, row["average_miss"], va="center")
    horizontal_axis(axes, [METHOD_NAMES[row["method"]] for row in rows])
    axes.set_xlim(0, max(row["average_miss"] for row in rows) * 1.15)
    axes.set_xticks([])
    return figure
