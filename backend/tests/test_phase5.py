from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Agreement,
    Assignment,
    AuditLog,
    Complaint,
    EmployerProfile,
    Job,
    Notification,
    Payment,
    Rating,
    WorkerProfile,
)
from app.services.rating_service import moderate_rating
from test_phase4 import _accept_all, _confirm, _create_assignment, _login, _propose, _signup


def _agree_assignment(client: TestClient, scenario: dict) -> dict:
    _accept_all(client, scenario)
    _login(client, scenario["people"][0]["mobile"])
    proposal = _propose(client, scenario["assignment"]["id"], amount=800)
    for mobile in [
        scenario["employer_mobile"],
        scenario["people"][1]["mobile"],
        scenario["people"][2]["mobile"],
    ]:
        response = _confirm(client, proposal, mobile)
        assert response.status_code == 200, response.text
    return proposal


def _complete_assignment(client: TestClient, scenario: dict, finisher_mobile: str | None = None) -> None:
    assignment_id = scenario["assignment"]["id"]
    _login(client, scenario["employer_mobile"])
    started = client.post(f"/api/assignments/{assignment_id}/start")
    assert started.status_code == 200, started.text
    _login(client, finisher_mobile or scenario["employer_mobile"])
    completed = client.post(f"/api/assignments/{assignment_id}/complete")
    assert completed.status_code == 200, completed.text


def _submit_rating(
    client: TestClient,
    *,
    assignment_id: str,
    reviewee_id: str,
    mobile: str,
    overall: int,
    categories: dict | None = None,
    comment: str = "Good work",
):
    _login(client, mobile)
    return client.post(
        "/api/ratings",
        json={
            "assignment_id": assignment_id,
            "reviewee_id": reviewee_id,
            "overall": overall,
            "categories": categories or {},
            "comment": comment,
        },
    )


def test_assignment_lifecycle_job_sync_and_team_leader_completion(client: TestClient, db_session: Session):
    scenario = _create_assignment(client)
    _agree_assignment(client, scenario)
    assignment_id = scenario["assignment"]["id"]
    job = db_session.get(Job, scenario["job_id"])

    _login(client, scenario["people"][0]["mobile"])
    denied_start = client.post(f"/api/assignments/{assignment_id}/start")
    assert denied_start.status_code == 403
    _login(client, scenario["employer_mobile"])
    early_complete = client.post(f"/api/assignments/{assignment_id}/complete")
    assert early_complete.status_code == 400
    started = client.post(f"/api/assignments/{assignment_id}/start")
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"
    assert job.status == "in_progress"

    _login(client, scenario["people"][0]["mobile"])
    completed = client.post(f"/api/assignments/{assignment_id}/complete")
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    assert job.status == "completed"
    assert db_session.scalar(
        select(func.count()).select_from(AuditLog).where(
            AuditLog.entity_id == job.id,
            AuditLog.action.in_(("job.status.in_progress", "job.status.completed")),
        )
    ) == 2
    assert db_session.scalar(
        select(func.count()).select_from(AuditLog).where(
            AuditLog.entity_id == UUID(assignment_id),
            AuditLog.action.in_(("assignment.status.in_progress", "assignment.status.completed")),
        )
    ) == 2
    rating_prompts = db_session.scalars(
        select(Notification).where(
            Notification.entity_id == assignment_id,
            Notification.type == "rating_prompt",
        )
    ).all()
    assert len(rating_prompts) == 4


