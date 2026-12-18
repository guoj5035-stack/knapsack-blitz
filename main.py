"""Exact 0/1 knapsack batch solver (make.fun program/v1).

Reads the batch from /input/<id>.in and writes one answer per line to
/output/<id>.out.  When /input is absent (local sample checks) it falls
back to stdin/stdout.

Method per instance, chosen from the instance's shape:
  * trivial cases (nothing fits, everything fits, identical items);
  * subset-sum instances with a small scaled capacity: bitset DP on a
    Python int (shift/or in C);
  * instances whose value/weight ratios are all nearly equal (subset
    sum, profit ceiling, similar weights): meet in the middle, each
    half enumerated as packed (weight, value) integers, one half
    reduced to its Pareto frontier and joined by binary search;
  * everything else: branch and bound over items sorted by decreasing
    value/weight ratio, pruned by the fractional (LP) bound, with a
    node budget after which it falls back to meet in the middle so the
    worst case stays bounded.
All arithmetic on weights/values is exact integer arithmetic; floats
are used only for the ratio ordering (verified exactly afterwards)
and for the LP bound, with a safety margin of 1 when pruning.
"""

import os
import sys
from bisect import bisect_right
from itertools import accumulate
from math import gcd

RATIO_SPREAD_TIGHT = 0.12
BITSET_MAX_CAPACITY = 4000000


def mitm(items, capacity):
    """Exact meet in the middle. items: list of (w, v), all w <= capacity."""
    # Heaviest first: the first half then prunes hardest during
    # enumeration, and over-capacity codes are dropped as they form
    # instead of after the full 2**(n/2) list is built.
    items = sorted(items, reverse=True)
    total_v = 0
    for _, v in items:
        total_v += v
    shift = total_v.bit_length() or 1
    mask = (1 << shift) - 1
    limit = (capacity << shift) | mask
    half = len(items) // 2
    halves = []
    for part in (items[:half], items[half:]):
        codes = [0]
        for w, v in part:
            code = (w << shift) | v
            codes += [c + code for c in codes if c + code <= limit]
        halves.append(codes)
    small, big = halves
    # Reduce the larger half to its Pareto frontier: sort by weight
    # (packed code order), keep codes whose value is a new maximum.
    big.sort()
    values = [c & mask for c in big]
    running = list(accumulate(values, max))
    frontier = [
        c
        for c, v, m, prev in zip(big, values, running, [-1] + running[:-1])
        if v == m and m > prev
    ]
    f_weights = [c >> shift for c in frontier]
    f_values = [c & mask for c in frontier]
    search = bisect_right
    return max(
        (c & mask) + f_values[search(f_weights, capacity - (c >> shift)) - 1]
        for c in small
    )


