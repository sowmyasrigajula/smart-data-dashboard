## Smart Data Dashboard Web Application

Modern smart data dashboard with Flask (backend), MySQL database, and a dark-theme frontend using HTML/CSS/JS and Chart.js.

### 1. Project Structure

- **frontend**: Static HTML/CSS/JS application
- **backend**: Flask REST API with JWT authentication and MySQL
- **database**: MySQL schema and sample data

```text
smart-data-dashboard
│
├── frontend
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── analytics.html
│   ├── posts.html
│   ├── comments.html
│   ├── reports.html
│   ├── css/
│   └── js/
│
├── backend
│   ├── app.py
│   ├── config.py
│   ├── routes/
│   ├── models/
│   └── __init__.py
│
├── database
│   └── schema.sql
│
└── requirements.txt
```

### 2. Prerequisites

- **Python 3.9+**
- **MySQL** (XAMPP or standalone)
- **pip** (Python package manager)

### 3. Database Setup (MySQL)

1. Start MySQL using XAMPP (or your local MySQL server).
2. Create a database:

```sql
CREATE DATABASE smart_data_dashboard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

3. Import schema and sample data:

```bash
mysql -u root -p smart_data_dashboard < database/schema.sql
```

Adjust `root` and password according to your local MySQL setup.

### 4. Backend Setup (Flask API)

From the `smart-data-dashboard` folder:

```bash
cd backend
python -m venv venv
venv\Scripts\activate   # On Windows
pip install -r ..\requirements.txt
```

Configure database and JWT secret in `backend/config.py` if needed.

Run the API server:

```bash
venv\Scripts\activate
python app.py
```

By default, the API runs at `http://127.0.0.1:5000`.

### 5. Frontend Setup

You can open the frontend directly or via a simple static server.

#### Option A: Open directly

Open `frontend/login.html` in your browser.  
Change the `API_BASE_URL` in `frontend/js/api.js` if your backend is not on `http://127.0.0.1:5000`.

#### Option B: Simple static server (recommended)

From the `frontend` folder:

```bash
cd frontend
python -m http.server 8000
```

Then open `http://127.0.0.1:8000/login.html` in your browser.

### 6. Default Test User

The schema file creates a default user:

- **Email**: `demo@dashboard.com`
- **Password**: `password123`

You can use this account to log in immediately.

### 7. Main Features

- **Authentication**: Register and login with JWT-based security
- **Dashboard**: High-level metrics and cards with smooth animations
- **Analytics**: Chart.js graphs for followers growth and engagement
- **Posts**: Create, schedule, edit, delete, and list posts
- **Comments**: View, reply and delete comments
- **Reports**: Best performing post, engagement summary and platform comparison

### 8. API Overview

- `POST /api/register`
- `POST /api/login`
- `GET  /api/dashboard` (auth)
- `GET/POST/PUT/DELETE /api/posts` (auth)
- `GET/POST/DELETE /api/comments` (auth)
- `GET  /api/analytics` (auth)

See the source routes in `backend/routes/` for details.

