# Smart Internship Management System

DTI412 Special Topic in Application Development - Lab 05 (authentication, RBAC, secrets)
and Lab 06 (REST API with Django REST Framework).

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

## REST API (Lab 06)

| Method | URL | Success |
| --- | --- | --- |
| GET, POST | `/api/v1/internships/` | 200, 201 |
| GET, PUT, PATCH, DELETE | `/api/v1/internships/<id>/` | 200, 200, 200, 204 |

Reading is open, as in the lab handout. Writing needs a login (session or HTTP Basic), and only the
owning student or an Admin can change a request.

Import `postman/internship-api.postman_collection.json` into Postman and set the collection variables
`username` and `password` to a local account.