def branch_and_bound(items, capacity):
    """Exact branch and bound; returns None if the node budget runs out."""
    order = sorted(items, key=lambda item: item[1] / item[0], reverse=True)
    n = len(order)
    # The float ratio order must be the exact ratio order, otherwise the
    # fractional fill below is not an upper bound.  Adjacent checks with
    # cross-multiplication prove the order; on any inversion, re-sort
    # with an exact comparator.
    for i in range(n - 1):
        w1, v1 = order[i]
        w2, v2 = order[i + 1]
        if v1 * w2 < v2 * w1:
            from functools import cmp_to_key

            order.sort(
                key=cmp_to_key(
                    lambda a, b: (b[1] * a[0] > a[1] * b[0])
                    - (b[1] * a[0] < a[1] * b[0])
                )
            )
            break
    weights = [item[0] for item in order]
    values = [item[1] for item in order]
    pref_w = [0] * (n + 1)
    pref_v = [0] * (n + 1)
    for i in range(n):
        pref_w[i + 1] = pref_w[i] + weights[i]
        pref_v[i + 1] = pref_v[i] + values[i]

    # Incumbent: greedy by ratio (skipping what no longer fits), and the
    # most valuable single item.
    best = 0
    room = capacity
    for w, v in order:
        if w <= room:
            room -= w
            best += v
    for w, v in order:
        if v > best:
            best = v

    search = bisect_right
    # Budget roughly the cost of the meet-in-the-middle fallback, so a
    # failed branch-and-bound attempt never dominates the total.
    budget = min(20000, max(6000, 1 << (n // 2)))
    nodes = 0
    stack = [(0, capacity, 0)]
    while stack:
        i, room, value = stack.pop()
        nodes += 1
        if nodes > budget:
            return None
        if value > best:
            best = value
        if i >= n:
            continue
        # Fractional bound: take whole items from i while they fit, then
        # a fraction of the next one.  The float term errs by far less
        # than 1 at these magnitudes, so prune only with a margin of 1.
        end = search(pref_w, pref_w[i] + room, i + 1, n + 1) - 1
        bound = value + (pref_v[end] - pref_v[i])
        if end < n:
            bound += (room - (pref_w[end] - pref_w[i])) * values[end] / weights[end]
        if bound <= best:
            # The float term errs by far less than 1 at these magnitudes,
            # so the true fractional bound is below best + 1 and no
            # integer solution in this branch beats the incumbent.
            continue
        stack.append((i + 1, room, value))
        w = weights[i]
        if w <= room:
            stack.append((i + 1, room - w, value + values[i]))
    return best


def solve_instance(capacity, items):
    """items: list of (w, v) as read; returns the exact optimum value."""
    # Zero-weight items with positive value are always taken; keeping
    # them out of `fitting` also avoids a division by zero below.
    base = 0
    fitting = []
    for w, v in items:
        if w == 0:
            if v > 0 and capacity >= 0:
                base += v
        elif w <= capacity:
            fitting.append((w, v))
    if not fitting:
        return base
    total_w = 0
    total_v = 0
    ratio_min = None
    ratio_max = None
    subset_sum = True
    weight_gcd = 0
    first_w, first_v = fitting[0]
    identical = True
    ceiling_like = True
    for w, v in fitting:
        total_w += w
        total_v += v
        ratio = v / w
        if ratio_min is None or ratio < ratio_min:
            ratio_min = ratio
        if ratio_max is None or ratio > ratio_max:
            ratio_max = ratio
        if v != w:
            subset_sum = False
        weight_gcd = gcd(weight_gcd, w)
        if w != first_w or v != first_v:
            identical = False
        if not 0 <= v - w <= 2:
            ceiling_like = False
    if total_w <= capacity:
        return base + total_v
    if identical:
        return base + min(len(fitting), capacity // first_w) * first_v
    if subset_sum:
        scaled = capacity // weight_gcd
        if scaled <= BITSET_MAX_CAPACITY:
            bits = 1
            for w, _ in fitting:
                bits |= bits << (w // weight_gcd)
            bits &= (1 << (scaled + 1)) - 1
            return base + (bits.bit_length() - 1) * weight_gcd
        return base + mitm(fitting, capacity)
    if ratio_max - ratio_min < RATIO_SPREAD_TIGHT and len(fitting) <= 30:
        return base + mitm(fitting, capacity)
    # Profit-ceiling instances (v - w in {0, 1, 2}) have a weak LP
    # bound: branch and bound burns its whole node budget and falls
    # back to meet in the middle anyway, so go there directly.
    if ceiling_like:
        return base + mitm(fitting, capacity)
    answer = branch_and_bound(fitting, capacity)
    if answer is None:
        answer = mitm(fitting, capacity)
    return base + answer


def solve(data):
    try:
        numbers = list(map(int, data.removeprefix(b"\xef\xbb\xbf").split()))
    except ValueError:
        return ""
    if not numbers or numbers[0] <= 0:
        return ""
    numbers[0] = min(numbers[0], 100000)
    pos = 1
    out = []
    for i in range(numbers[0]):
        if pos + 1 >= len(numbers):
            out.extend(["0"] * (numbers[0] - i))
            break
        n, capacity = numbers[pos], numbers[pos + 1]
        pos += 2
        if n < 0 or pos + 2 * n > len(numbers):
            out.extend(["0"] * (numbers[0] - i))
            break
        items = []
        for _ in range(n):
            items.append((numbers[pos], numbers[pos + 1]))
            pos += 2
        out.append(str(solve_instance(capacity, items)))
    return "\n".join(out) + "\n"


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = os.listdir(input_dir)
    except OSError:
        names = []
    inputs = [name for name in names if name.endswith(".in")]
    if inputs:
        name = inputs[0]
        with open(os.path.join(input_dir, name), "rb") as handle:
            data = handle.read()
        result = solve(data)
        os.makedirs(output_dir, exist_ok=True)
        with open(os.path.join(output_dir, name[:-3] + ".out"), "w") as handle:
            handle.write(result)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
