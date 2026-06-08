# Gym Management App

A full-stack web application for fitness club management built with Flask. Part of the "Web Application Programming" course at Warsaw University of Technology.

## Features

- **Role-based access control** — three roles (Client, Trainer, Admin) with different permissions and dashboards
- **Authentication** — registration, login/logout, password hashing (Werkzeug), token-based password reset with expiration
- **Session management** — trainers create training sessions, clients book/cancel spots, real-time capacity tracking
- **Client & Trainer CRUD** — admin can manage all users, trainers manage their clients
- **Profile management** — users edit their own profile info
- **AJAX filtering** — dynamic filtering of sessions and clients without page reload
- **Responsive UI** — Bootstrap 5 with custom CSS

## Tech stack

- **Backend:** Flask, SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate
- **Frontend:** Jinja2, Bootstrap 5, JavaScript
- **Database:** SQLite (dev), easily swappable via SQLAlchemy
- **Testing:** pytest with 10 test modules (~52 tests, 86% coverage)
- **Deployment:** Docker + Docker Compose

## Project structure

```
app/
├── admin/          # Admin dashboard routes
├── auth/           # Login, register, password reset
├── main/           # Core app routes (sessions, clients, trainers, bookings)
├── templates/      # Jinja2 templates organized by feature
├── static/         # CSS and JS
├── models.py       # SQLAlchemy models (User, Session, Booking)
├── forms.py        # WTForms definitions
└── extensions.py   # Flask extensions init
tests/              # pytest test suite
```

## Setup

```bash
pip install -r requirements.txt
python run.py
```

Or with Docker:
```bash
docker-compose up --build
```

## Running tests

```bash
pytest --cov=app
```
