# Train Booking System

## Team Members
Adisree A
Ashna Afsal
Ann Rose P J

---

## HeyTap Travel

**Project Type:** Web-based train booking prototype  
**Tagline:** Book. Manage. Experience.  
**Brand Reference:** HeyTap  
**Product Reference:** [IRCTC](https://www.irctc.co.in/)

---

## 1. Project Overview

The Train Booking System is a train discovery and reservation module within the HeyTap unified booking platform. It provides a secure, responsive and accessible interface for searching trains, comparing available services, entering passenger details, reviewing journeys and managing demonstration bookings.

The system is inspired by common railway booking workflows, including the train search experience of IRCTC. It does not copy IRCTC branding or proprietary interface assets. The application uses the official HeyTap visual identity and clearly presents inventory and payment operations as demonstrations where no authorised provider or payment gateway is connected.

---

## 2. Objectives

- Provide a simple train search interface for an origin, destination and journey date.
- Display matching train options with schedule and class information.
- Allow passengers to select a train and available demonstration class.
- Capture and validate passenger and booking details.
- Create, review, cancel and track bookings.
- Maintain booking history and unique booking references.
- Export train-related records as CSV files.
- Deliver a consistent responsive experience on desktop, tablet and mobile devices.
- Follow the HeyTap security, accessibility and technology requirements.

---

## 3. Team Members

| Name | Responsibility |
|---|---|
| Ashna Afsal | Product analysis and frontend requirements |
| Adisree A | Backend design and data management |
| Ann Rose P J | UI/UX design and system integration |

---

## 4. Proposed Features

### 4.1 Train Search

- Origin and destination selection.
- Journey date selection.
- Optional quota and coach-class preferences.
- Search validation for missing stations and invalid dates.
- Matching train results with train number, name, departure, arrival and duration.
- Quota and class information for each available option.
- Flexible sorting and filtering by departure time, duration and fare.

### 4.2 Booking Workflow

1. Search for trains.
2. Compare available trains and classes.
3. Select a train and demonstration availability option.
4. Enter passenger names, ages, genders and berth preferences.
5. Review the passenger and journey summary.
6. Submit the booking for demonstration processing.
7. Receive a unique booking reference and pending or simulated status.
8. View the booking in booking history.
9. Cancel eligible demonstration bookings.

### 4.3 Passenger and Booking Management

- Passenger count validation.
- Passenger age and class eligibility checks.
- A review step showing passenger details and the total demonstration fare before submission.
- Availability checks against the selected train, class and journey date.
- Retry-safe booking creation so a repeated submission does not create another booking.
- Booking detail view.
- Cancellation with cancellation status.
- Reopening or reprinting a booking detail view.
- Empty, loading and error states.
- Duplicate-submission protection.

### 4.4 Data and Reporting

- JSON-backed records for trains, stations, bookings and passengers.
- CSV export for train booking records.
- CSV export for filtered booking history.
- UTF-8-safe headers and values.
- No passwords, authentication tokens or payment credentials in exports.

### 4.5 Booking Access

- The prototype does not require registration or sign-in.
- Demonstration bookings are isolated to the browser's guest session.
- Booking history and CSV export operate without account credentials.
- Production account and role-management features require a separate approved implementation.

---

## 5. Functional Scope

### Included

- Station and train search.
- Search results and filters.
- Demonstration seat and class selection.
- Passenger and booking forms.
- Booking review and confirmation state.
- Booking history and cancellation.
- Booking reference generation.
- Responsive navigation.
- Backend validation and centralised JSON storage.
- CSV export for train bookings.
- Accessibility support and keyboard interaction.

### Demonstration Limitations

- Availability is loaded from controlled JSON data and is not live railway inventory.
- Payment is not processed unless an authorised provider is integrated later.
- A booking is not described as confirmed by a real railway operator.
- Real-time schedules, PNR validation and actual seat allocation are outside the initial scope.
- External provider information requires explicit approval and integration.

---

## 6. System Architecture

### Frontend

- HTML5 for semantic structure.
- CSS3 for design tokens, components, layouts and responsive behaviour.
- Vanilla JavaScript ES6+ for API communication and interactions.
- No React, Vue, Angular, TypeScript, Bootstrap or other frontend frameworks.

### Backend

- Python 3.
- Flask and Flask Blueprints.
- REST-style JSON APIs.
- Service layer for search and booking business rules.
- Centralised JSON storage layer.
- CSV export module.
- Built-in Python security and validation practices.

### Storage

- JSON files for stations, trains, bookings and users.
- Python dictionaries and lists for in-memory data structures.
- Unique identifiers for users and bookings.
- Atomic file replacement and backup recovery.
- File locking for concurrent JSON writes where practical.

This is a controlled prototype architecture and is not intended to replace a transactional database for a production reservation platform.

---

## 7. Proposed Project Structure

```text
Train Booking System/
├── frontend/
│   ├── index.html
│   ├── pages/
│   ├── assets/
│   ├── css/
│   └── js/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── storage/
│   │   ├── json_store.py
│   │   ├── backups/
│   │   └── data/
│   ├── exports/
│   ├── middleware/
│   └── utils/
├── general/
│   ├── project_requirements.md
│   └── README.md
├── tests/
├── requirements.txt
├── Readme.md
└── .gitignore
```

---

## 8. API Requirements

The backend will provide consistent JSON responses and use appropriate HTTP status codes.

| Method | Proposed endpoint | Purpose |
|---|---|---|
| GET | `/api/stations` | List available stations |
| GET | `/api/trains/search` | Search train options |
| GET | `/api/trains/<train_id>` | Retrieve train details |
| POST | `/api/bookings` | Create a demonstration booking |
| GET | `/api/bookings/<booking_id>` | Retrieve booking details |
| GET | `/api/bookings` | Retrieve the user's booking history |
| POST | `/api/bookings/<booking_id>/cancel` | Cancel a demonstration booking |
| GET | `/api/exports/train-bookings.csv` | Download train booking records |

API schemas and status codes will be documented before implementation.
Booking creation includes a unique `request_id` for safe retries; availability is checked again by the backend before a booking is stored.

---

## 9. Data Requirements

### Station

- Unique ID
- Station name
- Station code
- City
- State

### Train

- Unique ID
- Train number
- Train name
- Source and destination station IDs
- Scheduled departure and arrival
- Journey duration
- Operating days
- Demonstration classes

### Booking

- Unique booking ID
- Booking reference
- User ID
- Train and schedule details
- Origin and destination
- Journey date
- Passenger list
- Selected class
- Fare
- Status
- Created and updated timestamps
- Cancellation details

### Passenger

- Passenger name
- Age
- Gender
- Berth preference
- Optional concession category

---

## 10. Brand and UI Direction

The implementation will use the approved HeyTap brand system:

- Primary Blue: `#1646A0`
- Signal Red: `#E31E36`
- Midnight Black: `#101828`
- Pure White: `#FFFFFF`
- Warm Yellow: `#FFC928`
- Soft Ivory: `#FFF9F0`
- Light Grey: `#F2F4F7`
- Muted Grey: `#667085`

Typography will use Plus Jakarta Sans for headings and navigation and Inter for body text, forms and booking information.

The interface will follow the visual quality references of Airbnb, Booking.com, Stripe, Apple and Uber without copying their proprietary layouts. Railway-reference elements must remain secondary to the HeyTap brand and product system.

---

## 11. Security and Quality Requirements

- Use secure password hashing.
- Protect session cookies and provide CSRF protection.
- Validate all search and booking input on the server.
- Escape output and prevent path traversal.
- Restrict booking history and exports to authorised users.
- Apply request limits and rate limits to sensitive endpoints.
- Log critical booking and authentication events.
- Protect JSON writes with atomic replacement and backups.
- Never expose credentials or full payment details.
- Use meaningful loading, empty and error states.
- Provide keyboard navigation and accessible form labels.
- Test critical booking, validation and export workflows.

---

## 12. Delivery Acceptance Criteria

The initial implementation is complete when:

- Users can search for and view demonstration train options.
- The booking form validates passenger and journey data.
- A booking is created with a unique reference and persisted in JSON.
- Users can view and cancel their demonstration bookings.
- A user can export train bookings to CSV.
- The interface works across desktop and mobile widths.
- The frontend communicates only with documented backend APIs.
- The code follows the approved stack and storage restrictions.
- Known provider and payment limitations are clearly documented.

---

## 13. Running the Application

```powershell
cd "D:\DEVOPS\HeyTap\Train Booking System"
python -m pip install -r requirements.txt
python -m backend.app
```

Open `http://127.0.0.1:5000/`.

To stop the server, press `Ctrl+C`.

No live railway or payment provider is connected. All train availability and bookings are demonstration data.
The prototype does not require sign-in or registration.
