"""The subjects and modules API, and placing chats in them (milestone 2, step 2)."""

import pytest

pytestmark = pytest.mark.anyio


async def subject(client, name="Physics", **extra) -> dict:
    response = await client.post("/subjects", json={"name": name, **extra})
    assert response.status_code == 201, response.text
    return response.json()


async def module(client, subject_id, name="Cosmology", **extra) -> dict:
    response = await client.post(
        "/modules", json={"subject_id": subject_id, "name": name, **extra}
    )
    assert response.status_code == 201, response.text
    return response.json()


async def chat(client, **place) -> dict:
    response = await client.post("/conversations", json=place)
    assert response.status_code == 201, response.text
    return response.json()


# --- Subjects --------------------------------------------------------------------------


async def test_subject_create_edit_and_list(client) -> None:
    physics = await subject(client, "  Physics ", brief="Second year")
    assert (physics["name"], physics["brief"]) == ("Physics", "Second year")
    assert physics["contains"] == {"modules": 0, "chats": 0}
    await subject(client, "astronomy")

    response = await client.patch(f"/subjects/{physics['id']}", json={"brief": "Exam 12 Jan"})
    assert (response.json()["name"], response.json()["brief"]) == ("Physics", "Exam 12 Jan")

    listed = (await client.get("/subjects")).json()
    assert [s["name"] for s in listed] == ["astronomy", "Physics"]  # by name, ignoring case


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "   "}, {"name": "x" * 101}])
async def test_bad_subjects_are_422(client, body) -> None:
    assert (await client.post("/subjects", json=body)).status_code == 422


async def test_unknown_subject_is_404(client) -> None:
    assert (await client.get("/subjects/nope")).status_code == 404
    assert (await client.patch("/subjects/nope", json={"name": "x"})).status_code == 404
    assert (await client.delete("/subjects/nope")).status_code == 404


# --- Modules ---------------------------------------------------------------------------


async def test_modules_go_last_and_can_be_reordered(client) -> None:
    physics = await subject(client)
    a, b, c = [await module(client, physics["id"], name) for name in "ABC"]
    assert [m["position"] for m in (a, b, c)] == [0, 1, 2]
    assert a["subject_name"] == "Physics"

    response = await client.patch(f"/modules/{c['id']}", json={"position": 0})
    assert response.status_code == 200
    await client.patch(f"/modules/{a['id']}", json={"position": 99})  # too far: last

    listed = (await client.get("/subjects")).json()[0]["modules"]
    assert [(m["name"], m["position"]) for m in listed] == [("C", 0), ("B", 1), ("A", 2)]


async def test_module_needs_a_real_subject(client) -> None:
    response = await client.post("/modules", json={"subject_id": "nope", "name": "x"})
    assert response.status_code == 422
    assert (await client.get("/modules/nope")).status_code == 404


async def test_syllabus_is_replaced_in_order(client) -> None:
    cosmology = await module(client, (await subject(client))["id"])
    url = f"/modules/{cosmology['id']}/syllabus"
    topics = [
        {"title": "Expansion", "outcomes": "Derive Hubble's law"},
        {"title": " Dark matter ", "outcomes": "   "},  # blank outcomes: none
    ]
    saved = (await client.put(url, json=topics)).json()
    assert [(t["position"], t["title"], t["outcomes"]) for t in saved] == [
        (0, "Expansion", "Derive Hubble's law"),
        (1, "Dark matter", None),
    ]

    # Reordering is the same request with the list in its new order.
    await client.put(url, json=list(reversed(topics)))
    detail = (await client.get(f"/modules/{cosmology['id']}")).json()
    assert [t["title"] for t in detail["syllabus"]] == ["Dark matter", "Expansion"]


@pytest.mark.parametrize(
    "topics", [[{"title": ""}], [{"outcomes": "no title"}], [{"title": "t"}] * 101]
)
async def test_bad_syllabuses_are_422(client, topics) -> None:
    cosmology = await module(client, (await subject(client))["id"])
    response = await client.put(f"/modules/{cosmology['id']}/syllabus", json=topics)
    assert response.status_code == 422


