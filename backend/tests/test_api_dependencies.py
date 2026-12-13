import pytest
from fastapi import HTTPException

from app import api_dependencies


def test_require_admin_allows_an_admin(monkeypatch):
    user_id = "edb0e05e-7a7f-4a74-8769-011e119355d8"
    looked_up_ids = []

    def load_role(requested_user_id):
        looked_up_ids.append(requested_user_id)
        return "admin"

    monkeypatch.setattr(api_dependencies, "get_user_role", load_role)

    assert api_dependencies.require_admin(user_id) == user_id
    assert looked_up_ids[0].hex == "edb0e05e7a7f4a748769011e119355d8"


def test_require_admin_rejects_a_regular_user(monkeypatch):
    monkeypatch.setattr(api_dependencies, "get_user_role", lambda _user_id: "user")

    with pytest.raises(HTTPException) as error:
        api_dependencies.require_admin("edb0e05e-7a7f-4a74-8769-011e119355d8")

    assert error.value.status_code == 403
    assert error.value.detail == "Admin access required"