def test_ratings_require_completed_assignment_and_accepted_parties(client: TestClient):
    scenario = _create_assignment(client)
    assignment_id = scenario["assignment"]["id"]
    _login(client, scenario["people"][0]["mobile"])
    accepted = client.post(f"/api/assignments/{assignment_id}/accept")
    assert accepted.status_code == 200
    _login(client, scenario["people"][0]["mobile"])
    not_completed = client.post(
        "/api/ratings",
        json={
            "assignment_id": assignment_id,
            "reviewee_id": scenario["employer"]["id"],
            "overall": 5,
            "categories": {},
        },
    )
    assert not_completed.status_code == 400
    assert not_completed.json()["error"]["code"] == "RATING_REQUIRES_COMPLETED"

    _login(client, scenario["people"][0]["mobile"])
    proposal = _propose(client, assignment_id, amount=800)
    accepted_proposer = _confirm(client, proposal, scenario["employer_mobile"])
    assert accepted_proposer.status_code == 200
    _complete_assignment(client, scenario)

    _login(client, scenario["people"][1]["mobile"])
    unaccepted = client.post(
        "/api/ratings",
        json={
            "assignment_id": assignment_id,
            "reviewee_id": scenario["employer"]["id"],
            "overall": 5,
            "categories": {},
        },
    )
    assert unaccepted.status_code == 403

    outsider = _signup(client, "Outside Worker", "9876561199", "worker")
    outsider_attempt = client.post(
        "/api/ratings",
        json={
            "assignment_id": assignment_id,
            "reviewee_id": scenario["employer"]["id"],
            "overall": 5,
            "categories": {},
        },
    )
    assert outsider_attempt.status_code == 403


