

# HeyTap


### Book. Manage. Experience.

HeyTap is a unified booking and management platform designed to bring travel, transportation, entertainment, and accommodation services together in one convenient digital experience.

From booking flights and buses to discovering events, movies, trains, and hotels, HeyTap aims to simplify how people discover, book, and manage their experiences.

---

## 1. Project Overview

**HeyTap** is designed as a central platform where users can explore multiple services, complete bookings, and manage their reservations through a consistent and intuitive interface.

## Unified Train and Flight Dashboard

The main dashboard keeps the existing Train and Flight applications in their original folders and opens them through one local origin. Run the dashboard launcher from the repository root:

```powershell
python main-dashboard\run.py
```

Open `http://127.0.0.1:5002/`. Use the dashboard buttons to open Train booking, Flight booking, or Flight administration. Admin access reuses Flight's existing one-time local first-admin setup and login; public admin registration is disabled. See [main-dashboard/README.md](main-dashboard/README.md) for routing and startup details.

### Core Objectives

- Provide a unified booking experience.
- Simplify service discovery and reservation management.
- Deliver a consistent experience across all service categories.
- Maintain a clean, modern, and responsive interface.
- Prioritise usability, reliability, and data integrity.
- Build a modular architecture that supports future expansion.

## 2. Platform Modules

HeyTap covers the following service categories:

| Module | Description |
|---|---|
| Flights | Flight discovery and booking management |
| Buses | Bus search and reservation management |
| Trains | Train discovery and booking management |
| Transportation | Additional transportation services |
| Events | Event discovery and ticket booking |
| Movies | Movie discovery and ticket booking |
| Accommodation | Hotel and accommodation booking |
| My Bookings | Centralised booking history and management |
| User Profile | Personal information and account management |

Each module should follow a consistent design and interaction pattern while supporting its own service-specific requirements.

## 3. Technology Stack

The following technology stack is mandatory for this project.

### Frontend

- HTML5
- CSS3
- Vanilla JavaScript (ES6+)

**Restrictions:**
- No React, Next.js, Angular, Vue, or Svelte.
- No TypeScript.
- No jQuery.
- No Bootstrap or Tailwind CSS.
- No unapproved frontend frameworks or component libraries.

### Backend

- Python 3
- Flask

Use Flask Blueprints to organise backend modules and maintain separation of responsibilities.

**Restrictions:**
- No Django.
- No FastAPI.
- No Node.js backend.
- No unapproved backend frameworks.

### Data Storage

The approved storage approach uses Python's built-in data structures and JSON file persistence.

- Python dictionaries (`dict`)
- Python lists (`list`)
- JSON (`json`)
- Python standard-library file operations

**Restrictions:**
- No PostgreSQL.
- No MySQL.
- No MongoDB.
- No SQLite.
- No Redis.
- No Firebase or Supabase.
- No ORM or external database services.

> **Important:** JSON-based persistence is intended for a controlled prototype or single-instance environment. It is not a substitute for transactional database infrastructure in a production system handling concurrent reservations, payments, or inventory allocation.

### CSV Export

Use Python's standard-library `csv` module.

Supported export categories should include:

- User records
- Flight bookings
- Bus bookings
- Train bookings
- Event bookings
- Movie bookings
- Accommodation bookings
- Payment transaction records
- Booking history

All exports must use UTF-8 encoding, appropriate headers, correct CSV escaping, and filtered data where applicable.

Never include passwords, authentication secrets, or sensitive payment credentials in exports.

## 4. Brand Identity

HeyTap follows a modern, accessible, and globally oriented visual identity.

### Brand Colours

| Colour | HEX | Purpose |
|---|---|---|
| Royal Blue | `#1646A0` | Primary brand and actions |
| Signal Red | `#E31E36` | Promotional accents |
| Midnight Black | `#101828` | Headings and primary typography |
| Pure White | `#FFFFFF` | Main backgrounds |
| Warm Yellow | `#FFC928` | Highlights and special offers |
| Soft Ivory | `#FFF9F0` | Alternate backgrounds |
| Light Grey | `#F2F4F7` | Cards and surfaces |
| Muted Grey | `#667085` | Secondary text |

### Colour Distribution

- White and ivory: approximately 55%
- Blue: approximately 25%
- Black: approximately 10%
- Red: approximately 7%
- Yellow: approximately 3%

These proportions are visual guidance rather than strict implementation limits.

### Typography

**Primary font:** Plus Jakarta Sans

Used for:
- Brand identity
- Headings
- Navigation
- Buttons
- Card titles

**Secondary font:** Inter

Used for:
- Body content
- Forms
- Booking information
- Tables
- Transaction details
- Metadata

Do not introduce additional font families without approval.

## 5. Design Principles

HeyTap should maintain a consistent visual experience across every module.

### Design Direction

- White-first interface.
- Blue as the dominant interaction colour.
- Red for important emphasis and promotional elements.
- Yellow used sparingly.
- Clean layouts with clear visual hierarchy.
- Consistent spacing and component sizing.
- Subtle borders and shadows.
- Accessible colour contrast.
- Responsive layouts for desktop, tablet, and mobile.

### UI Restrictions

Avoid:

- Excessive gradients.
- Neon colour combinations.
- Heavy shadows.
- Unnecessary glassmorphism.
- Overcrowded layouts.
- Inconsistent typography.
- Unnecessary animations.
- Decorative elements that reduce usability.

Design inspiration may be drawn from Airbnb, Booking.com, Stripe, Apple, and Uber, but their interfaces must not be copied.

## 6. Architecture Guidelines

The application must follow a modular architecture.

### Frontend Responsibilities

