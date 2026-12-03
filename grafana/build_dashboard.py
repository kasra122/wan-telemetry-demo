"""Generates grafana/dashboards/wan-links.json.

Editing Flux queries inside escaped JSON is painful, so the dashboard is
described here in Python and written out as JSON. Run:  python grafana/build_dashboard.py
"""
import json
from pathlib import Path

INFLUX = {"type": "influxdb", "uid": "influxdb"}
PROM = {"type": "prometheus", "uid": "prometheus"}

# pmacct writes one row per link+direction every 10 s (bytes seen in that 10 s).
# Sum them into 30 s windows, turn bytes into bits per second, then divide by the
# link capacity (a tag Telegraf added from .env). Incomplete windows at both edges
# of the time range are dropped so the graph doesn't show fake dips.
FLUX_BASE = """import "date"
win = 30s
from(bucket: "netflow")
  |> range(start: date.sub(d: 1m, from: v.timeRangeStart), stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "wan_link" and r._field == "bytes")
  |> group(columns: ["link", "direction", "capacity_mbit"])
  |> aggregateWindow(every: win, fn: sum, createEmpty: true)
  |> filter(fn: (r) => r._time >= v.timeRangeStart and r._time < date.sub(d: 20s, from: v.timeRangeStop))
  |> map(fn: (r) => ({
      _time: r._time,
      series: r.link + " " + r.direction,
      bps: (if exists r._value then float(v: r._value) else 0.0) * 8.0 / float(v: int(v: win) / 1000000000),
      capacity_bps: float(v: r.capacity_mbit) * 1000000.0,
  }))
"""

FLUX_UTIL = FLUX_BASE + """  |> map(fn: (r) => ({_time: r._time, series: r.series, _value: r.bps / r.capacity_bps * 100.0}))
  |> group(columns: ["series"])
"""

FLUX_MBPS = FLUX_BASE + """  |> map(fn: (r) => ({_time: r._time, series: r.series, _value: r.bps / 1000000.0}))
  |> group(columns: ["series"])
"""

UTIL_THRESHOLDS = {
    "mode": "absolute",
    "steps": [
        {"color": "green", "value": None},
        {"color": "orange", "value": 70},
        {"color": "red", "value": 90},
    ],
}


def series_name():
    return "${__field.labels.series}"


panels = [
    {
        "id": 1,
        "type": "timeseries",
        "title": "WAN link utilization (% of capacity)",
        "description": "Bits per second on each WAN link and direction, divided by the link's configured capacity. 'up' = branch to HQ, 'down' = HQ to branch.",
        "gridPos": {"x": 0, "y": 0, "w": 16, "h": 11},
        "datasource": INFLUX,
        "targets": [{"refId": "A", "datasource": INFLUX, "query": FLUX_UTIL}],
        "fieldConfig": {
            "defaults": {
                "displayName": series_name(),
                "unit": "percent",
                "min": 0,
                "softMax": 100,
                "decimals": 0,
                "thresholds": UTIL_THRESHOLDS,
                "custom": {
                    "drawStyle": "line",
                    "lineWidth": 2,
                    "fillOpacity": 8,
                    "showPoints": "never",
                    "spanNulls": False,
                    "thresholdsStyle": {"mode": "dashed"},
                },
            },
            "overrides": [],
        },
        "options": {
            "legend": {"displayMode": "table", "placement": "bottom", "calcs": ["lastNotNull", "max", "mean"]},
            "tooltip": {"mode": "multi", "sort": "desc"},
        },
    },
    {
        "id": 2,
        "type": "bargauge",
        "title": "Right now",
        "description": "Latest complete 30-second window. Orange from 70%, red from 90%.",
        "gridPos": {"x": 16, "y": 0, "w": 8, "h": 11},
        "datasource": INFLUX,
        "targets": [{"refId": "A", "datasource": INFLUX, "query": FLUX_UTIL}],
        "fieldConfig": {
            "defaults": {
                "displayName": series_name(),
                "unit": "percent",
                "min": 0,
                "max": 100,
                "decimals": 0,
                "thresholds": UTIL_THRESHOLDS,
                "color": {"mode": "thresholds"},
            },
            "overrides": [],
        },
        "options": {
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "orientation": "horizontal",
            "displayMode": "gradient",
            "showUnfilled": True,
            "valueMode": "color",
            "namePlacement": "top",
        },
    },
    {
        "id": 3,
        "type": "timeseries",
        "title": "WAN link throughput (Mbit/s)",
        "gridPos": {"x": 0, "y": 11, "w": 12, "h": 9},
        "datasource": INFLUX,
        "targets": [{"refId": "A", "datasource": INFLUX, "query": FLUX_MBPS}],
        "fieldConfig": {
            "defaults": {
                "displayName": series_name(),
                "unit": "Mbits",
                "min": 0,
                "custom": {"drawStyle": "line", "lineWidth": 2, "fillOpacity": 8, "showPoints": "never"},
            },
            "overrides": [],
        },
        "options": {
            "legend": {"displayMode": "list", "placement": "bottom"},
            "tooltip": {"mode": "multi", "sort": "desc"},
        },
    },
    {
        "id": 4,
        "type": "stat",
        "title": "Pipeline health (Prometheus)",
        "description": "Is Prometheus able to scrape each part of the telemetry pipeline?",
        "gridPos": {"x": 12, "y": 11, "w": 12, "h": 4},
        "datasource": PROM,
        "targets": [{"refId": "A", "datasource": PROM, "expr": "up", "legendFormat": "{{job}}", "instant": True}],
        "fieldConfig": {
            "defaults": {
                "mappings": [
                    {"type": "value", "options": {"0": {"text": "DOWN", "color": "red"}, "1": {"text": "UP", "color": "green"}}}
                ],
                "color": {"mode": "thresholds"},
                "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}]},
            },
            "overrides": [],
        },
        "options": {
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "colorMode": "background",
            "graphMode": "none",
            "textMode": "value_and_name",
            "orientation": "auto",
        },
    },
    {
        "id": 5,
        "type": "timeseries",
        "title": "Flow records written to InfluxDB (per minute)",
        "description": "From Telegraf's own metrics. If this drops to zero, the pipeline has stalled even if every service is 'UP'.",
        "gridPos": {"x": 12, "y": 15, "w": 12, "h": 5},
        "datasource": PROM,
        "targets": [
            {
                "refId": "A",
                "datasource": PROM,
                "expr": 'sum(rate(internal_write_metrics_written{output="influxdb_v2"}[1m])) * 60',
                "legendFormat": "records / min",
            }
        ],
        "fieldConfig": {
            "defaults": {"unit": "short", "min": 0, "custom": {"drawStyle": "line", "lineWidth": 2, "fillOpacity": 10, "showPoints": "never"}},
            "overrides": [],
        },
        "options": {"legend": {"displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "single"}},
    },
]

dashboard = {
    "uid": "wan-links",
    "title": "WAN link utilization",
    "tags": ["netflow", "wan"],
    "timezone": "browser",
    "schemaVersion": 39,
    "version": 1,
    "editable": True,
    "refresh": "10s",
    "time": {"from": "now-15m", "to": "now"},
    "panels": panels,
}

out = Path(__file__).parent / "dashboards" / "wan-links.json"
out.write_text(json.dumps(dashboard, indent=2) + "\n", encoding="utf-8", newline="\n")
print(f"wrote {out}")
