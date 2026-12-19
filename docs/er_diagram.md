# Database Schema & ER Diagram

## Entity-Relationship Diagram

```mermaid
erDiagram
    users_user ||--o| users_trainerprofile : "has (role=TRAINER)"
    users_user ||--o| users_clientprofile : "has (role=CLIENT)"
    users_trainerprofile ||--o{ users_traineravailability : "defines"
    users_trainerprofile ||--o{ training_sessions_fitnesssession : "leads"
    users_clientprofile ||--o{ training_sessions_fitnesssession : "books"
    training_sessions_fitnesssession ||--o| assessments_fitnessassessment : "linked to"
    users_clientprofile ||--o{ assessments_fitnessassessment : "receives"
    users_trainerprofile ||--o{ assessments_fitnessassessment : "records"
    assessments_fitnessassessment ||--o{ reports_assessmentreport : "generates"
    users_user ||--o{ reports_assessmentreport : "requests"
    training_sessions_fitnesssession ||--o{ devices_devicetelemetry : "records"
```

## Key PostgreSQL Constraints & Integrity Design

1. **`users_traineravailability`**
   - `CheckConstraint`: `end_time > start_time`
   - `CheckConstraint`: `day_of_week BETWEEN 0 AND 6`
   - Serializer validation prevents overlapping active availability windows for the same trainer on the same weekday.

2. **`training_sessions_fitnesssession`**
   - `CheckConstraint`: `scheduled_end > scheduled_start`
   - PostgreSQL `ExclusionConstraint` (via `btree_gist` extension):
     - Prevents overlapping `SCHEDULED` sessions for the same `trainer` using `tstzrange(scheduled_start, scheduled_end, '[)') && ...`.
     - Even under concurrent API requests, PostgreSQL guarantees zero trainer double-bookings.
   - Row-level locking (`select_for_update()`) inside `transaction.atomic()` prevents race conditions for both trainer and client overlaps.

3. **`assessments_fitnessassessment`**
   - `CheckConstraint`s for `weight_kg > 0`, `height_cm > 0`, `bmi > 0`, `muscle_mass_kg > 0`, and `0 <= body_fat_percentage <= 100`.
   - `session` is a `OneToOneField` (`SET_NULL` on session delete).

4. **`reports_assessmentreport`**
   - Tracks async lifecycle: `PENDING -> PROCESSING -> COMPLETED | FAILED`.
   - Stores generated PDF file path and failure `error_message` for troubleshooting.

5. **`devices_devicetelemetry`**
   - `CheckConstraint`s for `0 <= intensity <= 100`, `duration_seconds > 0`, and `-20 <= temperature_c <= 80`.
   - Indexed `device_id` and foreign key `session_id` (`CASCADE`).
