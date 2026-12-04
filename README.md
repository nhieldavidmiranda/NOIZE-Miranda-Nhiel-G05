# NOIZE: Personalized Soundboard

**Name:** Nhiel David D. Miranda
**Section:** G05
**Phase:** Project Development 1 (Account Feature)

## Features
- Registration with validation and hashed passwords
- Login / logout with error messages
- Role-based dashboards (Admin and User)
- User profile with editable display name, email, and photo

## Tech stack
Django, PostgreSQL (Supabase), Bootstrap 5

## Setup
1. Clone the repo and `cd` into it
2. `python -m venv venv` then `source venv/bin/activate`
3. `pip install -r requirements.txt`
4. Create a `.env` file in the project root:
   DB_NAME=
   DB_USER=
   DB_PASSWORD=
   DB_HOST=
   DB_PORT=5432
   SECRET_KEY=
5. `python manage.py migrate`
6. `python manage.py createsuperuser` (creates an Admin)
7. `python manage.py runserver`