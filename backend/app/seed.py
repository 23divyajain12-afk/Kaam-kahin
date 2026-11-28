"""Idempotent seed script for skill catalog and optional demo users."""

from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.database import SessionLocal, db_available
from app.models import EmployerProfile, Job, Skill, User, WorkerProfile, WorkerSkill
from app.security import hash_password

logger = logging.getLogger(__name__)

SKILL_CATALOG = [
    {"slug": "painting", "name_en": "Painting", "name_hi": "पेंटिंग", "name_mr": "रंगकाम", "icon": "paint"},
    {"slug": "masonry", "name_en": "Masonry", "name_hi": "मिस्त्री", "name_mr": "गवंडी", "icon": "brick"},
    {"slug": "plumbing", "name_en": "Plumbing", "name_hi": "प्लंबिंग", "name_mr": "प्लंबिंग", "icon": "pipe"},
    {"slug": "electrical", "name_en": "Electrical", "name_hi": "बिजली का काम", "name_mr": "वीज काम", "icon": "bolt"},
    {"slug": "carpentry", "name_en": "Carpentry", "name_hi": "बढ़ई", "name_mr": "सुतारकाम", "icon": "saw"},
    {"slug": "tiling", "name_en": "Tiling", "name_hi": "टाइल", "name_mr": "टाईल्स", "icon": "grid"},
    {"slug": "helper", "name_en": "Helper", "name_hi": "हेल्पर", "name_mr": "मदतनीस", "icon": "hand"},
    {"slug": "loading", "name_en": "Loading / Unloading", "name_hi": "लोडिंग", "name_mr": "हमाली", "icon": "box"},
    {"slug": "welding", "name_en": "Welding", "name_hi": "वेल्डिंग", "name_mr": "वेल्डिंग", "icon": "spark"},
    {"slug": "driving", "name_en": "Driving", "name_hi": "ड्राइविंग", "name_mr": "ड्रायव्हिंग", "icon": "wheel"},
    {"slug": "other", "name_en": "Other", "name_hi": "अन्य", "name_mr": "इतर", "icon": "plus"},
]

DEMO_WORKERS = [
    {"mobile": "+919800000001", "full_name": "रमेश कुमार", "skill": "painting", "years": 4, "area": "Hinjewadi", "wage": 700},
    {"mobile": "+919800000002", "full_name": "अमित जाधव", "skill": "painting", "years": 3, "area": "Wakad", "wage": 700},
    {"mobile": "+919800000003", "full_name": "सुरेश शिंदे", "skill": "masonry", "years": 6, "area": "Baner", "wage": 900},
    {"mobile": "+919800000004", "full_name": "विकास पाटिल", "skill": "plumbing", "years": 5, "area": "Hinjewadi", "wage": 800},
    {"mobile": "+919800000005", "full_name": "महेश वर्मा", "skill": "helper", "years": 2, "area": "Pimpri", "wage": 550},
]

DEMO_EMPLOYERS = [
    {"mobile": "+919900000001", "full_name": "सुनील ठेकेदार", "business_name": "सुनील बिल्डर्स", "type": "contractor", "area": "Hinjewadi"},
    {"mobile": "+919900000002", "full_name": "राजेश देशमुख", "business_name": "देशमुख कंस्ट्रक्शन", "type": "company", "area": "Baner"},
]


def seed_skills(db: Session) -> dict[str, int]:
    existing = {s.slug: s for s in db.scalars(select(Skill)).all()}
    for item in SKILL_CATALOG:
        if item["slug"] not in existing:
            s = Skill(**item)
            db.add(s)
            db.flush()
            existing[item["slug"]] = s
    db.commit()

    # Seed 3 open demo jobs around Hinjewadi, Pune if none exist
    if not db.scalar(select(Job.id).limit(1)):
        emp1 = db.scalar(select(User).where(User.mobile == "+919900000001"))
        emp2 = db.scalar(select(User).where(User.mobile == "+919900000002"))
        tomorrow = date.today() + timedelta(days=1)
        demo_jobs = [
            {
                "employer_id": emp1.id,
                "skill_id": skill_map["painting"],
                "title": "पेंटिंग का काम · हिंजेवाड़ी",
                "description": "5 पेंटर चाहिए, दीवार पेंटिंग",
                "workers_required": 5,
                "work_date": tomorrow,
                "start_time": time(9, 0),
                "end_time": time(18, 0),
                "offered_wage": 700,
                "wage_type": "per_day",
                "payment_basis": "per_worker",
                "lat": 18.5913,
                "lng": 73.7389,
                "area": "Hinjewadi",
                "city": "Pune",
                "status": "published",
                "published_at": now,
            },
            {
                "employer_id": emp2.id,
                "skill_id": skill_map["masonry"],
                "title": "मिस्त्री · बाणेर",
                "description": "2 अनुभवी मिस्त्री चाहिए",
                "workers_required": 2,
                "work_date": tomorrow + timedelta(days=1),
                "start_time": time(8, 0),
                "end_time": time(17, 0),
                "offered_wage": 900,
                "wage_type": "per_day",
                "payment_basis": "per_worker",
                "lat": 18.5590,
                "lng": 73.7868,
                "area": "Baner",
                "city": "Pune",
                "status": "published",
                "published_at": now,
            },
            {
                "employer_id": emp1.id,
                "skill_id": skill_map["plumbing"],
                "title": "प्लंबिंग · वाकड",
                "description": "बाथरूम पाइप फिटिंग",
                "workers_required": 1,
                "work_date": tomorrow,
                "start_time": time(10, 0),
                "end_time": time(18, 0),
                "offered_wage": 800,
                "wage_type": "per_day",
                "payment_basis": "per_worker",
                "lat": 18.5987,
                "lng": 73.7688,
                "area": "Wakad",
                "city": "Pune",
                "status": "published",
                "published_at": now,
            },
        ]
        for dj in demo_jobs:
            if dj["employer_id"]:
                db.add(Job(**dj))
        db.commit()
    return {slug: s.id for slug, s in existing.items()}


