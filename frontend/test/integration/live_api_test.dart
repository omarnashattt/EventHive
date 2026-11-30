// Live integration test: the app's real Dart services against a running
// Flask API backed by MySQL. Skipped unless an API URL is supplied:
//
//   flutter test test/integration --dart-define=API_BASE_URL=http://localhost:5000/api
//
// Requires the demo data from database/sample_data.sql.
import 'package:eventhive/models/user.dart';
import 'package:eventhive/services/api_client.dart';
import 'package:eventhive/services/auth_service.dart';
import 'package:eventhive/services/event_service.dart';
import 'package:flutter_test/flutter_test.dart';

const _base = String.fromEnvironment('API_BASE_URL');

void main() {
  final skip = _base.isEmpty ? 'set --dart-define=API_BASE_URL to run' : null;
  final run = DateTime.now().millisecondsSinceEpoch;

  ApiClient client() => ApiClient(baseUrl: _base);

  test('Flutter → Flask → MySQL: full registration flow', () async {
    // Organizer logs in and creates a 1-seat event.
    final orgApi = client();
    final org = await AuthService(orgApi)
        .login('olivia@eventhive.test', 'Password123!');
    orgApi.token = org.token;
    expect(org.user.isOrganizer, isTrue);
    final start = DateTime.now().add(const Duration(days: 4));
    final event = await EventService(orgApi).create(EventDraft(
      title: 'Flutter Live Check $run',
      location: 'Lab 3',
      startTime: start,
      endTime: start.add(const Duration(hours: 1)),
      capacity: 1,
    ));
    expect(event.seatsLeft, 1);

    // A new student signs up, finds the event and registers.
    final studentApi = client();
    final student = await AuthService(studentApi).register(
      fullName: 'Flutter Live Student',
      email: 'flutter.live.$run@eventhive.test',
      password: 'Password123!',
      role: UserRole.student,
    );
    studentApi.token = student.token;
    final events = EventService(studentApi);
    final found =
        await events.list(EventFilter(query: 'Flutter Live Check $run'));
    expect(found.single.id, event.id);
    await events.register(event.id);
    expect((await events.get(event.id)).isRegistered, isTrue);

    // Duplicate registration is rejected by the backend.
    await expectLater(
      events.register(event.id),
      throwsA(isA<ApiException>().having((e) => e.statusCode, 'status', 409)),
    );

    // A second student hits the capacity limit.
    final otherApi = client();
    final other = await AuthService(otherApi).register(
      fullName: 'Flutter Live Student Two',
      email: 'flutter.live2.$run@eventhive.test',
      password: 'Password123!',
      role: UserRole.student,
    );
    otherApi.token = other.token;
    await expectLater(
      EventService(otherApi).register(event.id),
      throwsA(isA<ApiException>()
          .having((e) => e.message, 'message', 'This event is full')),
    );

    // Students cannot use organizer endpoints.
    await expectLater(
      events.cancel(event.id),
      throwsA(isA<ApiException>().having((e) => e.statusCode, 'status', 403)),
    );

    // Cancel, check history, and the organizer cancels the event.
    await events.cancelRegistration(event.id);
    final history = await events.myRegistrations();
    expect(
        history.firstWhere((r) => r.eventId == event.id).status, 'cancelled');
    final cancelled = await EventService(orgApi).cancel(event.id);
    expect(cancelled.isCancelled, isTrue);
  }, skip: skip);
}
