# NOIZE: Personalized Soundboard

**Name:** Nhiel David D. Miranda
**Section:** G05
**Course:** Information Management 2

## Deployment
- **Live site:** https://noize-miranda-nhiel-g05.onrender.com
- **Repository:** https://github.com/nhieldavidmiranda/NOIZE-Miranda-Nhiel-G05
- Hosted on Render (free plan). The first visit after a quiet period can take about a minute while the service wakes up.

### Test accounts (test passwords only)
| Role | Username | Password |
|---|---|---|
| Admin | `demo_admin` | `DemoAdmin#2026` |
| User | `demo_user` | `Zebra-Quartz-4821` |

## What NOIZE does
NOIZE is a web-based soundboard.

- **Sound library (core feature):** browse and play built-in and custom sounds, filter by category, and search by title or category name
- **Favorites:** star sounds and see them on a personal favorites page
- **Custom sounds:** users upload (MP3, WAV, OGG; max 30 seconds and 10 MB), edit, and delete their own sounds
- **Admin tools:** admins manage categories and the built-in library (a category that still has sounds cannot be deleted)
- **Accounts:** registration, login/logout, role-based dashboards (Admin and User), and a profile with a photo
- **Landing page, light/dark theme, and playback settings** (default volume and loop)
- **Hardening:** server-side validation, access control inside the views, POST-only deletes, CSRF protection, custom 404/403/500 pages, and 92 automated tests

## Tech stack
Python, Django 6.1, PostgreSQL (Supabase), Supabase Storage for uploaded files, Bootstrap 5, WhiteNoise, gunicorn, mutagen

## Deployment steps followed
1. Production settings read from environment variables (`DEBUG` off by default, `SECRET_KEY`, database values, allowed hosts, and secure cookies and HTTPS redirect on Render)
2. Static files are collected with `collectstatic` and served by WhiteNoise
3. Uploaded sounds and photos are stored in a public Supabase Storage bucket, because Render's free disk is wiped on every restart
4. `build.sh` installs the packages, runs `collectstatic`, and applies the migrations
5. Created a Render Web Service from the `main` branch with the build command `bash build.sh` and the start command `gunicorn config.wsgi:application`
6. Set the environment variables on Render (`DEBUG=False`, `SECRET_KEY`, `DB_*`, `USE_SUPABASE_STORAGE=True`, `SUPABASE_*`, `PYTHON_VERSION`)
7. Uploaded the 15 built-in sounds to the bucket with `python manage.py sync_media_to_storage`
8. Created the test accounts

## Run it locally
1. Clone the repository and open the folder
2. Create and activate a virtual environment: `python -m venv venv`, then `source venv/bin/activate` (Windows: `venv\Scripts\activate`)
3. Install the packages: `pip install -r requirements.txt`
4. Create a `.env` file in the project root:
   ```
   DEBUG=True
   SECRET_KEY=
   DB_NAME=postgres
   DB_USER=
   DB_PASSWORD=
   DB_HOST=
   DB_PORT=5432
   USE_SUPABASE_STORAGE=False
   ```
5. Create the tables: `python manage.py migrate`
6. Load the default categories and 15 built-in sounds: `python manage.py seed_sounds`
7. Create an admin account: `python manage.py createsuperuser`
8. Start the server: `python manage.py runserver`
9. Open `/login/` in your browser

## Running the tests
```
python manage.py test
```
- The tests create a temporary database named `test_postgres` on the same PostgreSQL server (the database user must be allowed to create databases). Real data is never touched.
- The test database is kept between runs (see `config/test_runner.py`), because Supabase's connection pooler cannot drop it.
- Uploaded files from the tests go to a temporary folder, never to the real storage.

## Roles
- **Admin** (`is_staff`): manages categories and the built-in library, and can see every sound
- **User:** plays all built-in sounds and manages their own custom sounds

## Branching
`main` (stable) ← `develop` (integration) ← `feature/*`, `hardening/*`, `fix/*`, `test/*`, `deploy/*`, and `docs/*` branches, merged through pull requests.