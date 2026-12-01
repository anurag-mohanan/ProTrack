"""Login and business calls against protrack_phase4 as protrack_app."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from tests.pg_phase4_support import APP_URL, ensure_phase4_database, lab_migration_opted_in

pytestmark = pytest.mark.skipif(
    not lab_migration_opted_in(),
    reason="PROTRACK_PHASE4 is not migrate-lab",
)


def test_authenticated_workflows_on_postgresql():
    ensure_phase4_database()
    completed = subprocess.run(
        [sys.executable, "tests/phase4_auth_flow.py"],
        cwd=os.getcwd(),
        env={
            **os.environ,
            "DATABASE_URL": APP_URL,
            "PROTRACK_ENV": "development",
            "PROTRACK_FX_LIVE": "0",
            "PYTHONPATH": os.getcwd(),
        },
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stdout + "\n" + completed.stderr
    result = json.loads(completed.stdout.strip().splitlines()[-1])
    assert result["login"] == 200
    assert result["token_tenant"] is True
    assert result["unknown_login"] == 401
    assert result["wrong_password"] == 401
    assert result["inactive"] == 401
    assert result["me"] == 200
    assert result["cross_tenant_header"] == 403
    assert result["customer"] == 201
    assert result["contact"] == 201
    assert result["stream"] == 201
    assert result["team"] == 201
    assert result["project"] == 201
    assert result["timesheet"] == 201
    assert result["expense"] == 201
    assert result["quote"] == 200
    assert result["invoice"] == 201
    assert result["payment"] == 201
    assert result["asset_type"] == 201
    assert result["asset"] == 201
    assert result["hr_course"] == 201
    assert result["ticket"] == 201
    assert result["tenant_b_sees_quote"] is False
    assert result["tenant_b_patch_quote"] in {403, 404}
    assert result["tenant_b_sees_asset"] is False
    assert result["tenant_b_patch_asset"] in {403, 404}
    assert result["tenant_b_sees_course"] is False
    assert result["tenant_b_ticket"] in {403, 404}
    assert result["tenant_b_patch_ticket"] in {403, 404}
    assert result["tenant_b_sees_phase4_customer"] is False
    assert result["tenant_b_customers"] == 200
    assert "protrack_migrator" not in APP_URL
