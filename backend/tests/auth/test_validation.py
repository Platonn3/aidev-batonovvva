import pytest
from app.auth.service import AuthError
from app.auth.validation import credentials


def test_normalized_email_and_significant_password_spaces():
    assert credentials({"email": " Anna@Example.com ", "password": " abcdef "}) == (
        "anna@example.com",
        " abcdef ",
    )


@pytest.mark.parametrize("password", ["a" * 8, "🙂" * 128])
def test_password_inclusive_boundaries(password):
    assert credentials({"email": "a@b", "password": password})[1] == password


@pytest.mark.parametrize("password", ["a" * 7, "a" * 129, None, 123])
def test_invalid_password(password):
    with pytest.raises(AuthError) as error:
        credentials({"email": "a@b", "password": password})
    assert error.value.code == "validation_failed"
    assert "password" in error.value.fields


@pytest.mark.parametrize(
    "email", ["a", "a@@b", "@b", "a@", "a b@c", "a\t@b", "я@b", "a" * 253 + "@b", None, 123]
)
def test_invalid_email(email):
    with pytest.raises(AuthError) as error:
        credentials({"email": email, "password": "Example9!"})
    assert "email" in error.value.fields


def test_email_254_characters():
    email = "a" * 252 + "@b"
    assert len(credentials({"email": email, "password": "Example9!"})[0]) == 254


@pytest.mark.parametrize(
    "payload",
    [{}, {"email": "a@b"}, {"email": "a@b", "password": "Example9!", "extra": 1}, [], None],
)
def test_strict_shape(payload):
    with pytest.raises(AuthError) as error:
        credentials(payload)
    assert error.value.code == "validation_failed"
