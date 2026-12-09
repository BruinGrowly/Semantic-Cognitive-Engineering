"""Build the Phase 2 instruction conditions from the existing public spec."""

import argparse
import json
from pathlib import Path

if __package__:
    from .render_activation import render
else:
    from render_activation import render


PUBLIC = Path(__file__).resolve().parents[1]
CONDITIONS = PUBLIC / "experiments/configurations"
VARIANTS = {
    "H": {("analyse", "inquire"), ("inquire", "analyse")},
    "V": {("integrate", "retain"), ("integrate", "understand")},
}


def build(spec, control, common):
    routes = [(route["from"], route["to"]) for route in spec["routing"]]
    edges = set(routes)
    operations = {operation["id"] for operation in spec["operations"]}
    if len(edges) != len(routes) or any(source not in operations or target not in operations for source, target in edges):
        raise ValueError("the routing graph has repeated edges or unknown operations")
    if any(not hidden <= edges for hidden in VARIANTS.values()):
        raise ValueError("an ablation no longer matches the specification")
    if not control.strip():
        raise ValueError("the conventional procedure must be non-empty")
    return {
        "version": "composition-v0.2-proposed",
        "conditions": {
            "O": render(spec),
            "R": render(spec, include_routing=True),
            **{name: render(spec, include_routing=True, hidden_edges=hidden) for name, hidden in VARIANTS.items()},
            "B": control.rstrip() + "\n",
        },
        "common": common,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=CONDITIONS / "composition-control.md",
                        help="strong conventional procedure chosen before collection")
    args = parser.parse_args()
    spec = json.loads((PUBLIC / "cognition/sce-demonstrator-v0.1.json").read_text(encoding="utf-8"))
    pilot = json.loads((CONDITIONS / "pilot-v0.1.json").read_text(encoding="utf-8"))
    config = build(spec, args.control.read_text(encoding="utf-8"), pilot["common"])
    print(json.dumps(config, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
