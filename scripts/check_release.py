"""Test the built release against temporary user and chemistry stores."""
from pathlib import Path
import os
import secrets
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run(data_dir):
    os.environ.update(CHEMFINDER_DATA_DIR=data_dir, HF_HUB_OFFLINE="1", DEEPSEEK_API_KEY="")
    from fastapi.testclient import TestClient
    from serve_release import app
    from app.database import engine, chemistry_engine

    with TestClient(app) as client:
        def check(method, path, code=200, **kwargs):
            result = client.request(method, path, **kwargs)
            print(method, path, result.status_code)
            assert result.status_code == code, result.text[:150]
            return result

        for path in ("/", "/login", "/route-planning", "/knowledge-graph", "/literature", "/laboratory", "/experiment"):
            assert "ChemFinder" in check("GET", path).text
        api = "/api/chemistry"
        check("GET", api + "/stats", 401)
        creds = dict(username="ReleaseCheck", password=secrets.token_hex(16))
        check("POST", "/auth/register", 400, json=dict(creds, password="short"))
        check("POST", "/auth/login", 401, json=creds)
        assert "token" not in check("POST", "/auth/register", json=creds).json()["data"]
        check("POST", "/auth/register", 400, json=creds)
        token = check("POST", "/auth/login", json=creds).json()["data"]["token"]
        client.headers["Authorization"] = "Bearer " + token
        assert check("GET", "/auth/me").json()["data"]["username"] == creds["username"]
        stats = check("GET", api + "/stats").json()["data"]
        assert all(stats[k] == 0 for k in ("reactions", "literatures", "schemes"))
        check("GET", api + "/multistep/sources?dataset=example", 422)
        check("POST", api + "/multistep", 422, json={"dataset": "example", "query": "A"})
        assert not check("POST", api + "/multistep", json={"query": "A"}).json()["data"]["routes"]
        print("Release check passed")
    chemistry_engine.dispose()
    engine.dispose()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        run(root)
