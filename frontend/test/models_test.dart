import 'package:eventhive/models/event.dart';
import 'package:eventhive/models/registration.dart';
import 'package:eventhive/models/user.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/fake_backend.dart';

void main() {
  test('User.fromJson maps the role', () {
    final organizer = User.fromJson(userJson(role: 'organizer', clubId: 3));
    expect(organizer.isOrganizer, isTrue);
    expect(organizer.clubId, 3);
    expect(organizer.roleLabel, 'Club Organizer');
    expect(User.fromJson(userJson()).isStudent, isTrue);
  });

  test('Event.fromJson parses UTC times and derived flags', () {
    final event = Event.fromJson(eventJson(capacity: 5, registered: 5));
    expect(event.title, 'Intro to Arduino');
    expect(event.startTime.isUtc, isFalse, reason: 'converted to local time');
    expect(event.isFull, isTrue);
    expect(event.isOpenForRegistration, isTrue);
    expect(event.isRegistered, isFalse);
  });

  test('cancelled and past events are not open for registration', () {
    expect(Event.fromJson(eventJson(status: 'cancelled')).isOpenForRegistration,
        isFalse);
    final past = Event.fromJson(eventJson(
        start: DateTime.now().toUtc().subtract(const Duration(days: 2))));
    expect(past.isPast, isTrue);
    expect(past.isOpenForRegistration, isFalse);
  });

  test('Registration.fromJson includes nested event and student', () {
    final reg = Registration.fromJson({
      'id': 1,
      'event_id': 10,
      'student_id': 1,
      'status': 'registered',
      'registered_at': '2026-11-20T09:00:00Z',
      'cancelled_at': null,
      'event': eventJson(),
      'student': {'id': 1, 'full_name': 'Sam Student', 'email': 'sam@uni.edu'},
    });
    expect(reg.isActive, isTrue);
    expect(reg.event!.id, 10);
    expect(reg.student!.fullName, 'Sam Student');
    expect(reg.cancelledAt, isNull);
  });
}
