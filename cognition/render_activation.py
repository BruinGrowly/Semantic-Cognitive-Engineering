"""Render the portable activation from the machine-readable specification."""

import json
from pathlib import Path


def render(spec):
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
    lines.extend(["", spec["stop"], ""])
    return "\n".join(lines)


def main():
    path = Path(__file__).with_name("sce-demonstrator-v0.1.json")
    spec = json.loads(path.read_text(encoding="utf-8"))
    print(render(spec), end="")


if __name__ == "__main__":
    main()

