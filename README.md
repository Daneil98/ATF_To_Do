# Tandem

A to-do list web app with user accounts, built with Django and HTMX. Users sign up, create named lists, add items, and tick them off. Every list and item is stored on the server and belongs to one user, so it's the same on any browser or device, and no one else can see it.

- **Live app:** TODO: https://atftodo-production.up.railway.app/
- **Test account:** username: daniel  |  password: demo123@ 

## Features

**Accounts**
- Sign up with a username and a password. An email address works as a username. Usernames aren't case-sensitive.
- Log in and log out. The session survives page refreshes until you log out or it expires.
- Signed-out visitors who try to open a list are sent to the login page.
- Clear errors for wrong credentials, duplicate accounts and empty fields. Empty fields are caught in the browser before anything is sent.
- The eye button in a password field shows or hides what you've typed.

**Lists**
- Create a list by typing its name in the **Name a new list…** box at the top of **Your lists**.
- Each list is a card showing its open items, total items and any overdue items.
- Rename a list in place with **Rename**, on its card or on the list's own page. Enter saves, Esc cancels.
- **Delete** opens a dialog that names the list and how many items it holds. **Cancel** is selected by default.
- The page shows all of your lists, and only yours, newest first.

**Items**
- Add an item by typing it and pressing Enter, optionally picking a due date first. The box clears, ready for the next one.
- Tick the box next to an item to mark it done, and untick it to reopen it. It saves straight away.
- Done items are struck through and sorted below open ones.
- Click an item's text to edit it, add notes, or set, change or clear its due date. Enter in the text box saves, Esc cancels.
- **×** deletes an item straight away.
- Each list shows how many of its items are still open, for example "3 of 6 open".

**Due dates and notes**
- Open items are sorted by due date, soonest first. Items without a due date come after the dated ones.
- An open item past its due date is marked **Overdue** in red with a red edge. One due today is marked **Due today**.
- The dashboard shows how many overdue items each list has, for example "1 overdue".
- Done items are never marked overdue.
- Notes show in smaller text under the item, up to 1000 characters.

Changes update the page in place with HTMX, without a full reload. Signing up, logging in, creating lists, adding items and deleting lists also work with JavaScript turned off. Editing in place and ticking items need JavaScript.

## Stack

