# NOIZE: Personalized Soundboard

**Name:** Nhiel David D. Miranda
**Section:** G05
**Course:** Information Management 2

## What NOIZE does
NOIZE is a web-based soundboard. Registered users browse and play a library of sounds, save their favorites, upload their own clips, and set how the players behave.

### Sound Library (core feature)
- **Browse and play** built-in and custom sounds in the browser, grouped by category
- **Search and filter:** search by sound title or category name, and filter by category
- **Favorites:** star any sound you can see, and review your own favorites on one page
- **Custom sounds:** registered users upload (MP3, WAV, OGG, max 30 seconds and 10 MB), edit, and delete their own sounds
- **Built-in sounds:** administrators add, edit, and delete the built-in library
- **Categories:** administrators add, edit, and delete categories (a category that still has sounds cannot be deleted)
- **Validation:** audio-only files, 30-second limit (read from the file itself), size limits, unique title per user, maximum of 50 custom sounds per user
- **Access control:** only logged-in users can use the library; only the owner can change a custom sound; only admins can change built-in sounds; nobody can see or favorite another user's custom sounds

### Accounts
Registration, login/logout, role-based dashboards (Admin and User), and a user profile with photo.

### Personalization
- **Landing page:** a public welcome page with live counts of built-in sounds and categories
- **Dark theme:** a light/dark toggle in the navbar. For logged-in users the choice is saved to their account; for visitors it is remembered in the browser only
- **Playback settings:** each user sets a default volume (0 to 100) and whether sounds loop. The audio players in the library and favorites use these settings

### Hardening
- `DEBUG` and `ALLOWED_HOSTS` are controlled from `.env` (DEBUG is off by default)
- Custom 404, 403, and 500 error pages
- Server-side validation on every form, with clear success and error messages
- POST-only delete and toggle actions with confirmation pages, and CSRF protection
- Database constraints for durations, owners, volume range, theme values, one favorite per user and sound, and case-insensitive unique titles
- Automated tests for accounts, roles, profile, sounds, categories, search, favorites, the landing page, the theme, and playback settings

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
9. Open the site in your browser (the landing page is `/`, and `/login/` goes straight to login)

## Pages
| Address | Who | What |
| --- | --- | --- |
| `/` | everyone | Landing page |
| `/signup/`, `/login/` | visitors | Create an account, log in |
| `/dashboard/` | logged in | Goes to the Admin or User dashboard |
| `/sounds/` | logged in | Sound library with search, category filter, and favorites |
| `/favorites/` | logged in | Your favorite sounds |
| `/profile/` | logged in | Display name, email, and profile photo |
| `/settings/` | logged in | Default volume and loop playback |
| `/categories/` | admin | Manage categories |

## Running the tests
With the virtual environment active and `.env` filled in, run:

```
python manage.py test
```

- The tests create a temporary database named `test_postgres` on the same PostgreSQL server (the database user must be allowed to create databases). Your real data is never touched.
- The test database is kept between runs (see `config/test_runner.py`), because Supabase's connection pooler cannot drop it. Every test rolls back its own changes, so it stays empty.
- Uploaded files from the tests go to a temporary folder, not to `media/`.
- Test files: `accounts/tests.py` (accounts, roles, profile), `accounts/test_sounds.py` (sounds, categories, search, favorites), `accounts/test_home.py` (landing page and navbar), `accounts/test_theme.py` (dark theme), and `accounts/test_settings.py` (playback settings).

## Roles
- **Admin** (`is_staff`): manages categories and the built-in library, and can see every sound
- **User:** plays all built-in sounds and manages their own custom sounds

## Branching
`main` (stable) <- `develop` (integration) <- `feature/*`, `hardening/*`, `fix/*`, `test/*`, and `docs/*` branches, merged through pull requests.