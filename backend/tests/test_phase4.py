from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Agreement,
    AgreementConfirmation,
    Assignment,
    AssignmentMember,
    ContactPermission,
    Job,
    PriceProposal,
)


PASSWORD = "mypassword9"


def _signup(client: TestClient, name: str, mobile: str, role: str) -> dict:
    response = client.post(
        "/api/auth/signup",
        json={
            "full_name": name,
            "mobile": mobile,
            "password": PASSWORD,
            "role": role,
            "consent": True,
            "language": "en",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["user"]


def _login(client: TestClient, mobile: str) -> None:
    client.post("/api/auth/logout")
    response = client.post("/api/auth/login", json={"mobile": mobile, "password": PASSWORD})
    assert response.status_code == 200, response.text


def _create_assignment(client: TestClient, workers: int = 3) -> dict:
    employer = _signup(client, "Sunil Contractor", "9876561001", "employer")
    skill = next(item for item in client.get("/api/skills").json()["skills"] if item["slug"] == "painting")
    job = client.post(
        "/api/jobs",
        json={
            "skill_id": skill["id"],
            "title": "Painting",
            "workers_required": workers,
            "work_date": (date.today() + timedelta(days=1)).isoformat(),
            "start_time": "09:00",
            "end_time": "18:00",
            "offered_wage": 700,
            "wage_type": "per_day",
            "payment_basis": "per_worker",
            "lat": 18.5913,
            "lng": 73.7389,
            "area": "Hinjewadi",
            "city": "Pune",
        },
    )
    assert job.status_code == 201, job.text
    job_id = job.json()["id"]
    assert client.post(f"/api/jobs/{job_id}/publish").status_code == 200
    client.post("/api/auth/logout")

    people = []
    for index in range(workers):
        mobile = f"98765610{index + 2:02d}"
        person = _signup(client, ["Ramesh Kumar", "Amit Jadhav", "Suresh Shinde"][index], mobile, "worker")
        people.append({"user": person, "mobile": mobile})
        skills = client.put(
            "/api/workers/skills",
            json=[{"skill_id": skill["id"], "years": 4 + index, "is_primary": True}],
        )
        assert skills.status_code == 200, skills.text
        applied = client.post(f"/api/jobs/{job_id}/applications", json={})
        assert applied.status_code == 201, applied.text
        people[-1]["application_id"] = applied.json()["id"]
        client.post("/api/auth/logout")

    _login(client, people[0]["mobile"])
    team_response = client.post("/api/teams", json={"job_id": job_id, "target_size": workers})
    assert team_response.status_code == 201, team_response.text
    team_id = team_response.json()["id"]
    for person in people[1:]:
        invite = client.post(f"/api/teams/{team_id}/invite", json={"worker_id": person["user"]["id"]})
        assert invite.status_code == 201, invite.text
        person["invitation_id"] = invite.json()["id"]
    client.post("/api/auth/logout")

    for person in people[1:]:
        _login(client, person["mobile"])
        accepted = client.post(
            f"/api/team-invitations/{person['invitation_id']}/respond",
            json={"decision": "accept"},
        )
        assert accepted.status_code == 200, accepted.text
    _login(client, people[0]["mobile"])
    submitted = client.post(f"/api/teams/{team_id}/submit")
    assert submitted.status_code == 200, submitted.text
    _login(client, employer["mobile"])
    approved = client.post(f"/api/teams/{team_id}/approve")
    assert approved.status_code == 200, approved.text

    return {
        "employer": employer,
        "employer_mobile": "9876561001",
        "job_id": job_id,
        "team_id": team_id,
        "people": people,
        "assignment": approved.json(),
    }


def _accept_all(client: TestClient, scenario: dict) -> None:
    assignment_id = scenario["assignment"]["id"]
    for person in scenario["people"]:
        _login(client, person["mobile"])
        response = client.post(f"/api/assignments/{assignment_id}/accept")
        assert response.status_code == 200, response.text


def _propose(client: TestClient, assignment_id: str, amount: int = 800) -> dict:
    response = client.post(
        "/api/agreements/propose",
        json={
            "assignment_id": assignment_id,
            "amount": amount,
            "wage_type": "per_day",
            "payment_basis": "per_worker",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _confirm(client: TestClient, proposal: dict, mobile: str) -> dict:
    _login(client, mobile)
    return client.post(
        f"/api/agreements/{proposal['id']}/confirm",
        json={"amount": proposal["amount"], "payment_basis": proposal["payment_basis"]},
    )


def test_consent_contacts_only_allowed_pairs_and_cancel_revokes(client: TestClient, db_session: Session):
    scenario = _create_assignment(client)
    assignment_id = scenario["assignment"]["id"]
    employer = scenario["employer"]
    people = scenario["people"]

    _login(client, scenario["employer_mobile"])
    locked_before = client.get(f"/api/assignments/{assignment_id}/contacts")
    assert locked_before.status_code == 403
    assert locked_before.json()["error"]["code"] == "CONTACTS_LOCKED"

    _login(client, people[0]["mobile"])
    accepted = client.post(f"/api/assignments/{assignment_id}/accept")
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "contacts_unlocked"
    worker_contacts = client.get(f"/api/assignments/{assignment_id}/contacts")
    assert worker_contacts.status_code == 200
    assert [row["user_id"] for row in worker_contacts.json()["contacts"]] == [employer["id"]]
    assert worker_contacts.json()["contacts"][0]["mobile"] == employer["mobile"]

    _login(client, scenario["employer_mobile"])
    employer_contacts = client.get(f"/api/assignments/{assignment_id}/contacts")
    assert employer_contacts.status_code == 200
    assert [row["user_id"] for row in employer_contacts.json()["contacts"]] == [people[0]["user"]["id"]]
    assert employer_contacts.json()["contacts"][0]["mobile"] == people[0]["user"]["mobile"]

    _login(client, people[1]["mobile"])
    assert client.get(f"/api/assignments/{assignment_id}/contacts").status_code == 403
    declined = client.post(f"/api/assignments/{assignment_id}/decline")
    assert declined.status_code == 200
    assert people[1]["user"]["id"] not in declined.json()["member_ids"]
    assert client.get(f"/api/assignments/{assignment_id}/contacts").status_code == 403

    _login(client, scenario["employer_mobile"])
    cancelled = client.post(f"/api/assignments/{assignment_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert client.get(f"/api/assignments/{assignment_id}/contacts").status_code == 403
    active_permissions = db_session.scalars(
        select(ContactPermission).where(
            ContactPermission.assignment_id == assignment_id,
            ContactPermission.revoked_at.is_(None),
        )
    ).all()
    assert active_permissions == []


def test_every_member_declining_cancels_and_reopens_job(client: TestClient, db_session: Session):
    scenario = _create_assignment(client, workers=2)
    assignment_id = scenario["assignment"]["id"]

    for person in scenario["people"]:
        _login(client, person["mobile"])
        response = client.post(f"/api/assignments/{assignment_id}/decline")
        assert response.status_code == 200

    assignment = db_session.get(Assignment, assignment_id)
    assert assignment.status == "cancelled"
    job = db_session.get(Job, scenario["job_id"])
    assert job.status == "published"
    assert db_session.scalar(
        select(AssignmentMember).where(AssignmentMember.assignment_id == assignment.id)
    ) is None


def test_proposal_validation_confirmation_counter_and_full_history(client: TestClient, db_session: Session):
    scenario = _create_assignment(client)
    _accept_all(client, scenario)
    assignment_id = scenario["assignment"]["id"]
    proposer = scenario["people"][0]

    _login(client, proposer["mobile"])
    no_basis = client.post(
        "/api/agreements/propose",
        json={"assignment_id": assignment_id, "amount": 800, "wage_type": "per_day"},
    )
    assert no_basis.status_code == 422

    proposal = _propose(client, assignment_id)
    duplicate = client.post(
        "/api/agreements/propose",
        json={
            "assignment_id": assignment_id,
            "amount": 900,
            "wage_type": "per_day",
            "payment_basis": "per_worker",
        },
    )
    assert duplicate.status_code == 409

    self_confirm = client.post(
        f"/api/agreements/{proposal['id']}/confirm",
        json={"amount": 800, "payment_basis": "per_worker"},
    )
    assert self_confirm.status_code == 403

    _login(client, scenario["employer_mobile"])
    mismatch = client.post(
        f"/api/agreements/{proposal['id']}/confirm",
        json={"amount": 801, "payment_basis": "per_worker"},
    )
    assert mismatch.status_code == 422

    countered = client.post(
        f"/api/agreements/{proposal['id']}/reject",
        json={
            "counter": {
                "amount": 900,
                "wage_type": "per_day",
                "payment_basis": "per_worker",
            }
        },
    )
    assert countered.status_code == 200, countered.text
    assert countered.json()["status"] == "countered"
    counter = countered.json()["counter"]
    assert counter["version"] == 2
    assert counter["status"] == "pending"

    # The employer proposed the counter and has already assented; all workers confirm it.
    ramesh_confirm = _confirm(client, counter, scenario["people"][0]["mobile"])
    assert ramesh_confirm.status_code == 200, ramesh_confirm.text
    amit_confirm = _confirm(client, counter, scenario["people"][1]["mobile"])
    assert amit_confirm.status_code == 200, amit_confirm.text
    suresh_confirm = _confirm(client, counter, scenario["people"][2]["mobile"])
    assert suresh_confirm.status_code == 200, suresh_confirm.text
    assert suresh_confirm.json()["finalized"] is True
    assert suresh_confirm.json()["assignment_status"] == "assigned"
    confirmations = db_session.scalars(
        select(AgreementConfirmation).where(AgreementConfirmation.proposal_id == counter["id"])
    ).all()
    assert {str(item.user_id) for item in confirmations} == {
        str(scenario["employer"]["id"]),
        *(str(person["user"]["id"]) for person in scenario["people"]),
    }

    history = client.get(f"/api/assignments/{assignment_id}/agreement")
    assert history.status_code == 200, history.text
    history_data = history.json()
    assert history_data["agreement"]["proposal_id"] == counter["id"]
    assert [item["version"] for item in history_data["proposals"]] == [1, 2]
    assert history_data["proposals"][0]["status"] == "countered"
    assert history_data["proposals"][1]["status"] == "accepted"
    db_agreement = db_session.scalar(select(Agreement).where(Agreement.assignment_id == assignment_id))
    assert db_agreement.final_amount == Decimal("900")


def test_post_agreement_proposal_requires_fresh_party_confirmations(client: TestClient, db_session: Session):
    scenario = _create_assignment(client)
    _accept_all(client, scenario)
    assignment_id = scenario["assignment"]["id"]
    _login(client, scenario["people"][0]["mobile"])
    first = _propose(client, assignment_id, amount=800)
    for mobile in [scenario["employer_mobile"], scenario["people"][1]["mobile"], scenario["people"][2]["mobile"]]:
        result = _confirm(client, first, mobile)
        assert result.status_code == 200, result.text

    _login(client, scenario["people"][1]["mobile"])
    second = _propose(client, assignment_id, amount=850)
    assignment = db_session.get(Assignment, assignment_id)
    assert assignment.status == "negotiating"
    _login(client, scenario["employer_mobile"])
    employer_confirm = _confirm(client, second, scenario["employer_mobile"])
    assert employer_confirm.status_code == 200
    _login(client, scenario["people"][0]["mobile"])
    ramesh_confirm = _confirm(client, second, scenario["people"][0]["mobile"])
    assert ramesh_confirm.status_code == 200
    assert ramesh_confirm.json()["finalized"] is False
    assert db_session.get(Assignment, assignment_id).status == "negotiating"

    final = _confirm(client, second, scenario["people"][2]["mobile"])
    assert final.status_code == 200
    assert final.json()["finalized"] is True
    assert db_session.get(Assignment, assignment_id).status == "assigned"
