"""Document-aware joins over recorded steps; no inferred reactions or structure matching."""
from __future__ import annotations

from collections import defaultdict
import re

from app.chemistry.paths import compound, rank_paths, trace


class SpliceError(ValueError):
    pass


# Labels like "compound 1a" are only meaningful within their own paper.
_LOCAL_LABEL = re.compile(
    r"(?:(?:compound|intermediate|product|substrate|化合物|中间体|产物|原料)\s*[-:#.]?\s*"
    r"(?:[a-z]{1,3}|[ivxlcdm]+|[一二三四五六七八九十甲乙丙丁]+|\d+[a-z]{0,3})|"
    r"[Ⅰ-ⅿ]+|[a-z]?\d{1,4}[a-z]{0,3}|[a-z]|[ivxlcdm]{2,})", re.I)


def transferable(name):
    return bool(compound(name)) and not _LOCAL_LABEL.fullmatch(name.strip(" ()（）[]"))


def examples():
    """Two intentionally abstract, independent papers for the splice demonstration only."""
    records = {}
    for letter, names, yields in [
        ("甲", ["原料甲", "桥接前体", "核心中间体", "产物甲"], [90, 80, 65]),
        ("乙", ["原料乙", "桥接前体", "核心中间体", "后段前体", "产物乙"], [68, 70, 85, 90]),
    ]:
        for page, (a, b, y) in enumerate(zip(names, names[1:], yields), 1):
            rid = len(records) + 1
            records[rid] = {
                "id": rid, "reactants": [a], "products": [b], "yield_": f"{y}%",
                "conditions_summary": [], "simulated": True, "source_page": page,
                "source_file": f"模拟论文{letter}", "literature_title": f"模拟论文{letter}（非真实文献）",
                "example_key": "demo:a" if letter == "甲" else "demo:b",
            }
    return records


def group_sources(records, *, example=False):
    """Prefer DOI over file identity; a Scheme number or a title alone is not a paper."""
    papers = {}
    file_dois = defaultdict(set)
    identities = {}
    for rid, row in records.items():
        if not example and (row.get("simulated") or row.get("ambiguous_source")):
            continue
        doi = str(row.get("literature_doi") or "").strip().casefold()
        doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi).rstrip(".,;")
        if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
            doi = ""
        file = compound(row.get("source_file"))
        digest = row.get("source_sha256")
        doc = "pdf:" + digest if digest else ("file:" + file if file else "")
        identities[rid] = (doc, doi, file)
        if doc and doi:
            file_dois[doc].add(doi)

    for rid, (doc, doi, file) in identities.items():
        row = records[rid]
        # A collection with multiple citations cannot identify rows missing a DOI.
        # Do not assign an uncited row a DOI borrowed from another reaction.
        if not example and not doi and (not doc or file_dois[doc]):
            continue
        key = row["example_key"] if example else ("doi:" + doi if doi else doc)
        paper = papers.setdefault(key, {
            "id": key, "title": compound(row.get("literature_title")) or file or doi or key[:16],
            "file": file, "doi": doi, "records": [],
        })
        paper["records"].append(rid)
    return papers


def catalogue(records, papers):
    result = []
    for paper in papers.values():
        rows = [records[rid] for rid in paper["records"]]
        edges = [{k: r.get(k) for k in ("id", "reactants", "products", "source_page", "scheme_number")}
                 for r in rows]
        result.append({
            **paper, "records": edges,
            "outputs": sorted({n for r in rows for n in r["products"]
                               if n not in r["reactants"] and transferable(n)}),
            "inputs": sorted({n for r in rows for n in r["reactants"]
                              if n not in r["products"] and transferable(n)}),
        })
    return result


def combine(records, papers, *, source_a, source_b, intermediate, target, start,
            max_hops, filters, dataset, top_n, capped=False):
    if source_a == source_b:
        raise SpliceError("请选择两篇不同的论文。同一 DOI 的记录不能互相拼接。")
    if source_a not in papers or source_b not in papers:
        raise SpliceError("所选来源不在当前数据集中，请刷新论文列表。")
    a, b = papers[source_a], papers[source_b]
    subset = {rid: {**records[rid], "side": side}
              for paper, side in [(a, "A"), (b, "B")] for rid in paper["records"]}
    outputs = {n for rid in a["records"] for n in records[rid]["products"]
               if n not in records[rid]["reactants"]}
    inputs = {n for rid in b["records"] for n in records[rid]["reactants"]
              if n not in records[rid]["products"]}
    points = {n for n in outputs & inputs if transferable(n)} - {start, target}
    chosen = compound(intermediate)
    if (intermediate or "").strip():
        if chosen not in points:
            raise SpliceError("衔接点必须同时是 A 的产物和 B 的原料，不能使用起终点或论文内编号。")
        points = {chosen}
    paths, _, _, limited = trace(subset, target, start, max_hops, splice_points=points) if points else ([], None, None, False)
    routes = rank_paths(subset, paths, filters, top_n)
    for route in routes:
        cut = next(i for i, s in enumerate(route["segments"]) if s["side"] == "B")
        route["junction"] = {"split_after": cut, "intermediate": route["compounds"][cut]}

    def describe(paper):
        return {k: paper[k] for k in ("id", "title", "doi", "file")}

    return {
        "query": target, "starting_material": start or None, "dataset": dataset,
        "max_hops": max_hops, "filters": filters, "total": len(paths),
        "truncated": capped or limited, "routes": routes,
        "splice": {"source_a": describe(a), "source_b": describe(b), "intermediate": chosen or None},
    }