# --- Placing and moving chats ----------------------------------------------------------


async def test_chats_can_start_at_any_level(client) -> None:
    physics = await subject(client)
    cosmology = await module(client, physics["id"])

    loose = await chat(client)
    general = await chat(client, subject_id=physics["id"])
    focused = await chat(client, module_id=cosmology["id"])  # subject filled in
    assert (loose["subject_id"], loose["module_id"]) == (None, None)
    assert (general["subject_id"], general["module_id"]) == (physics["id"], None)
    assert (focused["subject_id"], focused["module_id"]) == (physics["id"], cosmology["id"])

    # Each page lists only its own level's chats.
    subject_page = (await client.get(f"/subjects/{physics['id']}")).json()
    assert [c["id"] for c in subject_page["conversations"]] == [general["id"]]
    module_page = (await client.get(f"/modules/{cosmology['id']}")).json()
    assert [c["id"] for c in module_page["conversations"]] == [focused["id"]]


async def test_bad_places_are_422(client) -> None:
    physics = await subject(client)
    other = await module(client, (await subject(client, "Maths"))["id"])
    for place in (
        {"subject_id": "nope"},
        {"module_id": "nope"},
        {"subject_id": physics["id"], "module_id": other["id"]},  # someone else's module
    ):
        assert (await client.post("/conversations", json=place)).status_code == 422


async def test_moving_a_chat_keeps_its_place_in_the_recent_list(client) -> None:
    physics = await subject(client)
    cosmology = await module(client, physics["id"])
    older = await chat(client)
    await chat(client)
    url = f"/conversations/{older['id']}"

    moved = (await client.patch(url, json={"module_id": cosmology["id"]})).json()
    assert (moved["subject_id"], moved["module_id"]) == (physics["id"], cosmology["id"])
    assert moved["updated_at"] == older["updated_at"]

    moved = (await client.patch(url, json={"subject_id": physics["id"]})).json()
    assert (moved["subject_id"], moved["module_id"]) == (physics["id"], None)

    moved = (await client.patch(url, json={"subject_id": None, "title": "Notes"})).json()
    assert (moved["subject_id"], moved["module_id"], moved["title"]) == (None, None, "Notes")

    listed = (await client.get("/conversations")).json()
    assert listed[-1]["id"] == older["id"]  # still the oldest activity

    bad = await client.patch(url, json={"module_id": "nope"})
    assert bad.status_code == 422


# --- Deleting: `contains` is exactly what goes ----------------------------------------


async def test_deleting_a_subject_deletes_what_contains_promised(client) -> None:
    physics = await subject(client)
    cosmology = await module(client, physics["id"])
    await module(client, physics["id"], "Quantum")
    await chat(client, subject_id=physics["id"])
    await chat(client, module_id=cosmology["id"])
    await chat(client, module_id=cosmology["id"])
    loose = await chat(client)

    contains = (await client.get(f"/subjects/{physics['id']}")).json()["contains"]
    assert contains == {"modules": 2, "chats": 3}
    before = len((await client.get("/conversations")).json())

    assert (await client.delete(f"/subjects/{physics['id']}")).status_code == 204
    after = (await client.get("/conversations")).json()
    assert before - len(after) == contains["chats"]
    assert [c["id"] for c in after] == [loose["id"]]
    assert (await client.get(f"/modules/{cosmology['id']}")).status_code == 404


async def test_deleting_a_module_deletes_what_contains_promised(client) -> None:
    physics = await subject(client)
    cosmology = await module(client, physics["id"])
    general = await chat(client, subject_id=physics["id"])
    await chat(client, module_id=cosmology["id"])

    contains = (await client.get(f"/modules/{cosmology['id']}")).json()["contains"]
    assert contains == {"modules": 0, "chats": 1}

    assert (await client.delete(f"/modules/{cosmology['id']}")).status_code == 204
    subject_page = (await client.get(f"/subjects/{physics['id']}")).json()
    assert subject_page["contains"] == {"modules": 0, "chats": 1}
    assert [c["id"] for c in subject_page["conversations"]] == [general["id"]]
