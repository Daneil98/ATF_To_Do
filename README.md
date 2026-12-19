# To-Do

A to-do list web app with user accounts, built with Django. Users sign up, create named lists, add items, and tick them off. Every list and item is stored on the server and belongs to one user, so it's the same on any browser or device, and no one else can see it.

- **Live app:** TODO: add the public HTTPS URL
- **Test account:** TODO: add a username and password with at least one list holding both done and open items

## Features

**Accounts**
- Sign up with a username (an email address also works) and a password.
- Log in and log out. The session survives page refreshes until you log out or it expires.
- Signed-out visitors who try to open a list are sent to the login page.
- Clear errors for wrong credentials, duplicate accounts and empty fields.

**Lists**
- Create, rename and delete lists. Deleting asks for confirmation.
- The dashboard shows all of your lists and only yours.

**Items**
- Add, edit and delete items in a list.
- Mark an item done or not done. Done items sort below open ones and look different.
- Each list shows how many items are still open.
- Items can have an optional description and due date.

## Stack

| Part | Choice |
| --- | --- |
| Language | Python 3.12 |
| Framework | Django 6.1 |
| Front end | Django templates with [HTMX](https://htmx.org) for in-place updates |
| Database | SQLite for local development |
| Static files | WhiteNoise |
| Production server | Gunicorn |
| Hosting | DigitalOcean App Platform behind Cloudflare |

## Running it locally

You need **Python 3.12 or newer** (Django 6.1 won't install on older versions) and Git.

1. **Clone the repository and go into it.**

   ```bash
   git clone <repository-url>
   cd To_Do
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

## Configuration

Settings are read from environment variables or from `.env` using [python-decouple](https://github.com/HBNetwork/python-decouple). Never commit `.env`; it's already in `.gitignore`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | An insecure placeholder | Django's signing key. Always set it, and use a unique value in production. |
| `DEBUG` | `False` | Turns on debug pages. Leave it off in production. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host names the app will serve. |
| `CONN_HEALTH_CHECKS` | `True` | Checks a database connection is alive before reusing it. |
| `AXES_IPWARE_PROXY_COUNT` | `1` | Number of proxies in front of the app, used to find the client's real IP for login rate limiting. Set it to `0` if the app isn't behind a proxy. |

## Security

- **Passwords** are hashed with Argon2 and never stored in plain text. They must be at least 8 characters and can't be common or all numbers.
- **Data isolation:** every list and item lookup is filtered by the logged-in user, so changing an ID in the URL can't reach another user's data.
- **Login rate limiting** ([django-axes](https://github.com/jazzband/django-axes)): 4 failed attempts for the same username from the same IP lock that pair out for 1 hour. Other users on the same network aren't affected.
- **Sessions** expire after 24 hours of inactivity and are capped at 24 hours after login, even for active users. The session ID changes at login.
- **Logout** only accepts POST requests, so another site can't log a user out with a link.
- **HTTPS:** in production the app redirects to HTTPS, sends HSTS headers, and sets secure cookies.
- **Content Security Policy:** limits where scripts, styles and images can load from, and blocks the site from being framed.
- **Admin two-factor login** with [django-otp](https://github.com/django-otp/django-otp), using authenticator-app codes and one-time backup codes.
- **Secrets** live in environment variables, never in the repository.

## Deployment

The app is set up to run behind a proxy that ends HTTPS, such as Cloudflare or DigitalOcean:

- Run it with Gunicorn: `gunicorn To_Do.wsgi`
- Run `python manage.py collectstatic` during the build. WhiteNoise serves the collected files.
- Set `SECRET_KEY`, `DEBUG=False` and `ALLOWED_HOSTS` in the platform's environment settings.
- Point the platform's health check at `/healthz`. It answers `ok` before any host or HTTPS checks run, so health probes that reach the container directly by IP over plain HTTP still pass.

## Project layout

```
To_Do/
├── manage.py
├── requirements.txt
├── To_Do/                  # project settings
│   ├── settings.py
│   ├── urls.py
│   ├── middleware.py       # health check, session cap, Content Security Policy
│   └── error_handlers.py   # friendly 400/403/404/500 and CSRF pages
├── core/                   # the app: users, lists, items
│   ├── models.py           # User, List, Item
│   ├── forms.py
│   ├── views.py
│   └── urls.py
└── static/js/htmx.min.js
```

## Known issues

- **SQLite only:** the app always uses SQLite. `settings.py` reads `DATABASE_URL` but doesn't use it yet, so a hosted database can't be configured. On platforms with temporary disks, data is lost when the app redeploys.
- **Email prints to the console:** no real email service is set up, so emails such as password-reset links are printed to the server log instead of being sent.
- **Gunicorn doesn't run on Windows.** Use `python manage.py runserver` for local work on Windows.
