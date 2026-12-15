"""TC-01 — FR-1 Registration & Login (UC-1) · NFR-3 Security"""
import pytest

from src.services.errors import AuthError, ConflictError, PermissionDenied, ValidationError
from src.services.common import require_role
from tests.conftest import PASSWORD


def test_tc01_1_register_valid_patient_creates_account(svc):
    uid = svc.auth.register_patient("Mona Ali", "mona@example.com", "0793333333", "Password1")
    user = svc.auth.get_user(uid)
    assert user["role"] == "patient" and user["email"] == "mona@example.com"


def test_tc01_2_password_is_stored_hashed_not_plain(svc, db):
    uid = svc.auth.register_patient("Mona Ali", "mona@example.com", "0793333333", "Password1")
    stored = db.query_one("SELECT password_hash FROM Users WHERE user_id = ?", (uid,))["password_hash"]
    assert stored != "Password1" and "Password1" not in stored


@pytest.mark.parametrize("email,phone", [
    ("ahmad@example.com", "0799999999"),   # duplicate e-mail
    ("new@example.com", "0791111111"),     # duplicate phone
])
def test_tc01_3_duplicate_email_or_phone_rejected(svc, world, email, phone):
    with pytest.raises(ConflictError):
        svc.auth.register_patient("Someone", email, phone, PASSWORD)


@pytest.mark.parametrize("name,email,phone,pw", [
    ("Mona Ali", "mona@example.com", "0793333333", "short7!"),   # 7 chars < 8
    ("Mona Ali", "not-an-email", "0793333333", "Password1"),
    ("Mona Ali", "mona@example.com", "12ab", "Password1"),
    ("", "mona@example.com", "0793333333", "Password1"),
])
def test_tc01_4_invalid_registration_input_rejected(svc, name, email, phone, pw):
    with pytest.raises(ValidationError):
        svc.auth.register_patient(name, email, phone, pw)


def test_tc01_5_password_of_exactly_8_chars_is_accepted(svc):
    assert svc.auth.register_patient("Mona Ali", "mona@example.com", "0793333333", "12345678")


@pytest.mark.parametrize("email,role,home", [
    ("ahmad@example.com", "patient", "book"),
    ("sara@clinic.jo", "doctor", "visits"),
    ("admin@clinic.jo", "admin", "slots"),
])
def test_tc01_6_valid_login_returns_role_and_home_page(svc, world, email, role, home):
    user = svc.auth.login(email, PASSWORD)
    assert user["role"] == role
    assert svc.auth.home_page_for(user["role"]) == home
    assert "password_hash" not in user


@pytest.mark.parametrize("email,pw", [
    ("ahmad@example.com", "WrongPass1"),
    ("nobody@example.com", PASSWORD),
])
def test_tc01_7_invalid_login_rejected_with_same_message(svc, world, email, pw):
    with pytest.raises(AuthError, match="Invalid e-mail or password"):
        svc.auth.login(email, pw)


def test_tc01_8_role_guard_blocks_wrong_role(world):
    with pytest.raises(PermissionDenied):
        require_role(world["pat1"], "doctor", "admin")
    require_role(world["admin"], "doctor", "admin")  # allowed: no exception


def test_tc01_9_update_profile(svc, world):
    svc.auth.update_profile(world["pat1"], "Ahmad S. Saleh", "0794444444")
    assert svc.auth.get_user(world["pat1"]["user_id"])["phone"] == "0794444444"
    with pytest.raises(ConflictError):
        svc.auth.update_profile(world["pat1"], "Ahmad", "0792222222")  # Lina's phone