def lab_examples():
    """Independent teaching data: eligible, over-limit and incomplete sources."""
    rows = examples()
    for rid, temp in enumerate([35, 50, 45, 55, 85, 45, 55], 1):
        rows[rid]["conditions_summary"] = [{
            "temperature": f"{temp} °C", "time": "2 h", "solvents": "水", "catalysts": "无",
        }]
    for rid, name, temp in [(8, "丙", "90 °C"), (9, "丁", None)]:
        rows[rid] = {
            "id": rid, "example_key": "demo:" + name, "simulated": True,
            "source_file": "模拟论文" + name, "literature_title": "模拟论文" + name,
            "source_page": 1, "reactants": ["原料甲"], "products": ["核心中间体"],
            "yield_": "95%", "conditions_summary": [
                {"temperature": temp, "time": "1 h", "solvents": "乙醇", "catalysts": "无"}],
        }
    return rows


def validate_lab(filters):
    low, high = filters.get("min_temperature"), filters.get("max_temperature")
    if low is not None and high is not None and low > high:
        raise SpliceError("最低温度不能高于最高温度。")
    for key in ("allowed_solvents", "allowed_catalysts"):
        if key in filters:
            if not filters[key] or any(not compound(n) or len(n) > 200 for n in filters[key]):
                raise SpliceError("请填写可用物质的完整名称，单项最多 200 个字符。")
            filters[key] = list(dict.fromkeys(n.strip() for n in filters[key]))
    if not any(k.startswith("stock_") for k in filters) and not any(filters.get(k) is not None for k in
               ("min_temperature", "max_temperature", "max_time_hours", "allowed_solvents", "allowed_catalysts")) and not any(
            filters.get(k) in ("with", "without") for k in ("catalyst", "solvent", "workup")):
        raise SpliceError("请至少填写一项实验室限制，不能只按收率判断。")


def auto_combine(records, papers, *, target, start, max_hops, filters, dataset, top_n, capped=False):
    """Search the indexed library once, not all ordered document pairs."""
    filters = dict(filters)
    validate_lab(filters)
    paper_ids = {rid: key for key, paper in papers.items() for rid in paper["records"]}
    subset = {rid: records[rid] for rid in paper_ids}
    points = {n for r in subset.values() for n in r["products"] if transferable(n)}
    paths, _, _, limited = trace(subset, target, start, max_hops, splice_points=points, paper_ids=paper_ids)
    screening = {"sources": len(papers), "examined": len(paths), "unknown": 0, "conflict": 0, "reasons": []}
    routes = []
    reasons = {}
    matched = 0
    for route in rank_paths(subset, paths, filters, len(paths)):
        status = route["status"]
        if status != "met":
            screening[status] += 1
            # One primary reason per rejected path; never present rejected
            # chains as recommendations or allow exporting them.
            check = next((c for s in route["segments"] for c in s["checks"] if c["status"] == status), None)
            requirement = check["requirement"] if check else f'估算总收率 ≥ {filters["min_yield"]:g}%'
            item = reasons.setdefault((status, requirement), {
                "status": status, "requirement": requirement, "count": 0,
                "example": check["record"][:150] if check else None,
            })
            item["count"] += 1
            continue
        matched += 1
        if len(routes) >= top_n:
            continue
        ids = [paper_ids[s["id"]] for s in route["segments"]]
        cut = ids.index(ids[-1])
        for i, step in enumerate(route["segments"]):
            step["side"] = "A" if i < cut else "B"
        route["junction"] = {"split_after": cut, "intermediate": route["compounds"][cut]}
        route["splice"] = {
            label: {key: papers[pid][key] for key in ("id", "title", "file", "doi")}
            for label, pid in (("source_a", ids[0]), ("source_b", ids[-1]))
        }
        routes.append(route)
    screening["reasons"] = sorted(reasons.values(), key=lambda r: -r["count"])
    return {"query": target, "starting_material": start or None, "dataset": dataset,
            "max_hops": max_hops, "filters": filters, "total": matched,
            "truncated": capped or limited, "screening": screening, "routes": routes}
