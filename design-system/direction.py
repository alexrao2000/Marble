#!/usr/bin/env python3
"""Sample screened aesthetic options from product-specific design directions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


AESTHETIC_AXES = {"palette", "typography", "surfaces", "shape", "density", "motif"}


def sample(brief, seed):
    """Choose one option per axis while preserving each direction's reasoning."""
    if not isinstance(brief, dict):
        raise ValueError("A design brief must be an object.")
    directions = brief.get("directions")
    if not isinstance(directions, list) or len(directions) < 2:
        raise ValueError("Provide at least two product-specific design directions.")
    intent = brief.get("intent")
    constraints = brief.get("constraints")
    if not isinstance(intent, str) or not intent.strip():
        raise ValueError("Describe the product's intent.")
    if not isinstance(constraints, list) or not constraints or not all(
        isinstance(item, str) and item.strip() for item in constraints
    ):
        raise ValueError("Describe the fixed design constraints.")
    candidates = []
    names = set()
    for direction in directions:
        if not isinstance(direction, dict):
            raise ValueError("Every direction must be an object.")
        name, reason, interaction = (direction.get(key) for key in ("name", "reason", "interaction"))
        if not all(isinstance(value, str) and value.strip() for value in (name, reason, interaction)):
            raise ValueError("Every direction needs a name, reason and interaction concept.")
        if name in names:
            raise ValueError("Direction names must be unique.")
        names.add(name)
        choices = direction.get("choices")
        if not isinstance(choices, dict) or not choices or choices.keys() - AESTHETIC_AXES:
            raise ValueError("Choices must describe supported aesthetic axes.")
        profile = {}
        for axis, options in choices.items():
            if not isinstance(options, list) or not options or not all(
                isinstance(option, str) and option.strip() for option in options
            ):
                raise ValueError(f"{axis} needs a nonempty list of aesthetic options.")
            key = json.dumps([seed, name, axis], ensure_ascii=False).encode()
            index = int.from_bytes(sha256(key).digest(), "big") % len(options)
            profile[axis] = options[index]
        candidates.append({"name": name, "reason": reason, "interaction": interaction, "aesthetics": profile})
    return {"intent": intent, "constraints": constraints, "seed": seed, "candidates": candidates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--seed", required=True, help="Stable product identity or exploration seed")
    args = parser.parse_args()
    try:
        result = sample(json.loads(args.brief.read_text(encoding="utf-8")), args.seed)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
