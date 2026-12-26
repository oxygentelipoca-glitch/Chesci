"""Build candidate paths from the selected data source. Never modify the library."""
from __future__ import annotations

import json
import re

from sqlmodel import select

from app.chemistry.models import Reaction, ReactionEquation, ReactionCondition, Scheme, Literature
from app.chemistry.paths import compound, rank_paths, trace
from app.chemistry.splice import auto_combine, catalogue, combine, examples, group_sources, lab_examples
from app.chemistry.reaction_parser import split_name_list
from app.services.chemistry_service import _equation_sides, _source_details

MAX_RECORDS = 10_000


def _example():
    # Deliberately not inserted into either database. All values are teaching fixtures.
    rows = [
        ("苯甲醇", "苯甲醛", "80%", "50 °C"),
        ("苯甲醛", "肉桂酸", "72%", "65 °C"),
        ("苯甲醛", "肉桂酸", "90%", "110 °C"),
        ("苯甲醛", "肉桂酸", "70–78%", None),
    ]
    return {
        i: {
            "id": i, "reactants": [a], "products": [b], "yield_": y, "steps": 1,
            "conditions_summary": [{"step": "1", "temperature": t}],
            "simulated": True, "literature_title": f"模拟卡 {i}（非论文，数值仅供界面演示）",
        }
        for i, (a, b, y, t) in enumerate(rows, 1)
    }


def _names(raw, key, *fallback):
    # Reviewed lists preserve punctuation inside individual compound names.
    values = raw.get(key)
    if not isinstance(values, list) or not values:
        values = split_name_list(next((v for v in fallback if compound(v)), ""))
    return list(dict.fromkeys(name for v in values if (name := compound(v))))


def _load_records(session):
    stmt = (select(Reaction, ReactionEquation, Scheme.scheme_number)
            .outerjoin(ReactionEquation, ReactionEquation.reaction_id == Reaction.id)
            .outerjoin(Scheme, Scheme.id == Reaction.scheme_id)
            .order_by(Reaction.id, ReactionEquation.id).limit(MAX_RECORDS + 1))
    records = {}
    for index, (r, eq, number) in enumerate(session.exec(stmt.execution_options(yield_per=200))):
        if index == MAX_RECORDS:
            return records, True
        if r.id in records:
            continue
        try:
            raw = json.loads(r.raw_json) if r.raw_json else {}
        except (ValueError, TypeError):
            raw = {}
        if not isinstance(raw, dict):
            raw = {}
        left, right = _equation_sides(eq.equation_zh if eq else None)
        reactants = _names(raw, "reactants", r.reactants_text, r.reactants_zh, left, r.reactants_en)
        products = _names(raw, "products", r.products_text, r.products_zh, right, r.products_en)
        if not reactants or not products:
            continue
        records[r.id] = {
            "id": r.id, "reactants": reactants, "products": products,
            "steps": r.steps, "yield_": r.yield_, "conditions_summary": [],
            "requirements": {k: v for k, v in (raw.get("conditions") or {}).items()
                             if k in ("equipment", "reagents", "solvents", "catalysts")}
                             if isinstance(raw.get("conditions"), dict) else {},
            "ambiguous_yield": isinstance(raw.get("products"), list) and len(raw["products"]) > 1,
            "simulated": raw.get("source_file") == "demo-routes.json",
            "source_page": r.page, "scheme_id": r.scheme_id, "scheme_number": number,
            **_source_details(r.raw_json),
        }
    return records, False


def _attach_evidence(session, records, ids, *, documents=False):
    # Early imports stored the source only on the parent Scheme. Never let an
    # older teaching record silently lose its simulation label in a mixed route.
    by_scheme = {}
    for rid in ids:
        record = records[rid]
        if record["scheme_id"] is not None and (documents or not record.get("source_file")):
            by_scheme.setdefault(record["scheme_id"], []).append(record)
    keys = list(by_scheme)
    for offset in range(0, len(keys), 400):
        for sid, raw in session.exec(select(Scheme.id, Scheme.raw_json).where(
                Scheme.id.in_(keys[offset:offset + 400]))):
            source = _source_details(raw).get("source_file")
            digest = None
            if documents:
                try:
                    meta = json.loads(raw or "{}")
                except (TypeError, ValueError):
                    meta = {}
                value = meta.get("source_sha256") if isinstance(meta, dict) else None
                if isinstance(value, str) and re.fullmatch(r"[a-fA-F0-9]{64}", value):
                    digest = value.lower()
            for record in by_scheme[sid]:
                if not record.get("source_file"):
                    record["source_file"] = source
                record["simulated"] = record.get("simulated") or source == "demo-routes.json"
                if digest:
                    record["source_sha256"] = digest

    # Fetch in batches instead of issuing a query per path or per segment.
    for offset in range(0, len(ids), 400):
        batch = ids[offset:offset + 400]
        for c in session.exec(select(ReactionCondition).where(
                ReactionCondition.reaction_id.in_(batch)).order_by(ReactionCondition.id)):
            records[c.reaction_id]["conditions_summary"].append({
                "step": c.step_number, "temperature": c.temperature, "time": c.time,
                "catalysts": c.catalysts, "solvents": c.solvents, "other": c.other, "reagents": c.reagents,
            })
        for lit in session.exec(select(Literature).where(
                Literature.reaction_id.in_(batch)).order_by(Literature.id)):
            if documents and "literature_doi" in records[lit.reaction_id]:
                records[lit.reaction_id]["ambiguous_source"] = True
            records[lit.reaction_id].update(literature_title=lit.title, literature_doi=lit.doi,
                                            literature_journal=lit.journal, literature_year=lit.year)


def plan_paths(session, *, target, start, max_hops, dataset, filters, top_n):
    records, capped = (_example(), False) if dataset == "example" else _load_records(session)
    paths, direct, frontier, limited = trace(records, target, start, max_hops)
    if dataset == "library":
        _attach_evidence(session, records, sorted({rid for _, ids in paths for rid in ids}))
    return {
        "query": target, "starting_material": start or None, "dataset": dataset,
        "max_hops": max_hops, "filters": filters, "total": len(paths),
        "truncated": capped or limited, "direct_count": len(direct),
        "precursors": sorted(frontier)[:8],
        "routes": rank_paths(records, paths, filters, top_n),
    }


def _splice_data(session, dataset, *, automatic=False):
    if dataset == "example":
        records = lab_examples() if automatic else examples()
        return records, group_sources(records, example=True), False
    records, capped = _load_records(session)
    _attach_evidence(session, records, sorted(records), documents=True)
    return records, group_sources(records), capped


def list_splice_sources(session, dataset):
    records, papers, capped = _splice_data(session, dataset)
    return {"sources": catalogue(records, papers), "truncated": capped, "dataset": dataset}


def plan_splice(session, *, dataset, splice, **kwargs):
    records, papers, capped = _splice_data(session, dataset, automatic=splice is None)
    if splice is None:
        return auto_combine(records, papers, dataset=dataset, capped=capped, **kwargs)
    return combine(records, papers, dataset=dataset, capped=capped, **splice, **kwargs)