| Part | Choice |
| --- | --- |
| Language | Python 3.12 |
| Framework | Django 6.1 |
| Front end | Django templates, [HTMX](https://htmx.org) 2 for in-place updates, plain CSS and JavaScript |
| Database | SQLite locally; PostgreSQL in production through `DATABASE_URL` |
| Static files | WhiteNoise |
| Production server | Gunicorn |
| Hosting | Railway |

HTMX is stored in the repository at `static/js/htmx.min.js`, so the app doesn't depend on a CDN.

## Running it locally

You need **Python 3.12 or newer** (Django 6.1 won't install on older versions) and Git.

1. **Clone the repository and go into it.**

   ```bash
   git clone https://github.com/Daneil98/ATF_To_Do.git
   cd ATF_To_Do
   ```

2. **Create and activate a virtual environment.**

   macOS / Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

   Windows (PowerShell):
   ```powershell
   python -m venv venv
   venv\Scripts\Activate.ps1
   ```

   On Windows, use the standard Python from python.org, not MSYS2/MinGW Python. MinGW Python can't install the `cryptography` and `argon2-cffi` packages without building them from source.

3. **Install the dependencies.**

   ```bash
   pip install -r requirements.txt
   ```

4. **Create a `.env` file** next to `manage.py`:

   ```ini
   SECRET_KEY=paste-a-generated-key-here
   DEBUG=True
   ```

   To generate a key:

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

   Set `DEBUG=True` for local work. When `DEBUG` is off, which is the default, the app redirects every request to HTTPS, and `runserver` can't serve HTTPS.

   Without `DATABASE_URL`, the app uses a local SQLite file, `db.sqlite3`. That's all you need for local work.

5. **Create the database tables.**

   ```bash
   python manage.py migrate
   ```

6. **Optional: create an admin account** for the Django admin at `/admin/`.

   ```bash
   python manage.py createsuperuser
   ```

7. **Start the server.**

   ```bash
   python manage.py runserver
   ```

   Open http://127.0.0.1:8000, sign up, and create a list.

### Running the tests

```bash
python manage.py test
```

There are no automated tests yet; see [Known issues](#known-issues).

## Configuration

Most settings are read from environment variables or from `.env` using [python-decouple](https://github.com/HBNetwork/python-decouple). Never commit `.env`; it's already in `.gitignore`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | An insecure placeholder | Django's signing key. Always set it, and use a unique value in production. |
| `DEBUG` | `False` | Turns on debug pages. Leave it off in production. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host names the app will serve. |
| `DATABASE_URL` | Not set, so SQLite is used | A database URL such as `postgres://user:pass@host:5432/name`. Read only from real environment variables, not from `.env`. |
| `CONN_HEALTH_CHECKS` | `True` | Checks a database connection is alive before reusing it. |
| `AXES_IPWARE_PROXY_COUNT` | `1` | Number of proxies in front of the app, used to find the client's real IP for login rate limiting. Set it to `0` if the app isn't behind a proxy. |

## Security

- **Passwords** are hashed with Argon2 and never stored in plain text. They must be at least 8 characters and can't be common or all numbers.
- **Data isolation:** every list and item lookup is filtered by the logged-in user. Changing an ID in a URL or request to one of another user's lists or items returns "not found".
- **Login errors** use one generic message and never say whether the username or the password was wrong.
- **Login rate limiting** ([django-axes](https://github.com/jazzband/django-axes)): 4 failed attempts for the same username from the same IP lock that pair out for 1 hour. Other users on the same network aren't affected.
- **Sessions** expire after 24 hours of inactivity and are capped at 24 hours after login, even for active users. The session ID changes at login.
- **CSRF protection** covers every form and every HTMX request.
- **Changes only through POST:** logging out and creating, editing, ticking and deleting lists or items all need a POST request, so another site can't trigger them with a link.
- **HTTPS:** in production the app redirects to HTTPS, sends HSTS headers, and sets secure cookies.
- **Content Security Policy:** limits where scripts, styles and images can load from, and blocks the site from being framed.
- **Secrets** live in environment variables, never in the repository.

## Deployment

The app is deployed on Railway. [railway.toml](railway.toml) sets up the build and start steps:

- **Build:** `python manage.py collectstatic --noinput`. WhiteNoise serves the collected files.
- **Before each deploy:** `python manage.py migrate`.
- **Start:** `gunicorn To_Do.wsgi --bind 0.0.0.0:$PORT`.
- **Health check:** `/healthz`. It answers `ok` before any host or HTTPS checks run, so probes that reach the container directly over plain HTTP still pass.

In the Railway service's variables, set:

- `SECRET_KEY`
- `DEBUG=False`
- `ALLOWED_HOSTS`: the app's public domain
- `DATABASE_URL`: from a Railway PostgreSQL database. Without it, the app falls back to SQLite, and Railway's disk is wiped on every redeploy.

## Project layout

```
ATF_To_Do/
├── manage.py
├── requirements.txt
├── railway.toml                # Railway build, deploy and health-check settings
├── static/js/htmx.min.js       # HTMX, stored locally
├── To_Do/                      # project settings
│   ├── settings.py
│   ├── urls.py
│   ├── middleware.py           # health check, session cap, Content Security Policy
│   └── error_handlers.py       # friendly 400/403/404/500 and CSRF pages
└── core/                       # the app: users, lists, items
    ├── models.py               # User, List, Item
    ├── forms.py
    ├── views.py                # full pages, plus HTMX fragments for in-place updates
    ├── urls.py
    ├── admin.py
    ├── static/
    │   ├── css/app.css
    │   └── js/app.js           # form checks, password toggle, delete dialog, HTMX event handling
    └── templates/
        ├── base.html           # app pages: top bar + content
        ├── auth/               # split-screen layout (base_auth.html), sign-in, sign-up, lockout
        ├── errors/             # redirect page used by the error handlers
        └── core/
            ├── dashboard.html      # Your lists
            ├── list_detail.html    # one list and its items
            ├── confirm_delete.html # delete confirmation without JavaScript
            └── partials/           # pieces that HTMX swaps into the page
```

## Known issues

- **No automated tests yet.** `core/tests.py` is empty, so `python manage.py test` runs nothing.
- **Admin two-factor login isn't enforced.** django-otp is installed, but the admin site doesn't require a one-time code yet.
- **"Today" is based on UTC.** The server's time zone is UTC, so for users elsewhere an item can switch to "Due today" or "Overdue" a few hours before or after their local midnight.
- **`DATABASE_URL` in `.env` is ignored.** It's only read from real environment variables, which is how Railway supplies it.
- **Gunicorn doesn't run on Windows.** Use `python manage.py runserver` for local work on Windows.