def test_rating_edit_duplicate_independent_sides_and_reputation_moderation(
    client: TestClient, db_session: Session
):
    scenario = _create_assignment(client)
    _agree_assignment(client, scenario)
    _complete_assignment(client, scenario)
    assignment_id = scenario["assignment"]["id"]
    employer_id = scenario["employer"]["id"]
    people = scenario["people"]

    employer_first = _submit_rating(
        client,
        assignment_id=assignment_id,
        reviewee_id=people[0]["user"]["id"],
        mobile=scenario["employer_mobile"],
        overall=5,
        categories={"quality": True, "punctuality": True},
        comment="Careful work",
    )
    assert employer_first.status_code == 201, employer_first.text
    worker_first = _submit_rating(
        client,
        assignment_id=assignment_id,
        reviewee_id=employer_id,
        mobile=people[0]["mobile"],
        overall=5,
        categories={"payment": True, "fair_wage": True},
        comment="Paid on time; contact 9876543210",
    )
    assert worker_first.status_code == 201, worker_first.text

    invalid_null_patch = client.patch(
        f"/api/ratings/{worker_first.json()['id']}",
        json={"overall": None},
    )
    assert invalid_null_patch.status_code == 422
    invalid_categories_patch = client.patch(
        f"/api/ratings/{worker_first.json()['id']}",
        json={"categories": None},
    )
    assert invalid_categories_patch.status_code == 422

    duplicate = _submit_rating(
        client,
        assignment_id=assignment_id,
        reviewee_id=employer_id,
        mobile=people[0]["mobile"],
        overall=4,
    )
    assert duplicate.status_code == 409

    worker_to_worker = _submit_rating(
        client,
        assignment_id=assignment_id,
        reviewee_id=people[1]["user"]["id"],
        mobile=people[0]["mobile"],
        overall=4,
    )
    assert worker_to_worker.status_code == 403
    assert worker_to_worker.json()["error"]["code"] == "WORKERS_CANNOT_RATE_WORKERS"

    for person, score in zip(people[1:], (3, 4)):
        response = _submit_rating(
            client,
            assignment_id=assignment_id,
            reviewee_id=employer_id,
            mobile=person["mobile"],
            overall=score,
            categories={"behaviour": True},
            comment=f"Review from {person['user']['full_name']}",
        )
        assert response.status_code == 201, response.text

    employer_profile = db_session.get(EmployerProfile, employer_id)
    assert employer_profile.rating_count == 3
    assert employer_profile.rating_avg == Decimal("4.00")
    assert employer_profile.rating_categories == {
        "payment": 1.0,
        "fair_wage": 1.0,
        "behaviour": 1.0,
    }

    _login(client, people[0]["mobile"])
    edited = client.patch(
        f"/api/ratings/{worker_first.json()['id']}",
        json={
            "overall": 1,
            "categories": {"payment": False},
            "comment": "Paid late; call 9876543210",
        },
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["rating_avg"] == 2.67
    assert employer_profile.rating_count == 3
    assert employer_profile.rating_avg == Decimal("2.67")
    assert employer_profile.rating_categories == {"payment": 0.0, "behaviour": 1.0}

    worker_profile = db_session.get(WorkerProfile, people[0]["user"]["id"])
    assert worker_profile.rating_avg == Decimal("5.00")
    assert worker_profile.rating_categories == {"quality": 1.0, "punctuality": 1.0}

    rating = db_session.get(Rating, worker_first.json()["id"])
    rating.edit_until = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()
    locked_edit = client.patch(
        f"/api/ratings/{rating.id}",
        json={"overall": 2},
    )
    assert locked_edit.status_code == 403
    assert locked_edit.json()["error"]["code"] == "RATING_EDIT_WINDOW_CLOSED"

    employer_ratings = client.get(f"/api/users/{employer_id}/ratings")
    assert employer_ratings.status_code == 200
    public_profile = employer_ratings.json()
    assert public_profile["rating_count"] == 3
    assert len(public_profile["ratings"]) == 3
    assert len(public_profile["latest_comments"]) == 3
    assert "mobile" not in str(public_profile).lower()
    assert "9876543210" not in str(public_profile)
    assert "[hidden number]" in str(public_profile)
    worker_profile_public = client.get(
        f"/api/users/{people[0]['user']['id']}/ratings?role=worker"
    )
    assert worker_profile_public.status_code == 200
    assert worker_profile_public.json()["profile_role"] == "worker"
    assert worker_profile_public.json()["rating_count"] == 1

    _login(client, scenario["employer_mobile"])
    reported = client.post(
        f"/api/ratings/{worker_first.json()['id']}/report",
        json={"description": "This review is not genuine."},
    )
    assert reported.status_code == 201, reported.text
    assert reported.json()["rating_status"] == "flagged"
    assert reported.json()["rating_count"] == 2
    assert reported.json()["rating_avg"] == 3.5

    restored = moderate_rating(db_session, rating.id, "publish")
    assert restored["rating_count"] == 3
    assert restored["rating_avg"] == 2.67
    removed = moderate_rating(db_session, rating.id, "remove")
    assert removed["rating_count"] == 2
    assert removed["rating_avg"] == 3.5


def test_payment_claim_confirmation_and_dispute_do_not_change_agreement(
    client: TestClient, db_session: Session
):
    scenario = _create_assignment(client)
    proposal = _agree_assignment(client, scenario)
    _complete_assignment(client, scenario)
    assignment_id = scenario["assignment"]["id"]
    agreement_before = db_session.scalar(
        select(Agreement).where(Agreement.assignment_id == assignment_id)
    )
    before = (agreement_before.id, agreement_before.proposal_id, agreement_before.final_amount)

    _login(client, scenario["employer_mobile"])
    complaint_response = client.post(
        "/api/complaints",
        json={
            "assignment_id": assignment_id,
            "category": "payment",
            "description": "Payment has not been received.",
            "against_user": scenario["people"][0]["user"]["id"],
        },
    )
    assert complaint_response.status_code == 201, complaint_response.text
    assert db_session.get(Complaint, complaint_response.json()["id"]).category == "payment"
    created = client.post(
        f"/api/assignments/{assignment_id}/payments",
        json={
            "payee_id": scenario["people"][0]["user"]["id"],
            "amount": 800,
            "note": "Paid in cash",
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "paid_claimed"
    forbidden_confirm = client.post(f"/api/payments/{created.json()['id']}/confirm")
    assert forbidden_confirm.status_code == 403

    _login(client, scenario["people"][0]["mobile"])
    confirmed = client.post(f"/api/payments/{created.json()['id']}/confirm")
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["status"] == "paid_confirmed"

    _login(client, scenario["employer_mobile"])
    second_payment = client.post(
        f"/api/assignments/{assignment_id}/payments",
        json={"payee_id": scenario["people"][1]["user"]["id"], "amount": 800},
    )
    assert second_payment.status_code == 201
    disputed = client.post(
        f"/api/payments/{second_payment.json()['id']}/dispute",
        json={"note": "Amount is under discussion."},
    )
    assert disputed.status_code == 200
    assert disputed.json()["status"] == "disputed"

    assignment = db_session.get(Assignment, assignment_id)
    job = db_session.get(Job, scenario["job_id"])
    agreement_after = db_session.get(Agreement, before[0])
    assert assignment.status == "completed"
    assert job.status == "completed"
    assert (agreement_after.id, agreement_after.proposal_id, agreement_after.final_amount) == before
    assert db_session.get(Payment, created.json()["id"]).status == "paid_confirmed"
