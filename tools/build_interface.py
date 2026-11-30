#!/usr/bin/env python3
"""Build the native NetLogo widget section; all coordinates are pixel-based."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "FlockLab.nlogo"
MARKER = "@#$#@#$#@"


def button(x, y, width, height, label, command, forever=False):
    return "\n".join(["BUTTON", str(x), str(y), str(x + width), str(y + height), label,
        command, "T" if forever else "NIL", "1", "T", "OBSERVER", "NIL", "NIL", "NIL", "NIL",
        "0" if forever else "1", ""])


def slider(name, y, low, high, default, step, units="", x=10, width=225):
    return "\n".join(["SLIDER", str(x), str(y), str(x + width), str(y + 33), name, name,
        str(low), str(high), str(default), str(step), "1", units or "NIL", "HORIZONTAL", ""])


def switch(name, x, y, initial=False, width=225):
    return "\n".join(["SWITCH", str(x), str(y), str(x + width), str(y + 33), name, name,
        "1" if initial else "0", "1", "-1000", ""])


def chooser(name, y, options, selected, x=10, width=225):
    return "\n".join(["CHOOSER", str(x), str(y), str(x + width), str(y + 45), name, name,
        " ".join(str(value) for value in options), str(selected), ""])


def monitor(x, y, width, height, label, reporter):
    return "\n".join(["MONITOR", str(x), str(y), str(x + width), str(y + height), label,
        reporter, "2", "1", "11", ""])


def plot(x, y, right, bottom, title, x_label, y_label, ymax, pens):
    pen_lines = [f'"{name}" 1.0 0 {color} true "" "plot {reporter}"' for name, color, reporter in pens]
    return "\n".join(["PLOT", str(x), str(y), str(right), str(bottom), title, x_label, y_label,
        "0.0", "100.0", "0.0", str(ymax), "true", "true" if len(pens) > 1 else "false", '"" ""', "PENS"] + pen_lines + [""])


def build_interface():
    widgets = []
    widgets.append("\n".join(["GRAPHICS-WINDOW", "250", "10", "820", "520", "-1", "-1", "4.6",
        "1", "10", "1", "1", "1", "0", "0", "0", "1", "-60", "60", "-38", "38",
        "1", "1", "1", "ticks", "30.0", ""]))
    widgets.extend([
        button(10, 10, 72, 28, "SETUP", "setup"),
        button(87, 10, 72, 28, "GO", "go", forever=True),
        button(164, 10, 71, 28, "STEP", "go"),
        button(10, 42, 72, 27, "BALANCED", "apply-balanced"),
        button(87, 42, 68, 27, "CLOSE", "apply-close"),
        button(160, 42, 75, 27, "LOOSE", "apply-loose"),
        button(10, 74, 225, 27, "MANUAL HANDOVER (5 LEADERS)", "manual-handover"),
        slider("population", 107, 30, 300, 140, 1, "birds"),
        slider("seed-value", 141, -100000, 100000, 2025, 1, "seed"),
        slider("max-speed", 175, 0.5, 8, 3.5, 0.1, "units/s"),
        slider("max-acceleration", 209, 0.1, 10, 4, 0.1, "units/s²"),
        slider("separation-weight", 243, 0, 5, 1.8, 0.1, "weight"),
        slider("alignment-weight", 277, 0, 5, 1.0, 0.1, "weight"),
        slider("cohesion-weight", 311, 0, 5, 0.8, 0.1, "weight"),
        slider("leader-weight", 345, 0, 5, 1.4, 0.1, "weight"),
        slider("perception-radius", 379, 1, 20, 9, 0.5, "units"),
        slider("formation-radius", 413, 1, 20, 6, 0.5, "units"),
        slider("noise-amplitude", 447, 0, 1, 0.08, 0.01, "units/s²"),
        chooser("handover-interval-seconds", 390, [5, 15, 30], 1, x=250, width=270),
        slider("warmup-seconds", 445, 0, 120, 20, 1, "seconds", x=250, width=270),
        slider("promotion-bird-id", 390, 0, 300, 5, 1, "bird ID", x=535, width=285),
        slider("promotion-role", 440, 0, 4, 0, 1, "role 0–4", x=535, width=285),
        switch("auto-handover?", 250, 490, width=270),
        button(535, 490, 285, 33, "PROMOTE BIRD TO ROLE", "promote-selected-bird"),
        "\n".join(["INPUTBOX", "250", "540", "520", "597", "export-prefix", "flocklab-run", "1", "0", "String", ""]),
        button(250, 605, 270, 33, "EXPORT FULL CSV (NO OVERWRITE)", "export-history"),
        monitor(840, 10, 210, 37, "Global alignment (0–1)", "global-alignment"),
        monitor(1060, 10, 220, 37, "Within-group alignment", "within-group-alignment"),
        monitor(840, 51, 210, 37, "Follower → leader distance", "assigned-leader-distance"),
        monitor(1060, 51, 220, 37, "Average speed", "average-speed"),
        monitor(840, 92, 210, 37, "Leader count", "leader-count"),
        monitor(1060, 92, 220, 37, "Handover count", "handover-count"),
        monitor(840, 133, 210, 37, "Simulation time (s)", "simulation-time"),
        monitor(1060, 133, 220, 37, "Latest recovery state", "recovery-status"),
        monitor(840, 174, 440, 37, "Recovery time (s; -1 if n/a)", "recovery-time"),
        plot(840, 218, 1280, 440, "Heading alignment (global vs group)", "Ticks", "Alignment", 1,
             [("global", -2674135, "global-alignment"), ("within-group", -10899396, "within-group-alignment")]),
        plot(840, 450, 1280, 672, "Mean assigned-leader distance", "Ticks", "Distance", 100,
             [("distance", -13345367, "assigned-leader-distance")]),
    ])
    return "\n".join(widgets)


def main():
    text = MODEL.read_text(encoding="utf-8")
    parts = text.split(MARKER)
    if len(parts) != 12:
        raise SystemExit(f"Expected 12 classic .nlogo sections, found {len(parts)}")
    parts[1] = "\n" + build_interface() + "\n"
    info = ROOT / "Info.md"
    if info.is_file():
        parts[2] = "\n" + info.read_text(encoding="utf-8") + "\n"
    MODEL.write_text(MARKER.join(parts), encoding="utf-8")
    print(f"Wrote native interface in {MODEL} ({len(build_interface().splitlines())} widget lines)")


if __name__ == "__main__":
    main()
