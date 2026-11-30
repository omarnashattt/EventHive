# EventHive mobile app (Flutter)

Flutter (Dart) client for the EventHive API. It works on Android, web (Chrome) and Windows desktop.

## Setup

```bash
cd frontend
# First time only: generate the platform folders (android/, web/, windows/).
# Existing files in lib/ and test/ are left untouched.
flutter create . --project-name eventhive --platforms=android,web,windows
flutter pub get
flutter run -d chrome            # or: flutter run -d windows / an Android emulator
```

The backend must be running (`python backend/run.py`).

### Pointing the app at the API

Defaults: `http://localhost:5000/api` (web/desktop) and `http://10.0.2.2:5000/api` (Android emulator, which reaches your PC through that address). For a real phone on the same Wi-Fi, pass your PC's IP:

```bash
flutter run --dart-define=API_BASE_URL=http://192.168.1.20:5000/api
```

**Android only:** the API runs on plain HTTP during development, so allow cleartext traffic. Add `android:usesCleartextTraffic="true"` to the `<application>` tag in `android/app/src/main/AndroidManifest.xml` after running `flutter create`.

The app holds no database credentials or secrets. It only knows the API URL.

## Structure

```
lib/
  main.dart, app.dart     entry point; providers; AuthGate picks the dashboard by role
  config/                 API URL, theme
  models/                 User, Club, Event, Registration, Attendance, AppNotification (fromJson)
  services/               ApiClient (HTTP + JSON envelope + errors) and one service per API area
  state/                  AuthProvider (session, login/logout), NotificationProvider (unread badge)
  navigation/             named routes + typed helpers
  screens/
    auth/                 login, register (student or organizer + club name)
    student/              dashboard shell, Discover (search + filters), My events (history)
    organizer/            dashboard shell, own events, event create/edit form, attendees & attendance
    shared/               event details, club profile + edit, notifications, profile, splash
  widgets/                EventCard, StatusChip, CapacityBar, PrimaryButton, loading/error/empty views
  utils/                  validators, date formatting, snackbars/confirm dialog
test/                     unit + widget tests (fake backend, no network)
```

State management uses **Provider** with `ChangeNotifier`. Business rules such as capacity, ownership and duplicate checks live in the backend. The app only mirrors them to disable buttons, and it always shows the server's answer.

## Screens by role

| Student | Club Organizer |
|---|---|
| Discover: search, filter by club, "Has seats", "Next 7 days" | My club events: Upcoming / Past / Cancelled, **New event** |
| Event details: register / cancel registration | Event details: edit, cancel event, attendees & attendance |
| My events: upcoming + history, attended/absent | My club: view and edit club profile (or create one) |
| Alerts: notifications, mark read | Alerts |
| Profile: edit name/email, change password, log out | Profile |

## Tests

```bash
flutter analyze
flutter test
```

The tests drive the real app, services and providers against an in-memory fake API (`test/support/fake_backend.dart`). They cover login and registration validation, role-based dashboards, event registration, full-event handling and API error parsing.

**Live integration test.** It runs against the real Flask + MySQL backend (load `database/sample_data.sql` first, and start `run.py`):

```bash
flutter test test/integration --dart-define=API_BASE_URL=http://localhost:5000/api
```

It is skipped automatically in a normal `flutter test` run and in CI.
