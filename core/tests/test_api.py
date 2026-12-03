"""
Tests for FastAPI backend (Milestone 5).
"""
import os

import pytest
from fastapi.testclient import TestClient

# Use a test database
os.environ["DATABASE_URL"] = "sqlite:///./test_matchiq.db"

from matchiq.api.main import app
from matchiq.db.database import Base, SessionLocal, engine
from matchiq.db.models import JobStatus

# Create tables in test DB
Base.metadata.create_all(bind=engine)

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_db():
    db = SessionLocal()
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())
    db.commit()
    db.close()


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_upload_and_preview_dataset(tmp_path):
    csv_path = tmp_path / "dummy.csv"
    csv_path.write_text("id,name,city,score\n1,Rahul Kumar,Bangalore,10\n2,,Kochi,\n")

    with open(csv_path, "rb") as f:
        response = client.post(
            "/datasets",
            files={"file": ("dummy.csv", f, "text/csv")},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["filename"] == "dummy.csv"
    assert data["row_count"] == 2
    assert "id" in data

    preview_res = client.get(f"/datasets/{data['id']}/preview?n=2")
    assert preview_res.status_code == 200
    preview = preview_res.json()
    assert preview["columns"] == ["id", "name", "city", "score"]
    assert len(preview["rows"]) == 2
    assert preview["rows"][1]["score"] is None
    assert preview["rows"][1]["name"] is None


def test_end_to_end_job_results_analytics_review_export(tmp_path):
    csv_a = tmp_path / "A.csv"
    csv_b = tmp_path / "B.csv"
    # Deliberately use `id` (not `rec_id`) to verify flexible ID resolution
    csv_a.write_text(
        "id,name,phone,email,address,city,postcode\n"
        "a1,Rahul Kumar,9876543210,rkumar@gmail.com,12 MG Road,Bangalore,560001\n"
        "a2,Priya Nair,9988776655,priya@yahoo.com,45 Marine Drive,Kochi,682001\n"
    )
    csv_b.write_text(
        "id,name,phone,email,address,city,postcode\n"
        "b1,R. Kumar,+91 98765 43210,rkumar@gmail.com,12 M.G. Rd,Bengaluru,560001\n"
        "b2,Priya Nair,,priya@yahoo.com,45 Marine Dr,Cochin,682001\n"
    )

    with open(csv_a, "rb") as f:
        res_a = client.post("/datasets", files={"file": ("A.csv", f, "text/csv")}).json()
    with open(csv_b, "rb") as f:
        res_b = client.post("/datasets", files={"file": ("B.csv", f, "text/csv")}).json()

    job_payload = {
        "dataset_a_id": res_a["id"],
        "dataset_b_id": res_b["id"],
        "mapping_config": {
            "name": {"a": ["name"], "b": ["name"]},
            "phone": {"a": ["phone"], "b": ["phone"]},
            "email": {"a": ["email"], "b": ["email"]},
            "address": {"a": ["address"], "b": ["address"]},
            "city": {"a": ["city"], "b": ["city"]},
            "postcode": {"a": ["postcode"], "b": ["postcode"]},
        },
    }

    # TestClient executes BackgroundTasks synchronously before returning
    res_job = client.post("/jobs", json=job_payload)
    assert res_job.status_code == 200
    job_id = res_job.json()["id"]

    res_get = client.get(f"/jobs/{job_id}")
    assert res_get.status_code == 200
    job_data = res_get.json()
    assert job_data["status"] == JobStatus.COMPLETED.value
    assert job_data["progress"] == 100.0
    assert job_data["stats"]["total_candidates"] >= 2

    res_results = client.get(f"/jobs/{job_id}/results?page=1&page_size=10")
    assert res_results.status_code == 200
    assert int(res_results.headers["X-Total-Count"]) >= 2
    pairs = res_results.json()
    assert len(pairs) >= 2
    assert pairs[0]["record_a_data"] is not None
    assert pairs[0]["record_b_data"] is not None
    assert "name_jaro" in pairs[0]["features"]

    res_analytics = client.get(f"/jobs/{job_id}/analytics")
    assert res_analytics.status_code == 200
    analytics = res_analytics.json()
    assert analytics["total_candidates"] == len(pairs)
    assert len(analytics["confidence_histogram"]) == 10

    # Submit a manual review decision on the first pair
    pair_id = pairs[0]["id"]
    res_rev = client.post(
        f"/jobs/{job_id}/reviews?pair_id={pair_id}",
        json={"label": "NON_MATCH"},
    )
    assert res_rev.status_code == 200

    res_analytics_after = client.get(f"/jobs/{job_id}/analytics")
    assert res_analytics_after.json()["reviewed_count"] == 1
    assert res_analytics_after.json()["non_matches"] == 1

    res_export = client.get(f"/jobs/{job_id}/export?type=all")
    assert res_export.status_code == 200
    csv_text = res_export.text
    assert "A_name" in csv_text
    assert "B_name" in csv_text


def test_job_without_id_column(tmp_path):
    csv_a = tmp_path / "noid_a.csv"
    csv_b = tmp_path / "noid_b.csv"
    csv_a.write_text("full_name,city\nAsha Rao,Pune\n")
    csv_b.write_text("full_name,city\nAsha Rao,Pune\n")

    with open(csv_a, "rb") as f:
        res_a = client.post("/datasets", files={"file": ("noid_a.csv", f, "text/csv")}).json()
    with open(csv_b, "rb") as f:
        res_b = client.post("/datasets", files={"file": ("noid_b.csv", f, "text/csv")}).json()

    res_job = client.post(
        "/jobs",
        json={
            "dataset_a_id": res_a["id"],
            "dataset_b_id": res_b["id"],
            "mapping_config": {
                "name": {"a": ["full_name"], "b": ["full_name"]},
                "city": {"a": ["city"], "b": ["city"]},
            },
        },
    )
    assert res_job.status_code == 200
    job_id = res_job.json()["id"]
    job_data = client.get(f"/jobs/{job_id}").json()
    assert job_data["status"] == JobStatus.COMPLETED.value


def test_load_demo_preset():
    res = client.post("/datasets/demo/quick_demo")
    assert res.status_code == 200
    payload = res.json()
    assert payload["preset"] == "quick_demo"
    assert payload["dataset_a"]["row_count"] == 200
    assert payload["dataset_b"]["row_count"] > 0

    bad_res = client.post("/datasets/demo/nonexistent")
    assert bad_res.status_code == 404
