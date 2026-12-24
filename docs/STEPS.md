# Learn and run Krikbuzz Live (Windows)

Do one step at a time. Each step ends with a **check**. Use **Command Prompt**.

## Step 1: Install the software

VS Code, Git, Python 3.14 (`py install 3.14`), Node.js 24 LTS, PostgreSQL 18 and, optionally, Memurai.

Check:

    py -3.14 --version
    node --version
    "C:\Program Files\PostgreSQL\18\bin\psql.exe" --version

## Step 2: Unzip and open

Right-click the zip, choose **Extract All** and extract to `C:\projects`. In VS Code choose **File > Open Folder** and pick `C:\projects\krikbuzz`.

There are two separate apps: `backend` (Python, holds data and rules) and `frontend` (React, what you see).

## Step 3: Create the database

A database is where information is kept permanently.

    "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -c "CREATE DATABASE krikbuzz;"

Check: it prints `CREATE DATABASE`.

## Step 4: Set up the backend

A **virtual environment** is a private box for this project's Python packages.

    cd C:\projects\krikbuzz\backend
    py -3.14 -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env

Make a secret key, then copy what it prints:

    python -c "import secrets; print(secrets.token_urlsafe(50))"

Open `backend\.env` in VS Code and set:

- `SECRET_KEY=` the text you just copied
- `DATABASE_URL=` replace `YOUR_PASSWORD` with your PostgreSQL password. Use only letters and numbers in it, or symbols such as `@` will break the address.
- `REDIS_URL=redis://localhost:6379/0` if you installed Memurai. Otherwise leave it empty.
- `GEMINI_API_KEY=` optional. Without it you get simple commentary and word-list moderation.

Create the tables and an admin account:

    python manage.py migrate
    python manage.py createsuperuser
    python manage.py test
    python manage.py runserver

`migrate` turns the Python models into database tables. `test` checks the rules.

Check: the tests end with `OK`, and http://localhost:8000/api/health shows `{"status": "ok"}`.

## Step 5: Set up the frontend

Open a **second** Command Prompt and keep the first one running.

    cd C:\projects\krikbuzz\frontend
    npm install
    copy .env.example .env
    npm run dev

Check: open http://localhost:5173.

## Step 6: Play a match

1. Log in with your admin account, open **Admin** and press **New game**, then **Start / resume**.
2. In a private browser window, sign up as a fan.
3. Open **Predict**, pick a bucket and wait for the over to finish.
4. Try **Chat** and **Ask AI**.

The match loops forever, and moves only while at least one browser is watching it.

## Step 7: Understand the backend

Read the files in this order.

| File (in `backend`) | What it does |
|---|---|
| `config/settings.py` | Settings. Secrets are read from `.env` |
| `config/urls.py`, `matches/urls.py` | Which address runs which code |
| `config/asgi.py` | Front door: normal requests go to Django, live connections to Channels |
| `accounts/models.py` | The user table, with the `fan` or `admin` role |
| `accounts/views.py` | Signup, login, logout, profile |
| `matches/models.py` | Tables: match, innings, ball, predictions, chat |
| `matches/cricket.py` | Pure cricket rules. **Start here** |
| `matches/simulator.py` | `tick()` bowls one ball if it is due |
| `matches/scoreboard.py` | Adds up stored balls to get the score |
| `matches/views.py` | The REST API, permissions and rate limits |
| `matches/consumers.py` | The live connection and replay |
| `matches/ai.py` | Gemini features and their safety checks |
| `matches/tests.py` | Automatic checks |

Exercise: in `cricket.py`, raise the number beside `"6"`, restart the server and watch for more sixes.

## Step 8: Understand the frontend

| File (in `frontend/src`) | What it does |
|---|---|
| `main.jsx` | Starts React |
| `App.jsx` | Matches web addresses to pages |
| `api/client.js` | Sends requests and attaches your login token |
| `realtime/transport.js` | Receives live updates and reconnects |
| `context/` | Shares the login and match data with all pages |
| `components/` | Reusable pieces |
| `pages/` | One file for each screen |
| `styles.css` | Colours and layout |

A **component** is a function that returns part of a screen. **State** is data that redraws the screen when it changes.

Exercise: change `--green` in `styles.css`.

## Step 9: Put it on GitHub

Create an empty repository on github.com, then run:

    cd C:\projects\krikbuzz
    git init
    git add .
    git status
    git commit -m "Krikbuzz Live first version"
    git branch -M main
    git remote add origin https://github.com/YOUR_NAME/krikbuzz.git
    git push -u origin main

`add` chooses files, `commit` saves a snapshot and `push` uploads it. In `git status`, make sure no `.env` file is listed.

## Step 10: Deploy to Vercel

These steps follow Vercel's documentation but **have not been tried with this project yet**.

1. Create a hosted PostgreSQL database and a hosted Redis (Vercel Marketplace has both).
2. Create the tables in the hosted database from your computer:

        cd C:\projects\krikbuzz\backend
        venv\Scripts\activate
        set DATABASE_URL=paste-the-hosted-address
        python manage.py migrate
        python manage.py createsuperuser

    Close this window afterwards, so you return to your local database.
3. In Vercel, import the repository with **Root Directory** `backend`. Add these environment variables: `SECRET_KEY` (a new one), `DATABASE_URL`, `REDIS_URL`, `GEMINI_API_KEY`, `CORS_ALLOWED_ORIGINS`. Do not set `DEBUG`.
4. Import the repository again with **Root Directory** `frontend`. Set `VITE_API_URL` to the backend address, with no slash at the end.
5. Set the backend's `CORS_ALLOWED_ORIGINS` to the frontend address, with no slash at the end, and redeploy.
6. Check `/api/health`, then start a match from the Admin page.

If live connections fail, set `VITE_REALTIME=polling` on the frontend and redeploy.

## If something goes wrong

Send me the step number and the exact error message. Remove any passwords or keys first.
