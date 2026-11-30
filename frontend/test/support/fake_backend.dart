import 'dart:convert';

import 'package:eventhive/services/api_client.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

/// Minimal in-memory stand-in for the Flask API, used by widget tests so they
/// exercise the real ApiClient, services and providers without a network.
class FakeBackend {
  final List<http.Request> requests = [];
  final Map<String, Object? Function(http.Request)> _routes = {};

  /// Register a handler for "METHOD /path" (path without the /api prefix).
  void on(String method, String path, Object? Function(http.Request) handler) {
    _routes['$method $path'] = handler;
  }

  ApiClient client() => ApiClient(
        baseUrl: 'http://test/api',
        httpClient: MockClient((request) async {
          requests.add(request);
          final path = request.url.path.replaceFirst('/api', '');
          final handler = _routes['${request.method} $path'];
          if (handler == null) {
            return _json(
                {'success': false, 'message': 'Not found', 'errors': null},
                404);
          }
          final result = handler(request);
          if (result is FakeError) {
            return _json({
              'success': false,
              'message': result.message,
              'errors': result.errors
            }, result.status);
          }
          return _json({'success': true, 'message': 'OK', 'data': result}, 200);
        }),
      );

  static http.Response _json(Object body, int status) => http.Response(
        jsonEncode(body),
        status,
        headers: {'content-type': 'application/json'},
      );
}

class FakeError {
  const FakeError(this.status, this.message, [this.errors]);
  final int status;
  final String message;
  final Map<String, String>? errors;
}

Map<String, Object?> userJson({String role = 'student', int? clubId}) => {
      'id': 1,
      'full_name': 'Sam Student',
      'email': 'sam@uni.edu',
      'role': role,
      'club_id': clubId,
      'created_at': '2026-11-01T10:00:00Z',
    };

Map<String, Object?> eventJson({
  int id = 10,
  String title = 'Intro to Arduino',
  int capacity = 20,
  int registered = 5,
  String status = 'scheduled',
  bool? isRegistered = false,
  DateTime? start,
}) {
  final s = start ?? DateTime.now().toUtc().add(const Duration(days: 3));
  return {
    'id': id,
    'club_id': 3,
    'club_name': 'Robotics Club',
    'title': title,
    'description': 'Build your first circuit.',
    'location': 'Engineering Hall 101',
    'start_time': '${s.toIso8601String().split('.').first}Z',
    'end_time':
        '${s.add(const Duration(hours: 2)).toIso8601String().split('.').first}Z',
    'capacity': capacity,
    'registered_count': registered,
    'seats_left': capacity - registered,
    'status': status,
    'created_at': '2026-11-01T10:00:00Z',
    'updated_at': '2026-11-01T10:00:00Z',
    if (isRegistered != null) 'is_registered': isRegistered,
  };
}
