from storage import JobStore


def test_creates_and_lists_jobs(tmp_path):
    store = JobStore(tmp_path / "app.db")
    store.init_db()

    job_id = store.create_job(
        original_filename="ecc_parts_report_Jan_2026.xlsx",
        original_path="/data/uploads/source.xlsx",
    )
    store.complete_job(
        job_id,
        output_filename="ecc_parts_report_Jan_2026_combined.xlsx",
        output_path="/data/outputs/result.xlsx",
        row_count=12,
        error_count=1,
    )

    jobs = store.list_jobs()

    assert len(jobs) == 1
    assert jobs[0]["id"] == job_id
    assert jobs[0]["original_filename"] == "ecc_parts_report_Jan_2026.xlsx"
    assert jobs[0]["output_filename"] == "ecc_parts_report_Jan_2026_combined.xlsx"
    assert jobs[0]["status"] == "complete"
    assert jobs[0]["row_count"] == 12
    assert jobs[0]["error_count"] == 1
    assert jobs[0]["created_at"]
    assert jobs[0]["completed_at"]


def test_marks_failed_job_with_error_message(tmp_path):
    store = JobStore(tmp_path / "app.db")
    store.init_db()
    job_id = store.create_job("bad.xlsx", "/data/uploads/bad.xlsx")

    store.fail_job(job_id, "Missing required sheets: US_MILITARY_DUAL_USE")

    job = store.get_job(job_id)
    assert job["status"] == "failed"
    assert job["error_message"] == "Missing required sheets: US_MILITARY_DUAL_USE"
    assert job["completed_at"]


def test_get_job_returns_none_for_missing_id(tmp_path):
    store = JobStore(tmp_path / "app.db")
    store.init_db()

    assert store.get_job(999) is None


def test_deletes_job_metadata(tmp_path):
    store = JobStore(tmp_path / "app.db")
    store.init_db()
    job_id = store.create_job("source.xlsx", "/data/uploads/source.xlsx")

    deleted = store.delete_job(job_id)

    assert deleted is True
    assert store.get_job(job_id) is None
    assert store.delete_job(job_id) is False
