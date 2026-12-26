# Smart Internship Management System

DTI412 Special Topic in Application Development - Lab 05 (authentication, RBAC, secrets),
Lab 06 (REST API with Django REST Framework) and Lab 07 (ViewSets and routers).

The code as submitted for Lab 06 is in [commit 9f61e19](../../tree/9f61e19).

## Setup

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then set your own SECRET_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --password "<choose one>"   # groups + demo_student, demo_lecturer, demo_admin
python manage.py runserver
```

Run the tests with `python manage.py test`.

## REST API (Lab 07)

`DefaultRouter` generates these URLs. All of them need a login (session or HTTP Basic).

| Method | URL | Purpose |
| --- | --- | --- |
| GET, POST | `/api/v1/students/` | List or create student profiles |
| GET, PUT, PATCH, DELETE | `/api/v1/students/<id>/` | One profile |
| GET, POST | `/api/v1/requests/` | List or create internship requests |
| GET, PUT, PATCH, DELETE | `/api/v1/requests/<id>/` | One request |
| POST | `/api/v1/requests/<id>/approve/`, `/reject/` | Lecturers and admins only |

- **Filter and search:** `/api/v1/requests/?status=APPROVED&search=TechCorp`
- **Permissions:** students create and edit only their own records, admins can edit all, everyone else can only read.
- **Nested profile:** send `student_detail` with a request to create or update your own student profile.

Import `postman/internship-api.postman_collection.json` into Postman and set the `password` collection
variable to the one you used with `seed_demo`.
