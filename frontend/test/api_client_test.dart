import 'dart:convert';

import 'package:eventhive/services/api_client.dart';
import 'package:eventhive/services/event_service.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/fake_backend.dart';

void main() {
  test('unwraps data and sends the bearer token', () async {
    final backend = FakeBackend()..on('GET', '/events', (_) => [eventJson()]);
    final api = backend.client()..token = 'abc123';

    final events = await EventService(api)
        .list(const EventFilter(query: 'arduino', onlyAvailable: true));

    expect(events.single.title, 'Intro to Arduino');
    final request = backend.requests.single;
    expect(request.headers['Authorization'], 'Bearer abc123');
    expect(request.url.queryParameters, {'q': 'arduino', 'available': 'true'});
  });

  test('throws ApiException with field errors', () async {
    final backend = FakeBackend()
      ..on(
          'POST',
          '/auth/register',
          (_) => const FakeError(
              422, 'Validation failed', {'email': 'Invalid email address'}));
    final api = backend.client();

    expect(
      () => api.post('/auth/register', {'email': 'x'}),
      throwsA(isA<ApiException>()
          .having((e) => e.statusCode, 'status', 422)
          .having((e) => e.fieldErrors['email'], 'email error',
              'Invalid email address')),
    );
  });

  test('sends JSON bodies', () async {
    final backend = FakeBackend()
      ..on('POST', '/auth/login', (_) => {'ok': true});
    await backend
        .client()
        .post('/auth/login', {'email': 'a@b.co', 'password': 'pw'});
    final req = backend.requests.single;
    expect(req.headers['Content-Type'], startsWith('application/json'));
    expect(jsonDecode(req.body), {'email': 'a@b.co', 'password': 'pw'});
  });

  test('401 on an authenticated call triggers onUnauthorized', () async {
    final backend = FakeBackend()
      ..on('GET', '/auth/me', (_) => const FakeError(401, 'Token has expired'));
    var called = false;
    final api = backend.client()
      ..token = 'expired'
      ..onUnauthorized = () => called = true;

    await expectLater(api.get('/auth/me'), throwsA(isA<ApiException>()));
    expect(called, isTrue);
  });
}
