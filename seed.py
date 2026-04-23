"""
Seed script — run once after setting up your database.
Usage: python seed.py
"""

import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

from src.database import Base
from src.models import (
    Institution, User, Batch, BatchTrainer, BatchStudent,
    BatchInvite, Session, Attendance, RoleEnum, AttendanceStatusEnum
)
from src.auth import hash_password
import secrets


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    print("Clearing existing data...")
    db.query(Attendance).delete()
    db.query(BatchStudent).delete()
    db.query(BatchTrainer).delete()
    db.query(BatchInvite).delete()
    db.query(Session).delete()
    db.query(Batch).delete()
    db.query(User).delete()
    db.query(Institution).delete()
    db.commit()

    print("Seeding institutions...")
    inst1 = Institution(name="Tech Institute Bangalore")
    inst2 = Institution(name="Skills Academy Mumbai")
    db.add_all([inst1, inst2])
    db.commit()

    print("Seeding users...")
    # Programme Manager
    pm = User(name="Programme Manager", email="pm@skillbridge.com",
              hashed_password=hash_password("pm@123"), role=RoleEnum.programme_manager)

    # Monitoring Officer
    mo = User(name="Monitor Officer", email="monitor@skillbridge.com",
              hashed_password=hash_password("monitor@123"), role=RoleEnum.monitoring_officer)

    # Institution admins
    inst_user1 = User(name="Institution Admin 1", email="inst1@skillbridge.com",
                      hashed_password=hash_password("inst@123"), role=RoleEnum.institution,
                      institution_id=inst1.id)
    inst_user2 = User(name="Institution Admin 2", email="inst2@skillbridge.com",
                      hashed_password=hash_password("inst@123"), role=RoleEnum.institution,
                      institution_id=inst2.id)

    # Trainers
    t1 = User(name="Trainer Alice", email="alice@skillbridge.com",
              hashed_password=hash_password("trainer@123"), role=RoleEnum.trainer,
              institution_id=inst1.id)
    t2 = User(name="Trainer Bob", email="bob@skillbridge.com",
              hashed_password=hash_password("trainer@123"), role=RoleEnum.trainer,
              institution_id=inst1.id)
    t3 = User(name="Trainer Carol", email="carol@skillbridge.com",
              hashed_password=hash_password("trainer@123"), role=RoleEnum.trainer,
              institution_id=inst2.id)
    t4 = User(name="Trainer Dave", email="dave@skillbridge.com",
              hashed_password=hash_password("trainer@123"), role=RoleEnum.trainer,
              institution_id=inst2.id)

    # Students (15)
    students = []
    student_names = [
        "Ravi Kumar", "Priya Sharma", "Amit Singh", "Neha Patel", "Rahul Verma",
        "Anjali Mehta", "Suresh Nair", "Deepa Reddy", "Karan Joshi", "Pooja Iyer",
        "Vijay Rao", "Sunita Das", "Mohit Gupta", "Kavya Pillai", "Arjun Menon"
    ]
    for i, name in enumerate(student_names):
        email = f"student{i+1}@skillbridge.com"
        s = User(name=name, email=email,
                 hashed_password=hash_password("student@123"),
                 role=RoleEnum.student)
        students.append(s)

    db.add_all([pm, mo, inst_user1, inst_user2, t1, t2, t3, t4] + students)
    db.commit()

    print("Seeding batches...")
    batch1 = Batch(name="Python Fundamentals - Batch A", institution_id=inst1.id)
    batch2 = Batch(name="Web Development - Batch B", institution_id=inst1.id)
    batch3 = Batch(name="Data Science - Batch C", institution_id=inst2.id)
    db.add_all([batch1, batch2, batch3])
    db.commit()

    print("Assigning trainers to batches...")
    db.add_all([
        BatchTrainer(batch_id=batch1.id, trainer_id=t1.id),
        BatchTrainer(batch_id=batch2.id, trainer_id=t2.id),
        BatchTrainer(batch_id=batch3.id, trainer_id=t3.id),
        BatchTrainer(batch_id=batch3.id, trainer_id=t4.id),  # batch3 has 2 trainers
    ])
    db.commit()

    print("Enrolling students in batches...")
    # batch1: students 0-4, batch2: students 5-9, batch3: students 10-14
    for s in students[0:5]:
        db.add(BatchStudent(batch_id=batch1.id, student_id=s.id))
    for s in students[5:10]:
        db.add(BatchStudent(batch_id=batch2.id, student_id=s.id))
    for s in students[10:15]:
        db.add(BatchStudent(batch_id=batch3.id, student_id=s.id))
    db.commit()

    print("Creating sessions...")
    sessions_data = [
        (batch1.id, t1.id, "Intro to Python", "2024-01-10", "09:00", "11:00"),
        (batch1.id, t1.id, "Data Types & Variables", "2024-01-12", "09:00", "11:00"),
        (batch1.id, t1.id, "Control Flow", "2024-01-15", "09:00", "11:00"),
        (batch2.id, t2.id, "HTML Basics", "2024-01-10", "14:00", "16:00"),
        (batch2.id, t2.id, "CSS Styling", "2024-01-12", "14:00", "16:00"),
        (batch3.id, t3.id, "Intro to Data Science", "2024-01-11", "10:00", "12:00"),
        (batch3.id, t3.id, "NumPy & Pandas", "2024-01-13", "10:00", "12:00"),
        (batch3.id, t4.id, "Data Visualisation", "2024-01-16", "10:00", "12:00"),
    ]

    session_objs = []
    for batch_id, trainer_id, title, date, start, end in sessions_data:
        sess = Session(batch_id=batch_id, trainer_id=trainer_id, title=title,
                       date=date, start_time=start, end_time=end)
        db.add(sess)
        session_objs.append(sess)
    db.commit()

    print("Marking attendance...")
    statuses = [AttendanceStatusEnum.present, AttendanceStatusEnum.present,
                AttendanceStatusEnum.late, AttendanceStatusEnum.present,
                AttendanceStatusEnum.absent]

    # batch1 sessions: students[0:5]
    for sess in session_objs[0:3]:
        for i, student in enumerate(students[0:5]):
            db.add(Attendance(session_id=sess.id, student_id=student.id,
                              status=statuses[i % len(statuses)]))

    # batch2 sessions: students[5:10]
    for sess in session_objs[3:5]:
        for i, student in enumerate(students[5:10]):
            db.add(Attendance(session_id=sess.id, student_id=student.id,
                              status=statuses[i % len(statuses)]))

    # batch3 sessions: students[10:15]
    for sess in session_objs[5:8]:
        for i, student in enumerate(students[10:15]):
            db.add(Attendance(session_id=sess.id, student_id=student.id,
                              status=statuses[i % len(statuses)]))

    db.commit()

    print("\n✅ Seed complete! Test accounts:")
    print("  pm@skillbridge.com           / pm@123         (programme_manager)")
    print("  monitor@skillbridge.com      / monitor@123    (monitoring_officer)")
    print("  inst1@skillbridge.com        / inst@123       (institution)")
    print("  inst2@skillbridge.com        / inst@123       (institution)")
    print("  alice@skillbridge.com        / trainer@123    (trainer, batch 1)")
    print("  bob@skillbridge.com          / trainer@123    (trainer, batch 2)")
    print("  carol@skillbridge.com        / trainer@123    (trainer, batch 3)")
    print("  dave@skillbridge.com         / trainer@123    (trainer, batch 3)")
    print("  student1@skillbridge.com     / student@123    (student, batch 1)")
    print("  student6@skillbridge.com     / student@123    (student, batch 2)")
    print("  student11@skillbridge.com    / student@123    (student, batch 3)")
    print(f"\n  Institutions: {inst1.id}, {inst2.id}")
    print(f"  Batches: {batch1.id}, {batch2.id}, {batch3.id}")
    print(f"  Sessions: {[s.id for s in session_objs]}")

    db.close()


if __name__ == "__main__":
    seed()
