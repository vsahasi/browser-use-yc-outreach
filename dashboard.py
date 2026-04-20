import os
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from models import PipelineResult

TEMPLATE_DIR = Path(__file__).parent / "templates"


def render_dashboard(
    results: list[PipelineResult],
    tracker_summary: dict,
    output_dir: str,
) -> str:
    """Render results to a static HTML dashboard file.

    Returns the path to the generated HTML file.
    """
    os.makedirs(output_dir, exist_ok=True)

    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template = env.get_template("dashboard.html")

    total_cost = tracker_summary.get("total_cost", 0)
    avg_cost = total_cost / len(results) if results else 0

    html = template.render(
        results=results,
        summary=tracker_summary,
        avg_cost=avg_cost,
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

    filename = f"dashboard-{datetime.now().strftime('%Y%m%d-%H%M%S')}.html"
    filepath = os.path.join(output_dir, filename)
    with open(filepath, "w") as f:
        f.write(html)

    return filepath
