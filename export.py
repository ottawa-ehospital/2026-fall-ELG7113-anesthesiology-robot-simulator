"""Publish the same simulated observations and interventions in replay, CSV, and static figures."""

from copy import deepcopy
import csv
from dataclasses import asdict
from html import escape
from math import ceil, floor
import json
from pathlib import Path

from decisions import CORE, RULES
from evidence import ACRONYMS, SOURCES, SOURCE_LABELS
from scenario import AIRWAY, EMERGENCE, INCISION, INDUCTION, INSUFFLATE, RELEASE, RANGES, DT, Profile, clock
from variables import TRACE_UNITS, ACTION_UNITS


def series(field, name, color, dash=False, step=False):
    return {"field": field, "name": name, "color": color, "dash": dash, "step": step}


def chart(unit, low, high, lines, band=None):
    return {"unit": unit, "low": low, "high": high, "lines": lines, "band": band}


BLUE, TEAL, ORANGE, ROSE, RED, PURPLE = "#245ac2", "#007b80", "#a9541c", "#b62e73", "#b63039", "#704bbb"
ALT = "#68788e"
PANELS = {
    "hypnosis": {
        "name": "Hypnosis", "signal": "Bispectral index", "digits": 0,
        "rule_outputs": "BIS and propofol infusion rate",
        "main": chart("BIS", 15, 105, [
            series("bis", "Measured BIS", BLUE),
            series("bis_true", "Underlying BIS", ALT, dash=True),
        ], (40, 60, "Maintenance band")),
        "aux": [chart("mg/min", 0, 85, [series("propofol_rate", "Propofol infusion", BLUE, step=True)])],
        "facts": [("propofol_rate", "Propofol", "mg/min", 1), ("propofol_total", "Delivered", "mg", 1)],
        "response": (60, [("bis", "BIS", "", 0)]),
    },
    "ventilation": {
        "name": "Ventilation", "signal": "End-tidal CO₂", "digits": 1,
        "rule_outputs": "End-tidal CO₂, respiratory rate, and peak airway pressure",
        "main": chart("mmHg", 30, 55, [
            series("etco2", "EtCO₂", TEAL),
            series("ref_etco2", "Without rate increase", ALT, dash=True),
        ], (35, 45, "Case band")),
        "aux": [
            chart("breaths/min", 8, 18, [series("rr", "Mechanical rate", TEAL, step=True),
                                        series("spont_rr", "Spontaneous rate", BLUE)]),
            chart("cmH₂O", 10, 32, [series("peak", "Peak airway pressure", ORANGE)], (25, 25, "Case check")),
        ],
        "facts": [("rr", "Ventilator", "breaths/min", 0), ("spont_rr", "Spontaneous", "breaths/min", 1),
                  ("peak", "Peak airway pressure", "cmH₂O", 1)],
        "response": (90, [("etco2", "EtCO₂", "mmHg", 1), ("peak", "Peak pressure", "cmH₂O", 1)]),
    },
    "pressure": {
        "name": "Blood pressure", "signal": "Mean arterial pressure", "digits": 1,
        "rule_outputs": "Cuff MAP and intra-abdominal pressure",
        "main": chart("mmHg", 45, 100, [
            series("map_cuff", "Cuff MAP", ORANGE, step=True),
            series("ref_map", "Without pressure reduction", ALT, dash=True, step=True),
        ], (65, 65, "Case checkpoint")),
        "aux": [chart("mmHg", 0, 16, [series("iap", "Measured IAP", ORANGE),
                                      series("iap_setting", "IAP setting", ALT, dash=True, step=True)])],
        "facts": [("iap", "Measured IAP", "mmHg", 1), ("iap_setting", "IAP setting", "mmHg", 0)],
        "response": (60, [("map_cuff", "Latest cuff MAP", "mmHg", 1), ("iap", "IAP", "mmHg", 1)]),
    },
    "oxygenation": {
        "name": "Oxygenation", "signal": "Peripheral oxygen saturation", "digits": 1,
        "rule_outputs": "SpO₂ and inspired oxygen fraction",
        "main": chart("%", 89, 101, [series("spo2", "SpO₂", ROSE)], (94, 94, "Case checkpoint")),
        "aux": [chart("fraction", 0, 1.05, [series("fio2", "Inspired oxygen", ROSE, step=True)])],
        "facts": [("fio2", "FiO₂", "", 2)],
        "response": (60, [("spo2", "SpO₂", "%", 1)]),
    },
    "heart rate": {
        "name": "Heart rate", "signal": "ECG heart rate", "digits": 0,
        "rule_outputs": "ECG heart rate and intra-abdominal pressure during CO₂ inflow",
        "main": chart("bpm", 35, 85, [series("hr", "Heart rate", RED)], (50, 50, "Case checkpoint")),
        "aux": [chart("mmHg", 0, 16, [series("iap", "Measured IAP", ORANGE),
                                      series("iap_setting", "IAP setting", ALT, dash=True, step=True)])],
        "facts": [("iap", "Measured IAP", "mmHg", 1), ("iap_setting", "IAP setting", "mmHg", 0)],
        "response": (30, [("hr", "Heart rate", "bpm", 0), ("iap", "IAP", "mmHg", 1)]),
    },
    "temperature": {
        "name": "Temperature", "signal": "Core temperature", "digits": 2,
        "rule_outputs": "Core temperature and forced-air warmer setting",
        "main": chart("°C", 36.2, 37.05, [series("temp", "Core temperature", PURPLE)], (36.5, 36.5, "Case target")),
        "aux": [chart("level", 0, 2.1, [series("warming", "Heater setting", PURPLE, step=True)])],
        "facts": [("warming", "Heater", "", "heater")],
        "response": (180, [("temp", "Temperature", "°C", 2)]),
    },
    "block": {
        "name": "Neuromuscular block", "signal": "Quantitative train-of-four ratio", "digits": 2,
        "rule_outputs": "Train-of-four count and ratio, and extubation readiness",
        "main": chart("ratio", 0, 1.05, [series("tof_ratio", "TOF ratio", PURPLE)], (0.90, 0.90, "Extubation requirement")),
        "aux": [chart("twitches", 0, 4.2, [series("tof_count", "Twitch count", PURPLE, step=True)])],
        "facts": [("tof_count", "TOF count", "/4", 0)],
        "response": (180, [("tof_ratio", "TOF ratio", "", 2), ("tof_count", "TOF count", "/4", 0)]),
    },
    "comfort": {
        "name": "Comfort", "signal": "Patient-reported pain and nausea", "digits": 0,
        "rule_outputs": "Patient-reported pain and nausea",
        "main": chart("score /10", 0, 10, [
            series("pain", "Pain", TEAL, step=True), series("nausea", "Nausea", ROSE, step=True),
        ], (4, 4, "Case rescue checkpoint")),
        "aux": [],
        "facts": [("nausea", "Nausea", "/10", 0)],
        "response": (90, [("pain", "Pain", "/10", 0), ("nausea", "Nausea", "/10", 0)]),
    },
}


