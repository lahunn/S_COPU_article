import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path


def draw_proposed_flowchart(output_path):
    fig, ax = plt.subplots(figsize=(12, 2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 2)
    ax.axis("off")

    # Define box properties
    box_width = 1.8
    box_height = 1.0
    y_pos = 0.5
    start_x = 0.5
    gap = 0.6  # Gap between boxes

    # Colors
    color_gray = "#C0C0C0"  # Light gray
    color_green = "#CFE2BD"  # Light green (Sage-like) matches the image
    color_arrow = "#A5B0D6"  # Periwinkle blue

    # Nodes data: (Label, Color)
    nodes = [
        ("Robot's\nposes", color_gray),
        ("Sphere\nGen", color_green),
        ("Sphere\nCenter", color_green),
        ("CHT", color_gray),
        ("Predictor", color_gray),
        ("CDUs", color_gray),
    ]

    # Calculate x positions
    x_positions = []
    current_x = start_x
    for _ in nodes:
        x_positions.append(current_x)
        current_x += box_width + gap

    # Draw boxes and text
    for i, (label, color) in enumerate(nodes):
        x = x_positions[i]

        # Create a rounded rectangle
        box = patches.FancyBboxPatch(
            (x, y_pos),
            box_width,
            box_height,
            boxstyle="round,pad=0.0,rounding_size=0.1",
            linewidth=0,
            facecolor=color,
            edgecolor="none",
        )
        ax.add_patch(box)

        # Add text
        ax.text(
            x + box_width / 2,
            y_pos + box_height / 2,
            label,
            ha="center",
            va="center",
            fontsize=18,
            fontweight="bold",
            color="black",
            linespacing=1.2,
        )

    # Draw arrows
    arrow_y = y_pos + box_height / 2
    arrow_width = gap * 0.6

    for i in range(len(nodes) - 1):
        # Coordinates for a block arrow
        arr_x = x_positions[i] + box_width + 0.1
        arr_len = gap - 0.2

        tail_h = 0.12
        head_h = 0.25
        head_l = 0.15

        # Arrow points
        p1 = (arr_x, arrow_y + tail_h)  # Top-left of tail
        p2 = (arr_x + arr_len - head_l, arrow_y + tail_h)  # Top-right of tail
        p3 = (arr_x + arr_len - head_l, arrow_y + head_h)  # Top of head base
        p4 = (arr_x + arr_len, arrow_y)  # Tip
        p5 = (arr_x + arr_len - head_l, arrow_y - head_h)  # Bottom of head base
        p6 = (arr_x + arr_len - head_l, arrow_y - tail_h)  # Bottom-right of tail
        p7 = (arr_x, arrow_y - tail_h)  # Bottom-left of tail

        arrow_poly = patches.Polygon(
            [p1, p2, p3, p4, p5, p6, p7],
            closed=True,
            facecolor=color_arrow,
            edgecolor="none",
        )
        ax.add_patch(arrow_poly)

    plt.tight_layout()
    plt.savefig(output_path, format="eps", bbox_inches="tight", dpi=300)
    print(f"Saved flowchart to {output_path}")


if __name__ == "__main__":
    draw_proposed_flowchart("figs/flow_proposed.eps")
