"""PATCH /handoffs/{id} takes a partial body."""

import pytest

from tests.helpers import World, future


@pytest.fixture
def world(file_client):
    return World(file_client)


def patch(world, **body):
    return world.client.patch(world.url, json=body, headers=world.sender)


def test_one_field_changes_and_the_rest_stay(world):
    before = world.handoff()

    response = patch(world, priority="HIGH")

    assert response.status_code == 200, response.text
    after = response.json()
    assert after["priority"] == "HIGH"
    for field in ("diagnosis_summary", "follow_up_deadline", "assigned_to"):
        assert after[field] == before[field]


@pytest.mark.parametrize("field", ["pending_tests", "medication_changes", "additional_notes"])
def test_an_explicit_null_clears_an_optional_field(world, field):
    assert patch(world, **{field: "something"}).json()[field] == "something"

    untouched = patch(world, priority="LOW")
    cleared = patch(world, **{field: None})

    assert untouched.json()[field] == "something"
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()[field] is None


@pytest.mark.parametrize(
    "field", ["assigned_to", "priority", "diagnosis_summary", "follow_up_deadline"]
)
def test_a_required_field_cannot_be_nulled(world, field):
    response = patch(world, **{field: None})

    assert response.status_code == 422, response.text
    assert world.handoff()[field] is not None


def test_the_fields_sent_are_still_validated(world):
    assert patch(world, diagnosis_summary="").status_code == 422
    assert patch(world, follow_up_deadline="2000-01-01T00:00:00").status_code == 422
    assert patch(world, follow_up_deadline=future(3)).status_code == 200


def test_expected_version_alone_is_checked(world):
    response = patch(world, expected_version=99)

    assert response.status_code == 409
    assert response.json()["error"] == "VERSION_CONFLICT"
