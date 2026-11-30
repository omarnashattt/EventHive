DateTime parseServerTime(String value) => DateTime.parse(value).toLocal();

DateTime? parseOptionalServerTime(Object? value) =>
    value is String ? parseServerTime(value) : null;

class Event {
  const Event({
    required this.id,
    required this.clubId,
    required this.clubName,
    required this.title,
    required this.location,
    required this.startTime,
    required this.endTime,
    required this.capacity,
    required this.registeredCount,
    required this.seatsLeft,
    required this.status,
    this.description,
    this.isRegistered,
  });

  final int id;
  final int clubId;
  final String clubName;
  final String title;
  final String? description;
  final String location;
  final DateTime startTime;
  final DateTime endTime;
  final int capacity;
  final int registeredCount;
  final int seatsLeft;

  /// scheduled | cancelled | completed
  final String status;

  /// Only present when a student is viewing.
  final bool? isRegistered;

  bool get isCancelled => status == 'cancelled';
  bool get isFull => seatsLeft <= 0;
  bool get hasStarted => !DateTime.now().isBefore(startTime);
  bool get isPast => DateTime.now().isAfter(endTime);

  /// Mirrors the backend rule; the backend still makes the final decision.
  bool get isOpenForRegistration => status == 'scheduled' && !hasStarted;

  factory Event.fromJson(Map<String, dynamic> json) => Event(
        id: json['id'] as int,
        clubId: json['club_id'] as int,
        clubName: (json['club_name'] as String?) ?? '',
        title: json['title'] as String,
        description: json['description'] as String?,
        location: json['location'] as String,
        startTime: parseServerTime(json['start_time'] as String),
        endTime: parseServerTime(json['end_time'] as String),
        capacity: json['capacity'] as int,
        registeredCount: json['registered_count'] as int,
        seatsLeft: json['seats_left'] as int,
        status: json['status'] as String,
        isRegistered: json['is_registered'] as bool?,
      );
}