- Render user interfaces.
- Handle navigation and interactions.
- Validate user inputs.
- Communicate with backend APIs.
- Display loading, success, and error states.
- Maintain reusable UI components.

### Backend Responsibilities

- Handle HTTP requests.
- Validate incoming data.
- Apply business rules.
- Manage JSON-based persistence.
- Process booking operations.
- Generate CSV exports.
- Return structured API responses.

### Data Integrity Requirements

- Generate unique identifiers for records.
- Validate all incoming data.
- Centralise storage operations.
- Use safe file-writing procedures.
- Implement atomic file replacement where possible.
- Protect file operations against concurrent access.
- Handle missing or corrupted JSON files.
- Maintain appropriate backups and recovery procedures.

## 7. Booking Workflow Principles

Every booking module must follow a clear workflow.

1. User selects a service.
2. User enters the required search information.
3. Available options are displayed only when supported by actual data.
4. User selects an option.
5. Booking details are reviewed.
6. User submits the booking.
7. Backend validates the request.
8. Booking data is persisted.
9. The system returns an accurate booking status.
10. User can view the booking under My Bookings.

### Critical Booking Rules

- Never fabricate availability.
- Never display a fake payment success.
- Never mark a booking as confirmed without a successful booking operation.
- Never generate misleading transaction references.
- Never silently discard booking data.
- Clearly distinguish pending, successful, failed, and cancelled states.

If a live provider integration is unavailable, clearly identify the workflow as a demonstration or simulated operation.

## 8. Project Structure

Use the following structure as the initial organisational reference:

```text
heytap/
│
├── frontend/
│   ├── index.html
│   ├── pages/
│   ├── components/
│   ├── css/
│   │   ├── main.css
│   │   ├── variables.css
│   │   └── responsive.css
│   ├── js/
│   │   ├── app.js
│   │   ├── api.js
│   │   ├── navigation.js
│   │   └── modules/
│   └── assets/
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── routes/
│   ├── services/
│   ├── storage/
│   ├── utils/
│   └── data/
│
├── exports/
│
├── tests/
│
├── docs/
│   ├── DESIGN_SYSTEM.md
│   ├── TECHNICAL_ARCHITECTURE.md
│   └── DEVELOPMENT_RULES.md
│
├── requirements.txt
├── .gitignore
└── README.md
```

This is a reference structure. Any structural changes must preserve the approved technology stack and modular architecture.

## 9. Development Rules

All contributors and AI coding agents must follow these rules.

1. Inspect the existing project before making changes.
2. Follow the approved technology stack without exceptions.
3. Do not replace existing architecture without approval.
4. Do not introduce unnecessary dependencies.
5. Do not duplicate existing functionality.
6. Keep frontend, backend, and storage responsibilities separate.
7. Use reusable and maintainable code.
8. Validate user input on the backend.
9. Handle errors explicitly.
10. Maintain responsive design.
11. Preserve existing working functionality.
12. Test affected modules after implementation.
13. Document significant architectural changes.
14. Never claim that an unimplemented feature is complete.

### Change Management

Before introducing a new framework, database, external service, payment provider, or major architectural change, obtain explicit approval.

## 10. Security and Privacy

- Never store plain-text passwords.
- Never expose authentication secrets.
- Validate and sanitise user inputs.
- Prevent unsafe file paths and file access.
- Avoid exposing internal errors to users.
- Keep sensitive information out of logs and exports.
- Use secure session and authentication handling.
- Do not claim production-grade payment security without implementing and validating the required infrastructure.

## 11. Getting Started

### Prerequisites

- Python 3
- pip
- A modern web browser
- A code editor

### Installation

Clone the project:

```bash
git clone <repository-url>
cd heytap
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Activate it on macOS/Linux:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the Flask application:

```bash
python backend/app.py
```

Open the frontend through the configured local development server or the application's configured Flask route.

The exact launch command and configuration should be updated to match the implemented application structure.

## 12. Quality Assurance

Every completed feature must be checked for:

- Functional correctness.
- Input validation.
- Backend response handling.
- Data persistence.
- Error handling.
- Responsive behaviour.
- Accessibility.
- Cross-browser usability.
- Regression issues.

A feature is not complete simply because its interface looks correct. Its underlying behaviour must also work as documented.

## 13. Current Project Scope

The initial project scope is to establish a unified platform foundation with:

- Consistent brand identity.
- Responsive frontend.
- Modular Flask backend.
- JSON-based prototype persistence.
- Service-specific booking workflows.
- Centralised booking management.
- CSV export functionality.
- Clear validation and error handling.

Live transport inventory, accommodation availability, event ticket inventory, movie ticket inventory, and payment processing require appropriate provider integrations and explicit approval. They must not be represented as operational integrations until verified.

## 14. Project Governance

The master engineering and design rules are defined in:

- `HEYTAP_MASTER_SKILL.md` — Main project rules and AI development instructions.
- `DESIGN_SYSTEM.md` — Brand identity, colours, typography, and UI guidelines.
- `TECHNICAL_ARCHITECTURE.md` — Application architecture and storage design.
- `DEVELOPMENT_RULES.md` — Coding standards, implementation workflow, and quality requirements.

All project documentation must remain consistent with these governing documents.

---

## Project Identity

**Product:** HeyTap

**Tagline:** Book. Manage. Experience.

**Category:** Unified Booking and Management Platform

**Vision:** Bring travel, transportation, entertainment, and accommodation booking into one simple, reliable, and consistent digital experience.

**Core Principle:**

> One platform. Multiple experiences. Simpler bookings.

---

*HeyTap — Book. Manage. Experience.*

