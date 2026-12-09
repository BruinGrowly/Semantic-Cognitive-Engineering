"""Render the portable activation from the machine-readable specification."""

import argparse
import json
from pathlib import Path


def render(spec, *, include_routing=False, hidden_edges=()):
    lines = [
        "# " + spec["name"],
        "",
        spec["activation"],
        "",
        spec["entry"],
        "",
    ]
    for operation in spec["operations"]:
        lines.append(f'- **{operation["id"].capitalize()}**. {operation["instruction"]}')
    if include_routing:
        lines.extend(["", "## When to continue", ""])
        for route in spec["routing"]:
            source, target, when = route["from"], route["to"], route["when"]
            if (source, target) in hidden_edges:
                lines.append(f"- Pause to review the current decision and any outstanding evidence when {when}.")
            else:
                lines.append(f"- Move from **{source}** to **{target}** when {when}.")
    lines.extend(["", spec["stop"], ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--routing", action="store_true", help="include the explicit conditional handoffs")
    args = parser.parse_args()
    path = Path(__file__).with_name("sce-demonstrator-v0.1.json")
    spec = json.loads(path.read_text(encoding="utf-8"))
    print(render(spec, include_routing=args.routing), end="")


if __name__ == "__main__":
    main()

