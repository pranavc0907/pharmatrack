"""
API tests for the Phase-4 FastAPI backend (backend/main.py).

Run from the project root:  python tests/test_api.py
Uses fastapi.testclient (in-process, no server needed). Expected values are
the Phase-1 audit figures for the default (unfiltered) snapshot.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_meta():
    j = client.get("/api/meta").json()
    assert j["snapshot_date"] == "2025-12-31"
    assert len(j["warehouses"]) == 5 and len(j["suppliers"]) == 8 and j["sku_count"] == 60


def test_kpis_match_audit():
    j = client.get("/api/kpis").json()
    assert abs(j["total_inventory_value"] - 39_082_452.53) < 1.0
    assert j["n_medicines"] == 60 and j["stockouts_snapshot"] == 0
    assert abs(j["near_expiry_value"] - 1_105_083.28) < 1.0
    assert abs(j["turnover"] - 28.96) < 0.01


def test_expiry_buckets():
    j = client.get("/api/expiry").json()
    buckets = {b["bucket"]: b["lines"] for b in j["buckets"]}
    assert buckets == {"Expired": 0, "Critical": 0, "Near expiry": 2, "Safe": 298}


def test_snapshot_pagination():
    j = client.get("/api/inventory/snapshot", params={"limit": 5, "offset": 0}).json()
    assert j["total"] == 300 and len(j["records"]) == 5


def test_suppliers_demand_procurement_alerts():
    assert client.get("/api/suppliers").json()["rows"] == 8
    assert client.get("/api/demand").json()["rows"] == 300
    assert client.get("/api/procurement").json()["rows"] == 2
    assert client.get("/api/alerts").json()["rows"] == 118


def test_filters():
    j = client.get("/api/kpis", params={"warehouses": "WH-MUM"}).json()
    assert j["n_warehouses"] == 1 and j["total_inventory_value"] < 39_082_452.53




def test_phase6_loader_endpoints():
    j = client.get("/api/inventory", params={"limit": 3}).json()
    assert j["total"] == 219300 and len(j["records"]) == 3
    j = client.get("/api/purchase-orders", params={"limit": 2}).json()
    assert j["total"] == 7612 and len(j["records"]) == 2
    assert client.get("/api/dim/policy").json()["rows"] == 300
    assert client.get("/api/dim/suppliers").json()["rows"] == 8


if __name__ == "__main__":
    test_health()
    test_meta()
    test_kpis_match_audit()
    test_expiry_buckets()
    test_snapshot_pagination()
    test_suppliers_demand_procurement_alerts()
    test_filters()
    test_phase6_loader_endpoints()
    print("PASS")
