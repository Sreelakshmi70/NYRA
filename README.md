# NYRA — Luxury Fashion & Contemporary Boutique E-Commerce

<div align="center">
  <img src="static/images/logo.png" alt="NYRA Logo" width="180" onerror="this.style.display='none'"/>
  <p><strong>A Modern, Full-Stack E-Commerce Platform Crafted for Luxury Fashion Retail</strong></p>

  [![Django](https://img.shields.io/badge/Django-5.1%2B-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
  [![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
  [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%2B-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
  [![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
  [![Render](https://img.shields.io/badge/Render-Deployed-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://render.com/)
</div>

---

## 📖 Overview

**NYRA** is a bespoke, full-stack e-commerce web platform engineered with **Django, PostgreSQL, Bootstrap 5**, and **Vanilla JavaScript**. Designed for high-end boutique fashion retail, it pairs a customer storefront inspired by luxury European editorial fashion with a powerful **Executive Operations Command Center** for real-time order tracking, live visitor intent alerts, GST/tax management, and dynamic brand customization.

---

## ✨ Key Features & Capabilities

### 🛍️ Customer Storefront & Shopping Experience
- **Luxury Boutique Design System**: Signature deep bottle green (`#0f3834`) and warm champagne gold (`#c59b58`) visual aesthetic with bespoke serif typography (*Cormorant Garamond* & *Plus Jakarta Sans*).
- **Interactive Product Catalog**: Instant multi-attribute search, category filtering, and sorting (price low-to-high, high-to-low, newest arrivals).
- **Dual-Input Color Picker**: Live visual color preview synchronized with automatic hex code generation for accurate garment color representation.
- **Size-Wise Real-Time Stock Badges**: Detailed size availability (`XS`, `S`, `M`, `L`, `XL`, `XXL`). Sold-out sizes display an intuitive disabled state with strike-through indicators.
- **Smart Checkout with GST & Delivery Charges**:
  - Automatically calculates subtotal, GST percentage, and flat delivery charges in the cart and checkout summary (similar to Amazon/major retail platforms).
  - Free delivery thresholds with transparent customer breakdown.
- **Multi-Channel Direct Payments**:
  - **Google Pay & UPI**: Dynamic QR code generation, 1-click UPI ID copy, and payment verification.
  - **Direct Bank Transfer (NEFT/RTGS/IMPS)**: Official NYRA bank details with copy shortcuts and UTR transaction logging.
  - **Cards & Net Banking**: Support for Visa, MasterCard, RuPay, and online net banking.
- **Account & Security**: Secure registration, email/username login, profile order tracking, and 6-digit OTP email verification for password resets.

---

### 👑 Executive Admin Command Center
- **Executive Operations Dashboard**: Clean, high-density analytics hub highlighting total sales, pending orders, revenue, inventory alerts, and live activity without horizontal scrolling.
- **Dedicated Notifications Center (`/admin/notifications/`)**:
  - Centralized alert inbox accessible directly from the header notification bell.
  - Category filters: **All Alerts**, **Unread**, **Orders**, **High Intent**, and **Cart Recovery**.
  - One-click **"Mark All as Read"**, individual mark-read actions, and **"Clear Read"** bulk cleanup.
  - Excludes staff/admin browsing to prevent self-activity alert clutter.
- **Abandoned Cart 1-Click WhatsApp Recovery**: Detects cart drop-offs and pre-populates customized WhatsApp reminder messages (`wa.me`) with item details to boost sales conversions.
- **Live Visitor Intent Alerts**: Instant notifications when shoppers spend >30 seconds on specific products or browse extensively.
- **Dynamic Brand Logo Management**: Update the store's official logo directly from the admin panel—automatically updating the navbar, footer, auth screens, and checkout without touching codebase assets.
- **GST & Shipping Configuration**: Admin controls for configuring GST percentage and shipping fees dynamically from the Store Settings dashboard.
- **Comprehensive Catalog Management**: Add, edit, archive, and manage multi-image product carousels (including Instagram/social lookbook slides).
- **Customer Reviews & Moderation**: Approve, manage, and feature real customer feedback and star ratings.

---

## 📱 Responsive Across All Breakpoints

Engineered and verified across every viewport size:
- **Large Desktops** (≥ 1400px)
- **MacBooks & Laptops** (992px – 1399px)
- **iPads & Tablets** (768px – 991px)
- **Phablets & Mobile Landscape** (576px – 767px)
- **Smartphones** (≤ 575px)

---

## 🛠️ Tech Stack & Architecture

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.11+, Django 5.x / 6.x |
| **Database** | PostgreSQL (Production on Render) / SQLite (Local fallback) |
| **Frontend** | HTML5, Modern CSS3, JavaScript (ES6+), Bootstrap 5.3, Bootstrap Icons |
| **WSGI Server** | Gunicorn |
| **Static & Media Delivery** | WhiteNoise, Pillow |
| **Cloud Deployment** | Render Cloud Web Service |
| **Version Control** | Git & GitHub |

---

## 🚀 Getting Started (Local Development)

### 1. Clone the Repository
```bash
git clone https://github.com/Sreelakshmi70/NYRA.git
cd NYRA/Nyra
```

### 2. Set Up Virtual Environment
```bash
# Create virtual environment
python3 -m venv envs

# Activate virtual environment
# macOS / Linux:
source envs/bin/activate
# Windows:
envs\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Variables Configuration (`.env`)
Create a `.env` file in the `Nyra` directory:
```env
DEBUG=True
SECRET_KEY=your-django-secret-key-here

# Database Configuration (PostgreSQL or leave blank for local SQLite)
DB_NAME=nyra_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432

# Email Settings (for OTP Password Reset)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_store_email@gmail.com
EMAIL_HOST_PASSWORD=your_gmail_app_password
```

### 4. Database Setup & Initial Data
```bash
python manage.py migrate
python manage.py loaddata initial_products.json  # optional catalog seed
python manage.py createsuperuser
```

### 5. Run Development Server
```bash
python manage.py runserver
```
Visit **`http://127.0.0.1:8000/`** to view the store, or **`http://127.0.0.1:8000/admin/`** for the administration suite.

---

## ☁️ Production Deployment on Render

This project includes built-in configurations for automated zero-downtime deployment on Render:

- **`Procfile`**: Defines the web process: `web: gunicorn Nyra.wsgi:application`
- **`build.sh`**: Installs packages, runs migrations, executes database seed checks, and collects static files via WhiteNoise.
- **Session Persistence**: Configured with 30-day session cookies, secure proxy headers, and automated credential check to prevent session drops during re-deploys.

### Quick Setup Steps:
1. Connect this repository to a **Render Web Service**.
2. Set **Root Directory** to `Nyra`.
3. Set **Build Command** to `./build.sh`.
4. Set **Start Command** to `gunicorn Nyra.wsgi:application`.
5. Under **Environment Variables**, provide your `DATABASE_URL` (from your Render PostgreSQL instance) and production `SECRET_KEY`.

---

## 📂 Project Directory Layout

```
Nyra/
├── manage.py                   # Django CLI management script
├── build.sh                    # Automated Render build script
├── Procfile                    # Web service process configuration
├── requirements.txt            # Python dependencies
├── Nyra/                       # Core project configuration
│   ├── settings.py             # Settings (Database, Auth, Static, Sessions)
│   ├── urls.py                 # Master URL routing
│   └── wsgi.py                 # WSGI application entrypoint
├── accounts/                   # Authentication & User Management
│   ├── models.py               # Custom profiles & OTP models
│   ├── views.py                # Login, register, profile, OTP reset
│   └── urls.py                 # Auth routing
├── products/                   # Storefront, Orders & Administration
│   ├── models.py               # Products, Categories, Orders, Settings, Notifications
│   ├── views.py                # Storefront, cart, checkout, dashboard, notifications
│   ├── urls.py                 # Product and admin routes
│   └── context_processors.py   # Global cart & unread notification counters
├── templates/                  # Responsive HTML templates
│   ├── accounts/               # Authentication & profile views
│   └── products/               # Storefront, cart, checkout, admin notifications
├── static/                     # CSS stylesheets, JavaScript, logos, icons
└── media/                      # Uploaded catalog and product media files
```

---

## 📄 License & Attribution

Copyright © 2026 **NYRA**. All rights reserved.  
Crafted with passion for contemporary luxury fashion e-commerce.
