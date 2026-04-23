# SkillBridge Attendance API

## 🔗 Live API

(Local) http://localhost:8000

---

## ⚙️ Setup Instructions

```bash
git clone <your-repo>
cd skillbridge

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
```

Edit `.env`:

```
DATABASE_URL=sqlite:///./skillbridge.db
SECRET_KEY=your-secret-key
```

Run:

```bash
python -m uvicorn src.main:app --reload
```

---

## 🔐 Authentication

### Signup

```bash
curl -X POST http://localhost:8000/auth/signup \
-H "Content-Type: application/json" \
-d '{"name":"Test","email":"test@test.com","password":"123","role":"student"}'
```

### Login

```bash
curl -X POST http://localhost:8000/auth/login \
-H "Content-Type: application/json" \
-d '{"email":"test@test.com","password":"123"}'
```

---

## 🔑 Roles

* student
* trainer
* institution
* programme_manager
* monitoring_officer

---

## 🚀 Features Implemented

* JWT Authentication
* Role-Based Access Control (RBAC)
* Batch Management
* Invite-based Enrollment
* Session Creation
* Attendance Tracking
* Monitoring Officer Secure Access

---

## ⚠️ Limitations

* SQLite used for simplicity (can migrate to PostgreSQL)
* Minimal validation on time/date formats
* No pagination on summary endpoints

---

## 💡 Future Improvements

* Token revocation
* Better logging
* Rate limiting
* UI dashboard

---

## 🧠 Design Decisions

* RBAC enforced via FastAPI dependencies
* JWT used for stateless authentication
* Separate monitoring token for secure read-only access

---

## 🔥 Status

Core functionality completed and tested.
