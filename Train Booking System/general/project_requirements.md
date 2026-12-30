# Train Booking System - General Requirements

## 1. Document Purpose

This document defines the implementation requirements for the Train Booking System within HeyTap. It follows the HeyTap master product specification and is the baseline for frontend, backend and test planning.

## 2. Product Requirements

### 2.1 Users

- A visitor may search trains and view available result details.
- A visitor may create, view and cancel demonstration bookings in their browser guest session.
- A guest may view and export only bookings associated with that session.
- An administrator may manage approved station, train and booking records.

### 2.2 Train Discovery

- The system must accept origin, destination and journey date.
- Origin and destination must be valid stations.
- Origin and destination must be different.
- Journey date must use a supported ISO 8601 date format.
- Search results must include train number, name, schedule, duration and available class options.
- The interface must handle no-results, loading and validation states.

### 2.3 Booking

- A booking requires a valid train, selected class and journey date.
- A passenger list must contain at least one passenger.
- Passenger names must be non-empty and length-validated.
- Passenger ages must be numeric and within an approved range.
- Gender and berth preference must be selected from validated values.
- The backend must reject missing or invalid fields.
- Each booking must have a unique booking reference.
- A retry using the same request ID and details must return the original booking rather than add another.
- Class capacity must be rechecked when creating a booking, and cancelled bookings release their demonstration capacity.
- Duplicate submissions must not create duplicate records.
- Demonstration booking statuses are pending, confirmed, cancelled or failed.
- The interface must not claim real railway confirmation or payment success.

### 2.4 Booking Management

- A user may retrieve a booking by authorised ID.
- A booking history view must support status filtering.
- Cancellation must require an authorised booking owner or administrator.
- Cancelled bookings must retain a cancellation timestamp and reason.
- Booking changes must remain auditable.

### 2.5 CSV Exports

- Train bookings must export in UTF-8 CSV format.
- Export columns must use consistent names.
- Commas, quotes and line breaks must be escaped correctly.
- Exports must include only approved, non-sensitive fields.
- Passwords, sessions and payment credentials must never be exported.
- Filtered exports must respect the same authorisation rules as normal API access.

## 3. Mandatory Technology

### Frontend

- HTML5
- CSS3
- Vanilla JavaScript ES6+
- Semantic markup
- Modular CSS and JavaScript
- Responsive and accessible components
- Native browser APIs

Prohibited: React, Next.js, Angular, Vue, Svelte, TypeScript, jQuery, Bootstrap, Tailwind and frontend build frameworks.

### Backend

- Python 3
- Flask
- Flask Blueprints
- Standard-library modules

Prohibited: Django, FastAPI, Node.js, alternative backend frameworks and unnecessary middleware.

### Storage

- Python dictionaries
- Python lists
- JSON files
- Python standard-library file operations
- Python CSV module

Prohibited: PostgreSQL, MySQL, MongoDB, SQLite, Redis, Firebase, Supabase, ORM frameworks and external database services.

## 4. Brand Requirements

- Use Royal Blue `#1646A0` for primary actions and interactive states.
- Use Signal Red `#E31E36` for promotions and high-emphasis actions.
- Use Midnight Black `#101828` for primary text.
- Use Pure White `#FFFFFF` as the dominant background.
- Use Warm Yellow `#FFC928` only for highlights.
- Use Soft Ivory `#FFF9F0` for alternate backgrounds.
- Use Light Grey `#F2F4F7` for cards and surfaces.
- Use Muted Grey `#667085` for secondary text.
- Use Plus Jakarta Sans for headings and navigation.
- Use Inter for body copy, forms and structured booking information.
- Do not introduce unapproved fonts or random brand colours.

## 5. Frontend Requirements

- Create modular CSS using tokens, base, typography, component, layout and responsive layers.
- Use a consistent spacing system and component radius.
- Avoid horizontal overflow at supported breakpoints.
- Use semantic forms and visible labels.
- Preserve visible keyboard focus.
- Validate values on the frontend for immediate feedback.
- Always perform authoritative validation on the backend.
- Display loading, empty, success and error states.
- Separate API calls, UI components and domain workflows.
- Keep all backend communication in documented API modules.

## 6. Backend Requirements

- Organise endpoints into Flask Blueprints.
- Keep route handlers focused on request and response processing.
- Place booking and search logic in service modules.
- Place record schemas and validation rules in model modules.
- Route every data read and write through a centralised JSON storage layer.
- Use atomic file replacement for JSON persistence.
- Implement locking for write operations where concurrent access is possible.
- Preserve recoverable backups.
- Handle missing, corrupted and invalid JSON safely.
- Return consistent JSON error responses.
- Use appropriate HTTP status codes.
- Never silently discard failed writes.

## 7. Security Requirements

- Hash passwords using an approved Python standard-library approach.
- Use secure session configuration.
- Implement CSRF protection for state-changing browser requests.
- Validate content types and request sizes.
- Apply rate limits to authentication and booking endpoints.
- Restrict user and export access by session and role.
- Log authentication and critical booking operations.
- Prevent direct object access and path traversal.
- Exclude secrets, authentication tokens and card details from source data and exports.
- Provide safe error responses without exposing internal details.

## 8. API Response Convention

Successful responses should use a structure such as:

```json
{
  "success": true,
  "data": {},
  "message": "Optional success message"
}
```

Error responses should use a structure such as:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable validation message",
    "fields": {}
  }
}
```

## 9. Acceptance Criteria

- Search is functional and rejects invalid inputs.
- Train results are rendered without hardcoded production claims.
- Passenger and booking details are validated on both frontend and backend.
- Bookings persist across server restarts.
- Booking references are unique.
- Duplicate booking submissions do not create duplicate records.
- Users can view and cancel only authorised bookings.
- Train booking CSV export downloads successfully.
- Missing and corrupted JSON data is handled safely.
- Critical workflows are tested.
- The UI is usable on desktop, tablet and mobile.
