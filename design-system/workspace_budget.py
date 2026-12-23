#!/usr/bin/env python3
"""Estimate a content-fit workspace height from rendered column measurements."""
import argparse
import json
import math


def estimate_workspace_budget(available_height, columns):
    """Columns contain measured (height, unassigned internal gap) pairs in CSS pixels."""
    columns = list(columns)
    values = [available_height, *(value for column in columns for value in column)]
    if not columns or any(not math.isfinite(value) or value < 0 for value in values):
        raise ValueError('Provide a nonnegative, finite available height and at least one measured column.')
    # Preserve ordinary group spacing. Discount only the large unassigned part
    # of each column; a deliberately allocated detail or scroll region is useful.
    useful = [max(0, height - max(0, gap - 16)) for height, gap in columns]
    reference = min(available_height, max(useful))
    return {
        'viewport_ceiling_px': round(available_height),
        'measured_short_column_heights_px': [round(height) for height, _ in columns],
        'estimated_useful_column_heights_px': [round(height) for height in useful],
        'content_fit_reference_px': round(reference),
        'suggested_upper_bound_px': round(min(available_height, reference + 32)),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--available-height', type=float, required=True,
                        help='Viewport height minus the workspace top and desired bottom inset')
    parser.add_argument('--column', action='append', nargs=2, type=float, required=True,
                        metavar=('HEIGHT', 'UNASSIGNED_GAP'), help='Repeat for each related column in its short-data state')
    args = parser.parse_args(argv)
    try:
        result = estimate_workspace_budget(args.available_height, args.column)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
