#!/usr/bin/env python3
"""Sample screened aesthetic options from product-specific design directions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


AESTHETIC_AXES = {"palette", "typography", "surfaces", "shape", "density", "motif"}
VISUAL_FAMILIES = ("light-chromatic", "dark-chromatic", "split-contrast", "dark-neutral", "light-neutral")


def sample_families(products, seed, families=VISUAL_FAMILIES):
    """Draw distinct large-area treatments across products before repeating a family."""
    if not products or len(set(products)) != len(products):
        raise ValueError("Provide unique product identities.")
    if not families or len(set(families)) != len(families) or set(families) - set(VISUAL_FAMILIES):
        raise ValueError("Provide screened visual families.")
    order = sorted(families, key=lambda family: sha256(json.dumps([seed, family]).encode()).digest())
    return {product: order[index % len(order)] for index, product in enumerate(sorted(products))}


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
    parser.add_argument("brief", type=Path, nargs="?")
    parser.add_argument("--product", action="append", help="Product identity for a visual-family draw; repeat for a cohort")
    parser.add_argument("--family", action="append", choices=VISUAL_FAMILIES, help="Screened visual family; repeat for the allowed set")
    parser.add_argument("--seed", required=True, help="Stable product identity or exploration seed")
    args = parser.parse_args()
    try:
        if args.product and args.brief:
            parser.error("Use a brief or product identities for a visual-family draw.")
        if args.product:
            result = sample_families(args.product, args.seed, args.family or VISUAL_FAMILIES)
        elif args.brief and not args.family:
            result = sample(json.loads(args.brief.read_text(encoding="utf-8")), args.seed)
        else:
            parser.error("Provide a brief or product identities.")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
