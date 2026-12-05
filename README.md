# NOIZE: Personalized Soundboard

**Name:** Nhiel David D. Miranda
**Section:** G05
**Course:** Information Management 2

## Core feature: Sound Library
NOIZE is a web-based soundboard. The core feature is the **Sound Library**:

- **Browse and play** built-in and custom sounds in the browser, grouped by category and filterable by category
- **Custom sounds:** registered users upload (MP3, WAV, OGG, max 30 seconds and 10 MB), edit, and delete their own sounds
- **Built-in sounds:** administrators add, edit, and delete the built-in library
- **Categories:** administrators add, edit, and delete categories (a category that still has sounds cannot be deleted)
- **Validation:** audio-only files, 30-second limit (read from the file itself), size limits, unique title per user, maximum of 50 custom sounds per user
- **Access control:** only logged-in users can use the library; only the owner can change a custom sound; only admins can change built-in sounds

### Standard features (Project Development 1)
Registration, login/logout, role-based dashboards (Admin and User), and user profile with photo.

### Hardening (Project Development 3)
- `DEBUG` and `ALLOWED_HOSTS` are controlled from `.env` (DEBUG is off by default)
- Custom 404, 403, and 500 error pages
- Database constraints for durations, owners, and case-insensitive unique titles
- Automated tests for registration, login, roles, profile, sounds, and categories

## Tech stack
Python, Django (full stack, Django templates), PostgreSQL (Supabase), Bootstrap 5, mutagen

## Setup
1. Clone the repository and open the folder
2. Create and activate a virtual environment:
   `python -m venv venv` then `source venv/bin/activate` (Windows: `venv\Scripts\activate`)
3. Install the dependencies: `pip install -r requirements.txt`
4. Create a `.env` file in the project root with your own values:
   ```
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1,.app.github.dev
   SECRET_KEY=
   DB_NAME=postgres
   DB_USER=
   DB_PASSWORD=
   DB_HOST=
   DB_PORT=5432
   ```
5. Create the tables: `python manage.py migrate`
6. Load the default categories and 15 built-in sounds: `python manage.py seed_sounds`
7. Create an admin account: `python manage.py createsuperuser`
8. Start the server: `python manage.py runserver`
9. Open `/login/` in your browser

## Running the tests
With the virtual environment active and `.env` filled in, run:

```
python manage.py test
```

- The tests create a temporary database named `test_postgres` on the same PostgreSQL server (the database user must be allowed to create databases). Your real data is never touched.
- The test database is kept between runs (see `config/test_runner.py`), because Supabase's connection pooler cannot drop it. Every test rolls back its own changes, so it stays empty.
- Uploaded files from the tests go to a temporary folder, not to `media/`.
- Test files: `accounts/tests.py` (accounts, roles, profile) and `accounts/test_sounds.py` (sounds and categories).

##