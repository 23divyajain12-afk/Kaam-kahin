from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Assignment, AssignmentMember, Team, TeamInvitation, TeamMember


def signup(client: TestClient, name: str, mobile: str, role: str) -> dict:
    response = client.post(
        "/api/auth/signup",
        json={
            "full_name": name,
            "mobile": mobile,
            "password": "mypassword9",
            "role": role,
            "consent": True,
            "language": "hi",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["user"]


def login(client: TestClient, mobile: str) -> None:
    client.post("/api/auth/logout")
    response = client.post(
        "/api/auth/login",
        json={"mobile": mobile, "password": "mypassword9"},
    )
    assert response.status_code == 200, response.text


def create_published_job(client: TestClient) -> tuple[str, int]:
    skills = client.get("/api/skills").json()["skills"]
    painting = next(skill for skill in skills if skill["slug"] == "painting")
    response = client.post(
        "/api/jobs",
        json={
            "skill_id": painting["id"],
            "title": "Painting team",
            "workers_required": 3,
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
    assert response.status_code == 201, response.text
    job_id = response.json()["id"]
    publish = client.post(f"/api/jobs/{job_id}/publish")
    assert publish.status_code == 200, publish.text
    return job_id, painting["id"]


def apply_and_add_skill(client: TestClient, job_id: str, skill_id: int) -> dict:
    skills = client.put(
        "/api/workers/skills",
        json=[{"skill_id": skill_id, "years": 4, "is_primary": True}],
    )
    assert skills.status_code == 200, skills.text
    applied = client.post(f"/api/jobs/{job_id}/applications", json={})
    assert applied.status_code == 201, applied.text
    return applied.json()


def test_ramesh_acceptance_flow_creates_pending_assignment(client: TestClient, db_session: Session):
    employer = signup(client, "Sunil Contractor", "9876555001", "employer")
    job_id, skill_id = create_published_job(client)
    client.post("/api/auth/logout")

    ramesh = signup(client, "Ramesh Kumar", "9876555002", "worker")
    ramesh_application = apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")

    amit = signup(client, "Amit Jadhav", "9876555003", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")

    suresh = signup(client, "Suresh Shinde", "9876555004", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")

    login(client, "9876555002")
    team = client.post("/api/teams", json={"job_id": job_id, "target_size": 3})
    assert team.status_code == 201, team.text
    team_id = team.json()["id"]

    amit_invite = client.post(f"/api/teams/{team_id}/invite", json={"worker_id": amit["id"]})
    assert amit_invite.status_code == 201, amit_invite.text
    suresh_invite = client.post(f"/api/teams/{team_id}/invite", json={"worker_id": suresh["id"]})
    assert suresh_invite.status_code == 201, suresh_invite.text

    login(client, "9876555003")
    accepted_amit = client.post(
        f"/api/team-invitations/{amit_invite.json()['id']}/respond",
        json={"decision": "accept"},
    )
    assert accepted_amit.status_code == 200, accepted_amit.text

    login(client, "9876555004")
    accepted_suresh = client.post(
        f"/api/team-invitations/{suresh_invite.json()['id']}/respond",
        json={"decision": "accept"},
    )
    assert accepted_suresh.status_code == 200, accepted_suresh.text

    login(client, "9876555002")
    submitted = client.post(f"/api/teams/{team_id}/submit")
    assert submitted.status_code == 200, submitted.text

    login(client, "9876555001")
    approved = client.post(f"/api/teams/{team_id}/approve")
    assert approved.status_code == 200, approved.text
    assignment = approved.json()
    assert assignment["status"] == "pending_confirmation"
    assert set(assignment["member_ids"]) == {ramesh["id"], amit["id"], suresh["id"]}

    db_assignment = db_session.get(Assignment, assignment["id"])
    assert db_assignment is not None
    assert db_assignment.status == "pending_confirmation"
    assert str(db_assignment.team_id) == team_id
    member_count = db_session.scalar(
        select(func.count())
        .select_from(AssignmentMember)
        .where(AssignmentMember.assignment_id == db_assignment.id)
    )
    assert member_count == 3


def test_only_invitee_can_answer(client: TestClient):
    employer = signup(client, "Only Employer", "9876555011", "employer")
    job_id, skill_id = create_published_job(client)
    client.post("/api/auth/logout")

    leader = signup(client, "Team Leader", "9876555012", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")
    invitee = signup(client, "Invitee", "9876555013", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")

    login(client, "9876555012")
    team = client.post("/api/teams", json={"job_id": job_id, "target_size": 2}).json()
    invite = client.post(
        f"/api/teams/{team['id']}/invite",
        json={"worker_id": invitee["id"]},
    ).json()

    response = client.post(
        f"/api/team-invitations/{invite['id']}/respond",
        json={"decision": "accept"},
    )
    assert response.status_code == 403


def test_no_double_team_per_job_and_size_cap(client: TestClient):
    signup(client, "Cap Employer", "9876555021", "employer")
    job_id, skill_id = create_published_job(client)
    client.post("/api/auth/logout")

    leader = signup(client, "Cap Leader", "9876555022", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")
    member = signup(client, "Cap Member", "9876555023", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")

    login(client, "9876555022")
    team = client.post("/api/teams", json={"job_id": job_id, "target_size": 2})
    assert team.status_code == 201
    team_id = team.json()["id"]
    duplicate = client.post("/api/teams", json={"job_id": job_id, "target_size": 3})
    assert duplicate.status_code == 409

    invite = client.post(
        f"/api/teams/{team_id}/invite",
        json={"worker_id": member["id"]},
    )
    assert invite.status_code == 201
    login(client, "9876555023")
    accepted = client.post(
        f"/api/team-invitations/{invite.json()['id']}/respond",
        json={"decision": "accept"},
    )
    assert accepted.status_code == 200

    login(client, "9876555022")
    third_user = signup(client, "Third Member", "9876555024", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    login(client, "9876555022")
    over_cap = client.post(
        f"/api/teams/{team_id}/invite",
        json={"worker_id": third_user["id"]},
    )
    assert over_cap.status_code == 409


def test_expired_and_rejected_invitations_do_not_add_members(client: TestClient, db_session: Session):
    signup(client, "Reject Employer", "9876555031", "employer")
    job_id, skill_id = create_published_job(client)
    client.post("/api/auth/logout")

    leader = signup(client, "Reject Leader", "9876555032", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")
    invitee = signup(client, "Reject Invitee", "9876555033", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")

    login(client, "9876555032")
    team = client.post("/api/teams", json={"job_id": job_id, "target_size": 2}).json()
    invite = client.post(
        f"/api/teams/{team['id']}/invite",
        json={"worker_id": invitee["id"]},
    ).json()

    login(client, "9876555033")
    rejected = client.post(
        f"/api/team-invitations/{invite['id']}/respond",
        json={"decision": "reject"},
    )
    assert rejected.status_code == 200
    member = db_session.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team["id"],
            TeamMember.worker_id == invitee["id"],
        )
    )
    assert member is None

    login(client, "9876555032")
    invite2 = client.post(
        f"/api/teams/{team['id']}/invite",
        json={"worker_id": invitee["id"]},
    )
    assert invite2.status_code == 409


def test_invitation_expiry_and_employer_only_approval(client: TestClient, db_session: Session):
    employer = signup(client, "Approval Employer", "9876555041", "employer")
    job_id, skill_id = create_published_job(client)
    client.post("/api/auth/logout")

    leader = signup(client, "Approval Leader", "9876555042", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")
    invitee = signup(client, "Approval Invitee", "9876555043", "worker")
    apply_and_add_skill(client, job_id, skill_id)
    client.post("/api/auth/logout")

    login(client, "9876555042")
    team = client.post("/api/teams", json={"job_id": job_id, "target_size": 2}).json()
    invite = client.post(
        f"/api/teams/{team['id']}/invite",
        json={"worker_id": invitee["id"]},
    ).json()

    invitation_row = db_session.get(TeamInvitation, invite["id"])
    from datetime import datetime, timezone
    invitation_row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()

    login(client, "9876555043")
    expired = client.post(
        f"/api/team-invitations/{invite['id']}/respond",
        json={"decision": "accept"},
    )
    assert expired.status_code == 410

    login(client, "9876555042")
    forbidden = client.post(f"/api/teams/{team['id']}/approve")
    assert forbidden.status_code == 403
