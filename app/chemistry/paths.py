"""Bounded reverse search over directed reaction records, without generating reactions."""
from __future__ import annotations

from collections import defaultdict, deque
from decimal import Decimal
from unicodedata import normalize

from app.chemistry.constraints import MISSING, evaluate_constraints, yield_range

MAX_EXPANSIONS = 12_000
MAX_PATHS = 600
PLACEHOLDERS = MISSING | {"?", "？", "未知产物", "未知反应物", "未识别", "未标明", "null", "none"}


def compound(value):
    """Only normalize spaces and canonical Unicode. Case may encode structure."""
    if not isinstance(value, str):
        return ""
    value = normalize("NFC", " ".join(value.split()))
    return "" if value.casefold() in PLACEHOLDERS else value


def trace(records, target, start, max_hops, *, splice_points=None, paper_ids=None):
    """Follow a single material through 2..max_hops records. Other inputs stay explicit."""
    incoming = defaultdict(list)
    for rid, record in records.items():
        for product in record["products"]:
            if product not in record["reactants"]:
                incoming[product].append(rid)
    queue = deque([((target,), ())])
    paths = []
    visited = 0
    direct = set()
    frontier = set()
    while queue:
        names, ids = queue.popleft()
        for rid in incoming.get(names[0], ()):
            visited += 1
            if visited > MAX_EXPANSIONS:
                return paths, direct, frontier, True
            if rid in ids:
                continue
            # The current record must not consume a later product, or already
            # produce it as a co-product. Either case creates a spurious detour.
            row = records[rid]
            # Search in reverse: start in B, switch once at an allowed name,
            # then stay in A. Apply this before candidate caps and ranking.
            if paper_ids is not None:
                # Reverse search starts in the suffix paper. After the first
                # change of paper the prefix is fixed for the entire branch.
                if ids and paper_ids[rid] != paper_ids[ids[0]]:
                    if paper_ids[ids[0]] != paper_ids[ids[-1]] or names[0] not in splice_points:
                        continue
                complete = bool(ids) and paper_ids[rid] != paper_ids[ids[-1]]
            elif splice_points is not None:
                complete = row["side"] == "A"
                next_side = records[ids[0]]["side"] if ids else None
                if row["side"] == "A":
                    if not ids or (next_side == "B" and names[0] not in splice_points):
                        continue
                elif next_side == "A":
                    continue
            downstream = names[1:]
            if any(name in row["products"] or name in row["reactants"] for name in downstream):
                continue
            for precursor in row["reactants"]:
                visited += 1
                if visited > MAX_EXPANSIONS:
                    return paths, direct, frontier, True
                if precursor in names:
                    continue
                if not ids:
                    frontier.add(precursor)
                chain, steps = (precursor, *names), (rid, *ids)
                if not start or precursor == start:
                    if len(steps) == 1:
                        direct.add(rid)
                    elif splice_points is None or complete:
                        if len(paths) >= MAX_PATHS:
                            return paths, direct, frontier, True
                        paths.append((chain, steps))
                    if start:
                        continue
                if len(steps) < max_hops and precursor in incoming:
                    queue.append((chain, steps))
    return paths, direct, frontier, False


def overall_yield(segments):
    """Use decimal arithmetic for threshold checks. Never fill an unknown with 100%."""
    low = high = Decimal(100)
    for row in segments:
        interval = yield_range(row.get("yield_"))
        if not interval or len(row["products"]) != 1 or row.get("ambiguous_yield"):
            return None
        low *= Decimal(str(interval[0])) / 100
        high *= Decimal(str(interval[1])) / 100
    return float(low), float(high)


def status_of(checks):
    statuses = {c["status"] for c in checks}
    if "conflict" in statuses:
        return "conflict"
    if "unknown" in statuses:
        return "unknown"
    return "met" if statuses else "unfiltered"


def rank_paths(records, paths, filters, top_n):
    limits = {key: value for key, value in filters.items() if key != "min_yield"}
    checks_by_id = {}
    candidates = []
    for names, ids in paths:
        segments = []
        checks = []
        for index, rid in enumerate(ids):
            record = records[rid]
            if rid not in checks_by_id:
                checks_by_id[rid] = evaluate_constraints(record, limits)["checks"]
            segment_checks = checks_by_id[rid]
            if "stock_inputs" in filters:
                # The incoming intermediate is produced by the previous record;
                # only the first input and co-reactants need stock.
                external = [n for n in record["reactants"] if not index or n != names[index]]
                missing = [n for n in external if n not in filters["stock_inputs"]]
                segment_checks = [*segment_checks, {
                    "key": "stock_inputs", "requirement": "外部原料有库存",
                    "record": ("缺少：" + "、".join(missing)) if missing else ("、".join(external) or "由上段提供"),
                    "status": "conflict" if missing else "met",
                }]
            checks.extend(segment_checks)
            segments.append({
                **record, "input": names[index], "output": names[index + 1],
                "other_inputs": [s for s in record["reactants"] if s != names[index]],
                "checks": segment_checks, "status": status_of(segment_checks),
            })
        bounds = overall_yield(segments)
        threshold = filters.get("min_yield")
        total_status = None
        if threshold is not None:
            if not bounds or bounds[0] < threshold <= bounds[1]:
                total_status = "unknown"
            else:
                total_status = "met" if bounds[0] >= threshold else "conflict"
            checks.append({"status": total_status})
        candidates.append({
            "compounds": names, "segments": segments, "yield_range": bounds,
            "contains_example": any(s.get("simulated") for s in segments),
            "yield_status": total_status, "status": status_of(checks),
            "conflicts": sum(c["status"] == "conflict" for c in checks),
            "unknowns": sum(c["status"] == "unknown" for c in checks),
        })

    # Prefer fewer breaches, then fewer unknowns, fewer records and higher lower bound.
    candidates.sort(key=lambda c: (
        c["conflicts"], c["unknowns"], len(c["segments"]),
        -(c["yield_range"][0] if c["yield_range"] else -1),
        tuple(s["id"] for s in c["segments"]), c["compounds"],
    ))
    return candidates[:top_n]
