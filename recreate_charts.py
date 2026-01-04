import matplotlib.pyplot as plt
import numpy as np

# Set global font settings to match the academic style (Serif/LaTeX-like)
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 12,
        "axes.labelsize": 14,
        "axes.titlesize": 14,
        "xtick.labelsize": 12,
        "ytick.labelsize": 12,
        "legend.fontsize": 12,
    }
)


def plot_cycle_comparison():
    # Data Estimation
    categories = ["G1", "G2", "G3", "G4", "G5"]
    x = np.arange(len(categories))

    # Values estimated from the chart (x 10^6)
    # Target percentages: -8.0%, -10.4%, -9.8%, -11.4%, -14.9%
    link_based = np.array([0.48, 0.72, 1.48, 3.20, 7.00]) * 1e6
    sphere_based = np.array(
        [
            link_based[0] * (1 - 0.080),
            link_based[1] * (1 - 0.104),
            link_based[2] * (1 - 0.098),
            link_based[3] * (1 - 0.114),
            link_based[4] * (1 - 0.149),
        ]
    )
    oracle = np.array([0.40, 0.52, 1.05, 2.15, 4.55]) * 1e6

    # Plot settings
    width = 0.25
    fig, ax = plt.subplots(figsize=(8, 5))

    # Colors
    c_link = "#0072BD"  # Blue
    c_sphere = "#D95319"  # Orange
    c_oracle = "#009E73"  # Teal

    # Bars
    rects1 = ax.bar(
        x - width, link_based, width, label="Link-based", color=c_link, edgecolor="none"
    )
    rects2 = ax.bar(
        x, sphere_based, width, label="Sphere-based", color=c_sphere, edgecolor="none"
    )
    # Oracle is hatched
    rects3 = ax.bar(
        x + width,
        oracle,
        width,
        label="Oracle (ideal)",
        color="white",
        edgecolor=c_oracle,
        hatch="//",
        linewidth=1.5,
    )

    # Labels and Title
    ax.set_ylabel("Total Prediction Cycles")
    ax.set_xlabel("Difficulty Level")
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend(loc="upper left", frameon=False)

    # Grid
    ax.yaxis.grid(True, linestyle="--", alpha=0.5, color="gray")
    ax.set_axisbelow(True)

    # Percentage Labels
    percentages = ["-8.0%", "-10.4%", "-9.8%", "-11.4%", "-14.9%"]
    for i, rect in enumerate(rects2):
        height = rect.get_height()
        ax.text(
            rect.get_x() + rect.get_width() / 2.0,
            height + 0.1e6,
            percentages[i],
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color="black",
        )

    # Y-axis formatting (scientific notation)
    ax.ticklabel_format(style="sci", axis="y", scilimits=(0, 0))
    # Move the exponent label (1e6) to top left or keep default
    # The default matplotlib behavior puts it at the top left of the axis.

    plt.tight_layout()
    output_path = "figs/cycle_comparison.eps"
    plt.savefig(output_path, format="eps")
    print(f"Saved {output_path}")
    plt.close()


def plot_query_comparison():
    # Data Estimation (Log Scale)
    categories = ["G1", "G2", "G3", "G4", "G5"]
    x = np.arange(len(categories))

    # Estimated values (approximate based on visual log heights)
    # Baseline is highest
    baseline = np.array([2.5e5, 5.0e5, 1.2e6, 3.5e6, 8.0e6])
    link_based = np.array([2.4e5, 3.5e5, 7.0e5, 1.3e6, 3.0e6])
    sphere_based = np.array([1.8e5, 2.8e5, 5.5e5, 1.1e6, 2.2e6])
    oracle = np.array([1.5e5, 2.2e5, 4.5e5, 9.5e5, 1.8e6])

    # Plot settings
    width = 0.2
    fig, ax = plt.subplots(figsize=(8, 5))

    # Colors
    c_base = "#B0B0B0"  # Light Gray
    c_link = "#0072BD"  # Blue
    c_sphere = "#D95319"  # Orange
    c_oracle = "#009E73"  # Teal

    # Bars
    ax.bar(
        x - 1.5 * width,
        baseline,
        width,
        label="Baseline Checks",
        color=c_base,
        edgecolor="none",
    )
    ax.bar(
        x - 0.5 * width,
        link_based,
        width,
        label="Link-based",
        color=c_link,
        edgecolor="none",
    )
    ax.bar(
        x + 0.5 * width,
        sphere_based,
        width,
        label="Sphere-based",
        color=c_sphere,
        edgecolor="none",
    )
    ax.bar(
        x + 1.5 * width,
        oracle,
        width,
        label="Oracle (ideal)",
        color="white",
        edgecolor=c_oracle,
        hatch="//",
        linewidth=1.5,
    )

    # Labels and Title
    ax.set_ylabel("Total Prediction Queries (Log Scale)")
    ax.set_xlabel("Difficulty Level")
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend(loc="upper left", frameon=False)

    # Log Scale
    ax.set_yscale("log")

    # Grid
    ax.yaxis.grid(True, linestyle="--", alpha=0.5, color="gray", which="major")
    ax.set_axisbelow(True)

    # Force y-axis limits to match visual appearance (roughly 10^5 to 10^7)
    ax.set_ylim(1e5, 2e7)

    plt.tight_layout()
    output_path = "figs/query_comparison.eps"
    plt.savefig(output_path, format="eps")
    print(f"Saved {output_path}")
    plt.close()


if __name__ == "__main__":
    plot_cycle_comparison()
    plot_query_comparison()