def seed_demo_users(db: Session, skill_map: dict[str, int]) -> None:
    now = datetime.now(timezone.utc)
    demo_pw_hash = hash_password("demo1234")

    for w in DEMO_WORKERS:
        if db.scalar(select(User).where(User.mobile == w["mobile"])):
            continue
        u = User(
            mobile=w["mobile"],
            full_name=w["full_name"],
            password_hash=demo_pw_hash,
            language="hi",
            is_worker=True,
            consent_at=now,
        )
        db.add(u)
        db.flush()
        db.add(
            WorkerProfile(
                user_id=u.id,
                experience_years=w["years"],
                preferred_wage=w["wage"],
                area=w["area"],
                city="Pune",
                lat=18.5913,
                lng=73.7389,
                languages=["hi", "mr"],
            )
        )
        sid = skill_map.get(w["skill"])
        if sid:
            db.add(WorkerSkill(worker_id=u.id, skill_id=sid, years=w["years"], is_primary=True))

    for e in DEMO_EMPLOYERS:
        if db.scalar(select(User).where(User.mobile == e["mobile"])):
            continue
        u = User(
            mobile=e["mobile"],
            full_name=e["full_name"],
            password_hash=demo_pw_hash,
            language="hi",
            is_employer=True,
            consent_at=now,
        )
        db.add(u)
        db.flush()
        db.add(
            EmployerProfile(
                user_id=u.id,
                business_name=e["business_name"],
                employer_type=e["type"],
                area=e["area"],
                city="Pune",
                lat=18.5913,
                lng=73.7389,
            )
        )
    db.commit()

    # Seed 3 open demo jobs around Hinjewadi, Pune if none exist
    if not db.scalar(select(Job.id).limit(1)):
        emp1 = db.scalar(select(User).where(User.mobile == "+919900000001"))
        emp2 = db.scalar(select(User).where(User.mobile == "+919900000002"))
        tomorrow = date.today() + timedelta(days=1)
        demo_jobs = [
            {
                "employer_id": emp1.id,
                "skill_id": skill_map["painting"],
                "title": "पेंटिंग का काम · हिंजेवाड़ी",
                "description": "5 पेंटर चाहिए, दीवार पेंटिंग",
                "workers_required": 5,
                "work_date": tomorrow,
                "start_time": time(9, 0),
                "end_time": time(18, 0),
                "offered_wage": 700,
                "wage_type": "per_day",
                "payment_basis": "per_worker",
                "lat": 18.5913,
                "lng": 73.7389,
                "area": "Hinjewadi",
                "city": "Pune",
                "status": "published",
                "published_at": now,
            },
            {
                "employer_id": emp2.id,
                "skill_id": skill_map["masonry"],
                "title": "मिस्त्री · बाणेर",
                "description": "2 अनुभवी मिस्त्री चाहिए",
                "workers_required": 2,
                "work_date": tomorrow + timedelta(days=1),
                "start_time": time(8, 0),
                "end_time": time(17, 0),
                "offered_wage": 900,
                "wage_type": "per_day",
                "payment_basis": "per_worker",
                "lat": 18.5590,
                "lng": 73.7868,
                "area": "Baner",
                "city": "Pune",
                "status": "published",
                "published_at": now,
            },
            {
                "employer_id": emp1.id,
                "skill_id": skill_map["plumbing"],
                "title": "प्लंबिंग · वाकड",
                "description": "बाथरूम पाइप फिटिंग",
                "workers_required": 1,
                "work_date": tomorrow,
                "start_time": time(10, 0),
                "end_time": time(18, 0),
                "offered_wage": 800,
                "wage_type": "per_day",
                "payment_basis": "per_worker",
                "lat": 18.5987,
                "lng": 73.7688,
                "area": "Wakad",
                "city": "Pune",
                "status": "published",
                "published_at": now,
            },
        ]
        for dj in demo_jobs:
            if dj["employer_id"]:
                db.add(Job(**dj))
        db.commit()


def run_seed() -> None:
    if not db_available or SessionLocal is None:
        logger.warning("Database unavailable; skipping seed.")
        return
    try:
        with SessionLocal() as db:
            skill_map = seed_skills(db)
            if config.SEED_DEMO_DATA:
                seed_demo_users(db, skill_map)
                logger.info("Seeded skill catalog and demo users.")
            else:
                logger.info("Seeded skill catalog.")
    except Exception as exc:
        logger.warning("Seed skipped: %s", exc)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_seed()
