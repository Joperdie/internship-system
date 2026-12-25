# Smart Internship Management System

DTI412 Special Topic in Application Development - Lab 05 (authentication, RBAC, secrets).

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
