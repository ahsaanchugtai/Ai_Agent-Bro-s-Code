# Bro's Code — AI Sales Automation Platform

AI-powered lead generation and outreach automation. Find real local businesses, analyze their web presence, generate an AI-written sales pitch, build them a live demo site, and reach out via email or WhatsApp — all from one API.

Built with **FastAPI**, **MongoDB**, **Playwright**, and **Groq's Llama 3.3 70B**.

---

## Table of Contents

- [Overview](#overview)
- [How It Works](#how-it-works)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Setup Guide (Fresh Install)](#setup-guide-fresh-install)
  - [1. Get the code](#1-get-the-code)
  - [2. Install Python](#2-install-python)
  - [3. Create a virtual environment](#3-create-a-virtual-environment)
  - [4. Install dependencies](#4-install-dependencies)
  - [5. Install the Playwright browser](#5-install-the-playwright-browser)
  - [6. Get your credentials](#6-get-your-credentials)
  - [7. Configure the `.env` file](#7-configure-the-env-file)
  - [8. Run the server](#8-run-the-server)
  - [9. Try it out](#9-try-it-out)
- [Troubleshooting](#troubleshooting)
- [Supported Business Niches](#supported-business-niches)
- [API Reference](#api-reference)
- [Security Notes](#security-notes)
- [License](#license)

---

## Overview

Bro's Code automates the repetitive parts of B2B outreach for a small agency or freelancer selling websites/digital services to local businesses:

1. **Find** — search OpenStreetMap for real businesses matching a niche + location (e.g. "dental clinic" in "Lahore")
2. **Analyze** — score each lead's existing website (HTTPS, mobile-friendliness, SEO basics, load time, WhatsApp presence)
3. **Pitch** — generate an AI sales report and a personalized cold email using Groq's free LLM API
4. **Demo** — assign and screenshot a relevant demo website to show the lead what they could have
5. **Reach out** — send the pitch by email (via Gmail) or generate a ready-to-send WhatsApp link
6. **Track** — manage every lead through a status pipeline (`new → contacted → interested → meeting → closed`)

Everything is exposed through a REST API (with interactive docs at `/docs`) and a simple web dashboard.

---

## How It Works

```
 ┌─────────────┐    ┌──────────────┐    ┌────────────────┐    ┌───────────────┐    ┌───────────────┐
 │ Find Leads  │ →  │   Analyze    │ →  │ Assign Demo +   │ →  │  AI Report /   │ →  │  Send Email / │
 │ (OSM query) │    │  (website)   │    │  Screenshot     │    │  Cold Email    │    │  WhatsApp Link│
 └─────────────┘    └──────────────┘    └────────────────┘    └───────────────┘    └───────────────┘
        │                   │                    │                     │                    │
        └───────────────────┴────────────────────┴─────────────────────┴────────────────────┘
                                          MongoDB (leads collection)
```

- **Lead discovery** uses OpenStreetMap's free Nominatim (geocoding) and Overpass (data query) APIs — no paid data provider required.
- **AI writing** (sales reports + cold emails) uses [Groq](https://console.groq.com), which offers a generous free tier for Llama 3.3 70B.
- **Demo screenshots** are captured with Playwright (headless Chromium).
- **Auth** is JWT-based, with the first signed-up user automatically becoming admin.

---

## Tech Stack

| Layer          | Technology                                    |
|----------------|------------------------------------------------|
| API framework  | FastAPI + Uvicorn                              |
| Database       | MongoDB Atlas (via Motor / PyMongo, async)      |
| Auth           | JWT (PyJWT) + bcrypt, FastAPI `HTTPBearer`      |
| AI             | Groq API (Llama 3.3 70B)                       |
| Browser automation | Playwright (Chromium, headless)            |
| Email          | Gmail SMTP (App Password)                      |
| Lead sourcing  | OpenStreetMap (Nominatim + Overpass API)        |
| Frontend       | Static HTML/JS dashboard (`static/app.html`)    |

---

## Project Structure

```
bros-code-final/
├── app/
│   ├── main.py                 # FastAPI app entrypoint
│   ├── config.py               # Settings loaded from .env
│   ├── database.py             # MongoDB connection
│   ├── models/                 # Pydantic schemas (Lead, User)
│   ├── routers/                # API endpoints (auth, leads)
│   ├── services/                # Business logic
│   │   ├── lead_finder.py       #   OpenStreetMap lead search
│   │   ├── website_analyzer.py  #   Website scoring
│   │   ├── ai_report.py         #   Groq-generated sales report
│   │   ├── email_composer.py    #   Groq-generated cold email
│   │   ├── email_sender.py      #   Gmail SMTP sending
│   │   ├── template_matcher.py  #   Demo site assignment + screenshot
│   │   ├── whatsapp_link.py     #   WhatsApp deep link builder
│   │   ├── country_codes.py     #   Phone number → country code
│   │   └── auth.py              #   JWT creation/verification
│   ├── automation/              # Playwright subprocess runner
│   └── data/
│       └── demo_templates.json  # Niche → demo site mapping
├── static/
│   ├── app.html                 # Main dashboard UI
│   ├── dashboard.html
│   ├── assets/                  # Logo, images
│   └── demo_templates/          # Self-hosted demo landing pages
├── requirements.txt
├── .env.example
└── README.md
```

---

## Prerequisites

You'll need accounts for three free services before you can run everything end-to-end:

| Service         | Why you need it                          | Cost |
|-----------------|-------------------------------------------|------|
| MongoDB Atlas   | Stores users and leads                    | Free (M0 tier) |
| Groq            | Generates AI sales reports & cold emails  | Free tier |
| Gmail           | Sends outreach emails                     | Free (needs an App Password) |

You can run the **lead-finding** part without Groq/Gmail set up (they're only needed for the AI report/email steps).

---

## Setup Guide (Fresh Install)

These steps assume no prior setup — starting from a completely fresh machine.

### 1. Get the code

Download/unzip the project, or clone it if it's in a Git repo:

```bash
git clone <your-repo-url>
cd bros-code-final
```

### 2. Install Python

You need **Python 3.11** (recommended — the most broadly compatible with this project's pinned dependency versions, especially `pydantic-core`, which lacks prebuilt wheels for newer Python releases and requires compiling from source).

Check what you have:
```bash
python3 --version
```

If it's not 3.11.x, install it:
- **macOS**: `brew install python@3.11`, or download from [python.org](https://www.python.org/downloads/release/python-3119/)
- **Windows/Linux**: download from [python.org](https://www.python.org/downloads/release/python-3119/)

> **macOS users:** if you hit `xcode-select` or compiler errors, run `xcode-select --install` first.

### 3. Create a virtual environment

```bash
python3.11 -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows
```

### 4. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Install the Playwright browser

Required for the demo-screenshot feature:

```bash
playwright install chromium
```

### 6. Get your credentials

**MongoDB Atlas** (free database):
1. Sign up at [mongodb.com/cloud/atlas/register](https://www.mongodb.com/cloud/atlas/register)
2. Create a free **M0** cluster
3. Create a database user (note the username/password)
4. Under **Network Access**, allow access from `0.0.0.0/0` (or your IP)
5. Click **Connect → Drivers**, copy the connection string

**Groq API key** (free LLM access):
1. Sign up at [console.groq.com](https://console.groq.com)
2. Go to **API Keys → Create API Key**, copy it

**Gmail App Password** (for sending emails):
1. Turn on 2-Step Verification: [myaccount.google.com/signinoptions/two-step-verification](https://myaccount.google.com/signinoptions/two-step-verification)
2. Generate an app password: [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)

### 7. Configure the `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in your real values:

```env
MONGODB_URI=mongodb+srv://yourusername:yourpassword@cluster0.xxxxx.mongodb.net/
MONGODB_DB_NAME=broscode

GROQ_API_KEY=gsk_your_actual_key

GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=your16characterapppassword

JWT_SECRET_KEY=your-long-random-secret
```

Generate a secure `JWT_SECRET_KEY`:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

> ⚠️ **Never commit your real `.env` file.** `.gitignore` already excludes it.

### 8. Run the server

```bash
uvicorn app.main:app --reload
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

### 9. Try it out

Open **http://127.0.0.1:8000/docs** for the interactive API (Swagger UI).

1. **Create an account**: `POST /auth/signup` with a name/email/password. The first user created automatically becomes an admin.
2. **Authorize**: copy the `token` from the response, click the 🔒 **Authorize** button at the top of the page, paste the token, click Authorize.
3. **Find leads**: try `POST /leads/find` with:
   ```json
   { "niche": "dental clinic", "location": "Lahore", "limit": 10 }
   ```
4. **List leads**: `GET /leads/` to see what got saved.
5. From there, walk a lead through `analyze → assign-template → smart-contact`.

Or, open **http://127.0.0.1:8000/app** for the visual dashboard.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `pydantic-core` fails to build / Rust errors during `pip install` | Python version too new (e.g. 3.13/3.14) | Use Python 3.11 (see [step 2](#2-install-python)) |
| `[SSL: CERTIFICATE_VERIFY_FAILED]` on MongoDB connect | macOS/Homebrew Python missing a CA bundle | Already handled — `database.py` passes `tlsCAFile=certifi.where()` |
| `bad auth: authentication failed` | Wrong/placeholder username or password in `MONGODB_URI` | Double-check no leftover `<...>` angle brackets from Atlas's template string |
| `playwright install chromium` times out or is slow | Free CDN congestion | Just retry — it usually succeeds on retry, sometimes on a fallback mirror |
| `401`/`403` on protected endpoints | Not authenticated | Click **Authorize** in `/docs` and paste your token |
| `400 Bad Request` on `/leads/find` mentioning busy servers | Overpass API (OpenStreetMap) public servers temporarily overloaded | Wait 1-2 minutes and retry, or try a smaller/less congested city |
| `400` on `/leads/find` about unsupported niche | Niche string doesn't match `NICHE_TAG_MAP` | Use one of the [supported niches](#supported-business-niches) below |

---

## Supported Business Niches

Pass any of these as the `niche` value in `/leads/find`:

**Health & wellness:** `dental clinic`, `clinic`, `hospital`, `doctor`, `pharmacy`, `veterinary`, `physiotherapist`, `gym`, `yoga studio`, `spa`, `salon`, `beauty salon`, `tattoo studio`

**Food & hospitality:** `restaurant`, `cafe`, `bakery`, `fast food`, `bar`, `hotel`, `guest house`

**Retail:** `supermarket`, `clothing store`, `electronics store`, `furniture store`, `jewelry store`, `bookstore`, `florist`, `pet shop`, `optician`

**Professional services:** `lawyer`, `accountant`, `real estate agent`, `insurance agency`, `travel agency`, `coworking space`

**Automotive & other:** `car repair`, `car dealership`, `driving school`, `bank`, `laundry`

> Note: a live, self-hosted demo landing page currently exists for **dental clinic**, **gym**, **restaurant**, and **salon/beauty salon** only. Other niches can still be found and analyzed, but the "assign-template" outreach step will ask you to add a demo first.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/signup` | Create an account (first user = admin) |
| `POST` | `/auth/login` | Log in, get a JWT |
| `GET`  | `/auth/me` | Get current user info |
| `POST` | `/auth/forgot-password` | Request a password reset |
| `POST` | `/auth/reset-password` | Reset password with token |
| `POST` | `/leads/find` | Search OpenStreetMap and save new leads |
| `GET`  | `/leads/` | List/filter leads |
| `POST` | `/leads/{lead_id}/analyze` | Score a lead's existing website |
| `POST` | `/leads/{lead_id}/assign-template` | Assign + screenshot a demo site |
| `POST` | `/leads/{lead_id}/send-email` | Send the AI-composed pitch email |
| `POST` | `/leads/{lead_id}/generate-whatsapp-link` | Build a WhatsApp outreach link |
| `POST` | `/leads/{lead_id}/smart-contact` | Auto-pick email or WhatsApp |
| `PATCH`| `/leads/{lead_id}/status` | Update pipeline status |
| `GET`  | `/leads/analytics/by-user` | Per-user lead stats |
| `DELETE`| `/leads/cleanup/no-contact` | Bulk-remove stale, uncontacted leads |

Full interactive documentation (with request/response schemas) is always available at `/docs` while the server is running.

---

## Security Notes

- Change `JWT_SECRET_KEY` to a long random value before any real/production use — never use the default placeholder.
- MongoDB Network Access set to `0.0.0.0/0` is convenient for local development but should be restricted to specific IPs in production.
- This project has no rate limiting beyond login-attempt lockout — consider adding it before exposing this publicly.
- `.env` is git-ignored by default; never commit real credentials.

---

## License

Internal/educational project. Add a license of your choice if distributing publicly.