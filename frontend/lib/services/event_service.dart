import '../models/attendance.dart';
import '../models/event.dart';
import '../models/registration.dart';
import 'api_client.dart';

/// Filters understood by GET /events. All filtering happens on the server.
class EventFilter {
  const EventFilter(
      {this.query,
      this.clubId,
      this.onlyAvailable = false,
      this.from,
      this.to});

  final String? query;
  final int? clubId;
  final bool onlyAvailable;
  final DateTime? from;
  final DateTime? to;

  Map<String, String> toQuery() => {
        if (query != null && query!.trim().isNotEmpty) 'q': query!.trim(),
        if (clubId != null) 'club_id': '$clubId',
        if (onlyAvailable) 'available': 'true',
        if (from != null) 'from': from!.toUtc().toIso8601String(),
        if (to != null) 'to': to!.toUtc().toIso8601String(),
      };
}

/// Payload for creating or editing an event.
class EventDraft {
  const EventDraft({
    required this.title,
    required this.location,
    required this.startTime,
    required this.endTime,
    required this.capacity,
    this.description,
  });

  final String title;
  final String? description;
  final String location;
  final DateTime startTime;
  final DateTime endTime;
  final int capacity;

  Map<String, dynamic> toJson() => {
        'title': title,
        'description': description,
        'location': location,
        'start_time': startTime.toUtc().toIso8601String(),
        'end_time': endTime.toUtc().toIso8601String(),
        'capacity': capacity,
      };
}

class EventRoster {
  const EventRoster(this.event, this.registrations);
  final Event event;
  final List<Registration> registrations;
}

class EventService {
  EventService(this._api);
  final ApiClient _api;

  List<Event> _events(dynamic data) => (data as List)
      .map((e) => Event.fromJson(e as Map<String, dynamic>))
      .toList();

  Future<List<Event>> list([EventFilter filter = const EventFilter()]) async =>
      _events(await _api.get('/events', query: filter.toQuery()));

  Future<List<Event>> clubEvents(int clubId) async =>
      _events(await _api.get('/clubs/$clubId/events'));

  Future<List<Event>> myClubEvents() async =>
      _events(await _api.get('/clubs/me/events'));

  Future<Event> get(int id) async =>
      Event.fromJson(await _api.get('/events/$id') as Map<String, dynamic>);

  Future<Event> create(EventDraft draft) async => Event.fromJson(
      await _api.post('/events', draft.toJson()) as Map<String, dynamic>);

  Future<Event> update(int id, EventDraft draft) async => Event.fromJson(
      await _api.put('/events/$id', draft.toJson()) as Map<String, dynamic>);

  Future<Event> cancel(int id) async => Event.fromJson(
      await _api.patch('/events/$id/cancel') as Map<String, dynamic>);

  // --- Student registration ---
  Future<void> register(int eventId) async =>
      _api.post('/events/$eventId/register');

  Future<void> cancelRegistration(int eventId) async =>
      _api.delete('/events/$eventId/register');

  Future<List<Registration>> myRegistrations() async {
    final data = await _api.get('/me/registrations') as List;
    return data
        .map((r) => Registration.fromJson(r as Map<String, dynamic>))
        .toList();
  }

  Future<List<AttendanceRecord>> myAttendance() async {
    final data = await _api.get('/me/attendance') as List;
    return data
        .map((r) => AttendanceRecord.fromJson(r as Map<String, dynamic>))
        .toList();
  }

  // --- Organizer roster & attendance ---
  Future<EventRoster> roster(int eventId) async {
    final data = await _api.get('/events/$eventId/registrations')
        as Map<String, dynamic>;
    return EventRoster(
      Event.fromJson(data['event'] as Map<String, dynamic>),
      (data['registrations'] as List)
          .map((r) => Registration.fromJson(r as Map<String, dynamic>))
          .toList(),
    );
  }

  Future<AttendanceSheet> attendance(int eventId) async =>
      AttendanceSheet.fromJson(await _api.get('/events/$eventId/attendance')
          as Map<String, dynamic>);

  Future<AttendanceSheet> saveAttendance(
      int eventId, Map<int, AttendanceStatus> marks) async {
    final records = marks.entries
        .map((e) => {'student_id': e.key, 'status': e.value.name})
        .toList();
    final data =
        await _api.put('/events/$eventId/attendance', {'records': records});
    return AttendanceSheet.fromJson(data as Map<String, dynamic>);
  }
}
