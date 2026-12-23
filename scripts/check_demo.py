"""Exercise the public demo against disposable databases, with external AI disabled."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def main():
    sys.path.insert(0, str(ROOT))
    with TemporaryDirectory() as directory:
        demo_dir = Path(directory)
        os.environ.update(
            DATABASE_URL=f"sqlite:///{demo_dir / 'demo-users.db'}",
            CHEMISTRY_DB_URL=f"sqlite:///{demo_dir / 'demo-reactions.db'}",
            DEEPSEEK_API_KEY="", HF_HUB_OFFLINE="1",
        )
        for _ in range(2):
            subprocess.run([sys.executable, str(ROOT / "scripts/seed_chemistry.py"),
                            "--directory", directory], cwd=directory, check=True)

        from fastapi.testclient import TestClient
        from app.main import app
        with TestClient(app) as client:
            def post(endpoint, **data):
                response = client.post("/api/chemistry/" + endpoint, json=data)
                response.raise_for_status()
                return response.json()["data"]

            query = {"query": "肉桂酸", "starting_material": "苯甲醛"}
            analysis = post("analyze", **query, max_temperature=80)
            matches = analysis["filter_matches"]
            assert matches["total_ranked"] == 3
            assert matches["total_exact"] == 1
            first = matches["items"][0]
            second = next(r for r in matches["items"] if r["temp_val"] == 110)
            assert first["temp_val"] == 65 and first["exact"]
            paper = next(r for r in matches["items"] if r["literature_doi"])
            assert paper["literature_doi"] == "10.22146/ijc.21626"
            assert paper["temp_val"] is None and paper["checks"][0]["status"] == "unknown"
            assert paper["time_val"] == 5 and paper["yield_"] == "85.3 ± 2.9%"
            assert [ref["url"].split("#")[-1] for ref in paper["source_refs"]] == ["page=2", "page=3"]
            for threshold, expected in [(80, "met"), (85, "unknown"), (90, "conflict")]:
                result = post("analyze", **query, min_yield=threshold)["filter_matches"]
                row = next(r for r in result["items"] if r["id"] == paper["id"])
                assert row["checks"][0]["status"] == expected
            assert second["score"]["total"] > first["score"]["total"]
            assert [r["checks"][0]["status"] for r in (first, second)] == ["met", "conflict"]
            assert "110 °C" in second["checks"][0]["record"] and second["source_page"] == 2
            assert "模拟来源卡 B" in second["literature_title"]
            for candidate in matches["items"]:
                dimensions = candidate["score"]["dimensions"]
                assert sum(d["weight"] for d in dimensions) == 100
                assert abs(candidate["score"]["total"] - sum(d["score"] * d["weight"]/100 for d in dimensions)) < 0.1
            absent = post("analyze", **query, solvent="without")["filter_matches"]
            assert absent["total_exact"] == 0
            assert all(r["checks"][0]["status"] == ("conflict" if r["id"] == paper["id"] else "unknown")
                       for r in absent["items"])
            assert post("analyze", **query, max_temperature=45)["filter_matches"]["total_exact"] == 0
            record = paper
            plan = post("experiment-plan", compound={"name": query["query"]}, route={
                "temperature": record["conditions_summary"][0]["temperature"],
                "literature_title": record["literature_title"],
                "yield": record["yield_"],
            })
            assert plan.get("mode") == "offline_record"
            assert "回流" in plan["plan"] and paper["yield_"] in plan["plan"]
            assert paper["literature_title"] in plan["plan"]
            assert analysis["report_mode"] == "offline"
            assert client.post("/api/chemistry/analyze", json={"query": "  "}).status_code == 422
            check_paths(client, post)
            check_search_and_graph(client, post, query)
    print("通过：重复初始化、80/45 °C 约束、离线草案和来源、产物检索、入库去重、图谱关联及分页。")


def check_paths(client, post):
    """Use disposable records to test cross-document links, provenance and isolation."""
    from app.chemistry.scifinder_import import import_reviewed_reactions

    # Reproduce the original demo format: file name only on the parent Scheme.
    import json
    from sqlmodel import Session, select
    from app.chemistry.models import Reaction
    from app.database import chemistry_engine

    with Session(chemistry_engine) as session:
        seeded = session.exec(select(Reaction).order_by(Reaction.id)).first()
        raw = json.loads(seeded.raw_json)
        raw.pop("source_file", None)
        seeded.raw_json = json.dumps(raw, ensure_ascii=False)
        session.commit()

    request = dict(query="肉桂酸", starting_material="苯甲醇", max_temperature=80)
    empty = post("multistep", **request)
    assert not empty["routes"] and "苯甲醛" in empty["precursors"]
    sample = post("multistep", dataset="example", **request)
    assert [r["status"] for r in sample["routes"]] == ["met", "unknown", "conflict"]
    assert not post("multistep", **request)["routes"]
    for bad in [{"query": " "}, {"max_hops": 6}, {"starting_material": "肉桂酸"}, {"max_hops": 1}]:
        assert client.post("/api/chemistry/multistep", json=request | bad).status_code == 422

    import_reviewed_reactions(
        schemes=[{"scheme_number": 1, "steps": 1}],
        reactions=[{"scheme_number": 1, "reactants": ["苯甲醇"], "products": ["苯甲醛"],
                    "page": 2, "yield": "80%", "conditions": {"temperature": "50 °C"},
                    "title": "模拟测试，不是实验依据"}],
        source_sha256=hashlib.sha256(b"path-source").hexdigest(),
        file_name="path-source.json", page_count=2,
    )
    found = post("multistep", **request)
    assert found["total"] == 3 and not found["truncated"]
    assert [r["status"] for r in found["routes"]] == ["met", "unknown", "conflict"]
    assert found["routes"][0]["contains_example"] and not found["routes"][1]["contains_example"]
    assert found["routes"][0]["yield_range"] == [57.6, 57.6]
    first, last = found["routes"][1]["segments"]
    assert first["source_file"] == "path-source.json" and first["source_page"] == 2
    assert last["literature_doi"] == "10.22146/ijc.21626"
    assert last["other_inputs"] == ["丙二酸"] and len(last["source_refs"]) == 2
    assert post("multistep", **request, top_n=1)["total"] == 3
    print("多步：模拟与库隔离、输入验证、跨来源连接、条件、收率、原文出处通过。")


def check_search_and_graph(client, post, query):
    """候选截断应晚于按产物、起始原料过滤；图谱应保留名称中的数字位次。"""
    from app.chemistry.scifinder_import import import_reviewed_reactions

    def record(reactants, products):
        return {"scheme_number": 98, "reactants": reactants, "products": products}

    derivative = "5-溴-2,4-二甲氧基肉桂酸"
    rows = [record(["苯甲醛"], [derivative]) for _ in range(31)]
    rows.append(record(["肉桂酸"], ["苯甲醛"]))
    rows.append(record(["其他原料"], ["肉桂酸"]))
    rows.append(record(["苯甲醛", "辅助原料"], ["肉桂酸", "副产物"]))
    batch = dict(schemes=[{"scheme_number": 98}], reactions=rows, file_name="fixtures.json",
                 source_sha256=hashlib.sha256(b"search-fixtures").hexdigest(), page_count=1)
    saved = import_reviewed_reactions(**batch)
    assert saved["products"] == [derivative, "苯甲醛", "肉桂酸", "副产物"]
    assert import_reviewed_reactions(**batch)["duplicate"]

    exact = post("analyze", **query, exact_product=True)
    assert len(exact["reactions"]) == 4 and not exact["truncated"]
    last = exact["reactions"][-1]
    assert last["products_text"] == "肉桂酸, 副产物"
    assert not exact["downstream"]
    related = post("analyze", **query)
    assert len(related["reactions"]) == 30 and related["truncated"]
    assert post("analyze", query="%", exact_product=False)["report_mode"] == "empty"

    nodes = client.get("/api/chemistry/graph").json()["data"]["nodes"]
    by_name = {n["name"]: n["reaction_ids"] for n in nodes}
    assert derivative in by_name and "苯甲醛, 辅助原料" not in by_name
    assert by_name["辅助原料"] == by_name["副产物"] == [last["id"]]
    ids = by_name[derivative]
    assert len(ids) == 31
    page = client.get("/api/chemistry/reactions",
                      params={"reaction_ids": ids, "skip": 20, "limit": 20}).json()["data"]
    assert page["total"] == 31 and len(page["items"]) == 11
    assert all(r["id"] in ids and r["products_text"] == derivative for r in page["items"])


if __name__ == "__main__":
    main()