def format_value(value, unit, digits):
    if value is None:
        return "unavailable"
    space = "" if unit.startswith(("/", "%")) or not unit else " "
    return f"{value:.{digits}f}{space}{unit}"


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(fields))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 8) if isinstance(v, float) else
                             json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list, tuple)) else v
                             for k, v in row.items()})


def path_for(frames, field, x, y, step=False):
    path = []
    previous = None
    for frame in frames:
        value = frame[field]
        if value is not None:
            xpos = x(frame["t"])
            ypos = y(value)
            if previous is None:
                path.append(f"M{xpos:.2f},{ypos:.2f}")
            elif step:
                path.append(f"H{xpos:.2f}V{ypos:.2f}")
            else:
                path.append(f"L{xpos:.2f},{ypos:.2f}")
        previous = value
    return " ".join(path)


def axis_text(value, digits=1):
    return f"{value:.{digits}f}".rstrip("0").rstrip(".") if digits else str(round(value))


def render_static(frames, events, panels, timing, profile_label):
    """Vector small multiples for viewing and printing without the interactive replay."""
    width, card_w, card_h = 1232, 590, 244
    height = 112 + card_h * ((len(panels) + 1) // 2)
    end = frames[-1]["t"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Static plots for the simulated laparoscopic cholecystectomy">',
        '<rect width="100%" height="100%" fill="#f2f5f8"/>',
        '<g font-family="system-ui,sans-serif">',
        '<text x="24" y="36" font-size="24" font-weight="700" fill="#142639">Laparoscopic cholecystectomy · simulated case</text>',
        f'<text x="24" y="60" font-size="13" fill="#43566c">{escape(profile_label)} · Surgery {clock(timing["incision"])}–{clock(timing["closure_end"])} · Elapsed minutes</text>',
        '<text x="24" y="80" font-size="13" fill="#43566c">Blue shading marks insufflation and dissection. Dots mark interventions and checks.</text>',
    ]
    for index, (loop, panel) in enumerate(panels.items()):
        base_x = 23 + (index % 2) * (card_w + 6)
        base_y = 98 + (index // 2) * card_h
        c = panel["main"]
        x = lambda t: 47 + t * 524 / end
        y = lambda v: 166 - (v - c["low"]) * 113 / (c["high"] - c["low"])
        parts.extend([
            f'<g transform="translate({base_x},{base_y})">',
            f'<rect width="{card_w}" height="{card_h - 11}" rx="12" fill="#fff" stroke="#d8e1ea"/>',
            f'<text x="15" y="26" fill="#142639" font-size="15" font-weight="700">{escape(panel["name"])}</text>',
            f'<text x="15" y="44" fill="#43566c" font-size="11">{escape(panel["signal"])} · {escape(c["unit"])}</text>',
            f'<rect x="{x(timing["insufflation"]):.2f}" y="53" width="{x(timing["gas_release"])-x(timing["insufflation"]):.2f}" height="113" fill="#edf4fc"/>',
        ])
        for j in range(5):
            value = c["low"] + j * (c["high"] - c["low"]) / 4
            marker = y(value)
            parts.append(f'<path d="M47 {marker:.2f} H571" stroke="#dce4ee"/>')
            digits = 2 if c["unit"] in ("ratio", "°C") else 1
            parts.append(f'<text x="43" y="{marker + 3:.2f}" text-anchor="end" font-size="10" fill="#43566c">{axis_text(value, digits)}</text>')
        for t in range(0, end + 1, 1200):
            parts.append(f'<text x="{x(t):.2f}" y="185" text-anchor="middle" font-size="10" fill="#43566c">{t // 60}</text>')
        if c["band"]:
            low, high, label = c["band"]
            if low == high:
                parts.append(f'<path d="M47 {y(low):.2f} H571" stroke="#83949d" stroke-dasharray="2 4"/>')
            else:
                start = timing["incision"] if loop == "hypnosis" else 0
                until = timing["closure_end"] if loop == "hypnosis" else end
                parts.append(f'<rect x="{x(start):.2f}" y="{y(high):.2f}" width="{x(until)-x(start):.2f}" height="{y(low)-y(high):.2f}" fill="#dcefe8" opacity="0.65"/>')
            parts.append(f'<text x="570" y="{y(high)-3:.2f}" text-anchor="end" fill="#43566c" font-size="9">{escape(label)}</text>')
        legend_x = 18
        for line in c["lines"]:
            path = path_for(frames, line["field"], x, y, line["step"])
            dash = ' stroke-dasharray="5 4"' if line["dash"] else ""
            parts.append(f'<path d="{path}" fill="none" stroke="{line["color"]}" stroke-width="1.9"{dash}/>')
            parts.append(f'<path d="M{legend_x} 211 h15" stroke="{line["color"]}" stroke-width="2"{dash}/>')
            parts.append(f'<text x="{legend_x+21}" y="214" font-size="10" fill="#43566c">{escape(line["name"])}</text>')
            legend_x += 33 + 5.5 * len(line["name"])
        marked = {event["t"] for event in events if event["loop"] == loop and event["rule"] != "BIS-MPC"}
        for t in sorted(marked):
            parts.append(f'<circle cx="{x(t):.2f}" cy="170" r="2.7" fill="{c["lines"][0]["color"]}"/>')
        parts.append("</g>")
    parts.append("</g></svg>")
    return "\n".join(parts)


def fit_axis(config, frames):
    fields = [line["field"] for line in config["lines"]]
    values = [frame[key] for frame in frames for key in fields if frame[key] is not None]
    if values:
        step = 5 if config["unit"] in ("bpm", "BIS", "mmHg", "mg/min") else 1
        if min(values) < config["low"]:
            config["low"] = floor(min(values) / step) * step
        if max(values) > config["high"]:
            config["high"] = ceil(max(values) / step) * step


def write_outputs(out, core_only, case_type, profile=None, *, editable=False):
    out.mkdir(parents=True, exist_ok=True)
    profile = profile or Profile()
    flags = profile.aspiration_flags
    postponed = profile.postponed
    if postponed:
        frames, events, vent_ref, map_ref = [], [], [], []
    else:
        frames, events = case_type(core_only=core_only, profile=profile).run()
        vent_ref, _ = case_type(core_only=core_only, suppressed=("VENT-UP",), profile=profile).run()
        map_ref, _ = case_type(core_only=core_only, suppressed=("MAP-LOWER",), profile=profile).run()
    panels = {key: deepcopy(panel) for key, panel in PANELS.items() if not core_only or key in CORE}
    for index, frame in enumerate(frames):
        vent = vent_ref[index] if index < len(vent_ref) else {}
        pressure = map_ref[index] if index < len(map_ref) else {}
        frame["ref_etco2"] = vent.get("etco2")
        frame["ref_map"] = pressure.get("map_cuff")
    for panel in panels.values():
        for config in [panel["main"], *panel["aux"]]:
            fit_axis(config, frames)
    dt = DT
    timing = {
        "induction": INDUCTION, "airway": AIRWAY, "incision": INCISION,
        "insufflation": INSUFFLATE, "gas_release": RELEASE, "closure_end": EMERGENCE,
        "recovery_start": next((event["t"] for event in events if event["rule"] == "NMB-READY"), None),
        "end": frames[-1]["t"] if frames else 0,
    }
    profile_label = f"{profile.age:g} years · {profile.sex} PK set · {profile.weight:g} kg · {profile.height:g} cm"
    for event in events:
        delay, fields = panels[event["loop"]]["response"]
        frame = frames[min((event["t"] + delay) // dt, len(frames) - 1)]
        values = [f"{label} {format_value(frame[key], unit, digits)}" for key, label, unit, digits in fields
                  if frame[key] is not None]
        event["followup_t"] = frame["t"] if values else None
        event["followup"] = " · ".join(values) if values else None
    rules = {rule.id: {name: getattr(rule, name) for name in
             ("loop", "phase", "label", "trigger", "action", "reassess", "basis", "sources")}
             for rule in RULES if rule.loop in panels}
    case = {"name": f"{profile.urgency.title()} laparoscopic cholecystectomy", "core": core_only, "frames": frames,
            "events": events, "panels": panels, "rules": rules, "sources": SOURCES, "dt": dt,
            "profile": asdict(profile), "profile_label": profile_label, "ranges": RANGES,
            "timing": timing, "editable": editable,
            "acronyms": ACRONYMS, "source_labels": SOURCE_LABELS, "postponed": postponed,
            "aspiration_flags": flags, "trace_units": TRACE_UNITS}
    payload = json.dumps(case, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    template = Path(__file__).with_name("replay.html")
    (out / "replay.html").write_text(template.read_text(encoding="utf-8").replace("/* CASE_DATA */", payload),
                                    encoding="utf-8")
    if postponed:
        plot = ('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="140" '
                'role="img" aria-label="Surgery postponed for aspiration risk">'
                '<text x="24" y="54" font-family="sans-serif" font-size="23">Surgery postponed for aspiration risk</text>'
                '<text x="24" y="94" font-family="sans-serif" font-size="17">No simulation was run and no actions were taken.</text></svg>')
    else:
        plot = render_static(frames, events, panels, timing, profile_label)
    (out / "plots.svg").write_text(plot, encoding="utf-8")
    write_csv(out / "trace.csv", frames, TRACE_UNITS)
    write_csv(out / "actions.csv", events, ACTION_UNITS)

    transcript = ["# Timestamped case transcript", "",
                  f"{profile_label}. Resting MAP {profile.baseline_map:g} mmHg and HR {profile.baseline_hr:g} beats/min.",
                  f"Surgical urgency: {profile.urgency}. Fasting: {profile.fasting_hours:g} h.",
                  f"Reflux reported: {'yes' if profile.reflux else 'no'}. Aspiration risk reported: {'yes' if profile.aspiration_risk else 'no'}.",
                  f"Family history of heart failure reported: {'yes' if profile.family_hf else 'no'}."]
    if flags:
        transcript.extend(("", "Pre-op review flags: " + ". ".join(flags) + "."))
    if postponed:
        transcript.extend(("", "**Surgery was postponed for aspiration risk.**",
                           "No simulation was run and no actions were taken."))
    else:
        recovery_start = timing["recovery_start"]
        recovery = f"{clock(recovery_start)}–{clock(timing['end'])}" if recovery_start is not None else "outside this run"
        if flags:
            transcript.extend(("", "The urgent teaching case proceeded after the aspiration precautions review was recorded."))
        transcript.extend((
            f"Induction {clock(INDUCTION)}–{clock(AIRWAY)}. Surgery {clock(INCISION)}–{clock(EMERGENCE)}. Recovery {recovery}.", "",
            "Readings are sampled before each command. Infusion amounts are for the following 10 seconds.",
            "The follow-up column shows a later sample from the integrated case, with any intervening actions.", "",
            "| Time | Phase | Loop | Rule | Observed | Applied action | Later sample |",
            "|---|---|---|---|---|---|---|",
        ))
        for event in events:
            later = f'{clock(event["followup_t"])} · {event["followup"]}' if event["followup"] else "—"
            transcript.append(f'| {clock(event["t"])} | {event["stage"]} | {panels[event["loop"]]["name"]} | '
                              f'{rules[event["rule"]]["label"]} | {event["observed"]} | {event["action"]} | {later} |')
    (out / "transcript.md").write_text("\n".join(transcript) + "\n", encoding="utf-8")

    variables = ["# Variables and units", "", "## Pre-op profile", "",
                 "| Variable | Unit or values |", "|---|---|"]
    variables.extend(f"| {label} | {unit} |" for label, unit, *_ in RANGES.values())
    variables.extend((
        "| Sex used by the PK model | female / male parameter set |",
        "| Surgical urgency | elective / urgent |",
        "| Reflux, aspiration risk, family history of heart failure | yes/no |",
    ))
    for title, entries in (("Trace CSV", TRACE_UNITS), ("Actions CSV", ACTION_UNITS)):
        variables.extend(("", f"## {title}", "", "| Column | Unit or values |", "|---|---|"))
        variables.extend(f"| `{name}` | {unit} |" for name, unit in entries.items())
    (out / "variables.md").write_text("\n".join(variables) + "\n", encoding="utf-8")
    decision_table = ["# Executable decision table", "",
                      "Rules are grouped by the panel that shows the main response."]
    for loop, panel in panels.items():
        decision_table.extend((
            "", f'## {panel["name"]}', "", panel["rule_outputs"] + ".", "",
            "| Rule | Action | Reassess | When | Evidence and model choices |",
            "|---|---|---|---|---|",
        ))
        for rule in rules.values():
            if rule["loop"] == loop:
                links = ", ".join(f"[{SOURCE_LABELS[key]}](#source-{key.lower()})" for key in rule["sources"])
                decision_table.append(f'| {rule["label"]} | {rule["action"]} | {rule["reassess"]} | '
                                      f'{rule["trigger"]} | {rule["basis"]} {links} |')
    decision_table.extend(("", "## Acronyms and abbreviations", ""))
    decision_table.extend(f"- **{term}** — {definition}" for term, definition in ACRONYMS.items())
    decision_table.extend(("", "## Sources", ""))
    for key, (title, url, notes) in SOURCES.items():
        decision_table.extend((f'<a id="source-{key.lower()}"></a>', "", f"### {title}", "", f"{notes} [Read source]({url})", ""))
    (out / "decision_table.md").write_text("\n".join(decision_table), encoding="utf-8")
    print(f"Wrote {len(frames)} observations, {len(events)} events, and {len(panels)} loops to {out}")
