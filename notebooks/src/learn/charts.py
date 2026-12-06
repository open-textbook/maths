"""One look for every chart in the maths notebooks.

Colours are the validated reference palette's first three categorical slots, the cap at
which every pair stays distinguishable under colour-vision deficiency; a chart needing
more series highlights one and greys the rest. Nothing here imports altair: `style`
takes any altair chart and only calls its configure methods.
"""

from __future__ import annotations

from typing import Any

SERIES = ("#257de0", "#f47230", "#00b894")
MUTED = "#9c9c9c"
SEQUENTIAL = "blues"


def style(chart: Any, *, width: int = 520, height: int = 260) -> Any:
    """Thin marks, hairline grid, no frame, legend on top; apply last, after layering."""
    return (
        chart.properties(width=width, height=height)
        .configure_view(stroke=None)
        .configure_axis(
            gridOpacity=0.35,
            domain=False,
            tickOpacity=0.35,
            labelFontSize=11,
            titleFontSize=12,
            titleFontWeight="normal",
        )
        .configure_line(strokeWidth=2)
        .configure_point(size=64, filled=True)
        .configure_legend(orient="top", title=None, labelFontSize=11)
        .configure_range(category=list(SERIES))
    )
