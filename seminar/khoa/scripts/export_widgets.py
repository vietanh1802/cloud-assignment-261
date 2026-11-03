"""Xuất ảnh PNG các biểu đồ của dashboard bằng GetMetricWidgetImage (bằng chứng S07).

    python export_widgets.py --minutes 60
"""

import argparse
import json
from pathlib import Path

from common import client, load_outputs

EVIDENCE = Path(__file__).resolve().parent.parent / "evidence"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minutes", type=int, default=60, help="khoảng thời gian hiển thị")
    args = parser.parse_args()

    cw = client("cloudwatch")
    dashboard = load_outputs()["DashboardName"]
    body = json.loads(cw.get_dashboard(DashboardName=dashboard)["DashboardBody"])
    EVIDENCE.mkdir(exist_ok=True)

    # Widget alarm chỉ chứa ARN, không có metrics nên API vẽ ảnh không nhận;
    # ngưỡng alarm đã có sẵn trên biểu đồ Errors / error rate.
    graphs = (w for w in body["widgets"] if w["type"] == "metric" and "metrics" in w["properties"])
    for i, widget in enumerate(graphs):
        props = dict(widget["properties"])
        props.update(width=1200, height=500, start=f"-PT{args.minutes}M", end="P0D")
        image = cw.get_metric_widget_image(MetricWidget=json.dumps(props))["MetricWidgetImage"]
        slug = "".join(c if c.isalnum() else "-" for c in props.get("title", str(i)).lower()).strip("-")
        out = EVIDENCE / f"dashboard-{i + 1}-{slug}.png"
        out.write_bytes(image)
        print(out.name)


if __name__ == "__main__":
    main()
