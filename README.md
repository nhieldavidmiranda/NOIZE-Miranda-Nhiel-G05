# NOIZE: Personalized Soundboard

**Name:** Nhiel David D. Miranda
**Section:** G05
**Course:** Information Management 2

## Core feature: Sound Library
NOIZE is a web-based soundboard. The core feature is the **Sound Library**:

- **Browse and play** built-in and custom sounds in the browser, grouped by category and filterable by category
- **Custom sounds:** registered users upload (MP3, WAV, OGG, max 30 seconds), edit, and delete their own sounds
- **Built-in sounds:** administrators add, edit, and delete the built-in library
- **Categories:** administrators add, edit, and delete categories (a category that still has sounds cannot be deleted)
- **Validation:** audio-only files, 30-second limit (read from the file itself), unique title per user, maximum of 50 custom sounds per user
- **Access control:** only logged-in users can use the library; only the owner can change a custom sound; only admins can change built-in sounds

### Standard features (Project Development 1)
Registration, login/logout, role-based dashboards (Admin and User), and user profile with photo.

## Tech stack
Python, Django (full stack, Django templates), PostgreSQL (Supabase), Bootstrap 5, mutagen

## Setup
1. Clone the repository and open the folder
2. Create and activate a virtual environment:
   `python -m venv venv` then `source venv/bin/activate` (Windows: `venv\Scripts\activate`)
3. Install the dependencies: `pip install -r requirements.txt`
4. Create a `.env` file in the project root with your own database values:
   ```
   DB_NAME=postgres
   DB_USER=
   DB_PASSWORD=
   DB_HOST=
   DB_PORT=5432
   SECRET_KEY=
   ```
5. Create the tables: `python manage.py migrate`
6. Load the default categories and 15 built-in sounds: `python manage.py seed_sounds`
7. Create an admin account: `python manage.py createsuperuser`
8. Start the server: `python manage.py runserver`
9. Open `/login/` in your browser

## Roles
- **Admin** (`is_staff`): manages categories and the built-in library, and can see every sound
- **User:** plays all built-in sounds and manages their own custom sounds

## Branching
`main` (stable) ← `develop` (integration) ← `feature/*` branches, merged through pull requests.