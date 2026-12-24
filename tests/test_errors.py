"""Every error has the contract's {error, message} shape."""

import pytest


def assert_shape(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"] == code, response.text
    assert response.json()["message"]
    assert "detail" not in response.json()


def test_an_invalid_body_names_the_fields(client, auth_headers):
    response = client.post("/patients", json={"mrn": ""}, headers=auth_headers)

    assert_shape(response, 422, "VALIDATION_ERROR")
    assert set(response.json()["details"]) == {"mrn", "name"}


def test_a_rejected_password_is_not_echoed(client):
    response = client.post("/auth/signup", json={"email": "a@example.com", "password": "Sh0rt!"})

    assert_shape(response, 422, "VALIDATION_ERROR")
    assert "Sh0rt!" not in response.text


def test_broken_json_and_bad_query(client, auth_headers):
    broken = client.post(
        "/patients", content="{", headers={**auth_headers, "Content-Type": "application/json"}
    )
    assert_shape(broken, 422, "VALIDATION_ERROR")
    assert_shape(client.get("/users?limit=0", headers=auth_headers), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("method,url,status,code", [
    ("GET", "/nowhere", 404, "NOT_FOUND"),
    ("DELETE", "/users", 405, "METHOD_NOT_ALLOWED"),
])
def test_unknown_routes_and_methods(client, method, url, status, code):
    assert_shape(client.request(method, url), status, code)
