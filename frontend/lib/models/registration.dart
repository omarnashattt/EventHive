import 'event.dart';

class RegisteredStudent {
  const RegisteredStudent(
      {required this.id, required this.fullName, required this.email});

  final int id;
  final String fullName;
  final String email;

  factory RegisteredStudent.fromJson(Map<String, dynamic> json) =>
      RegisteredStudent(
        id: json['id'] as int,
        fullName: json['full_name'] as String,
        email: json['email'] as String,
      );
}

class Registration {
  const Registration({
    required this.id,
    required this.eventId,
    required this.studentId,
    required this.status,
    required this.registeredAt,
    this.cancelledAt,
    this.event,
    this.student,
  });

  final int id;
  final int eventId;
  final int studentId;

  /// registered | cancelled
  final String status;
  final DateTime registeredAt;
  final DateTime? cancelledAt;
  final Event? event;
  final RegisteredStudent? student;

  bool get isActive => status == 'registered';

  factory Registration.fromJson(Map<String, dynamic> json) => Registration(
        id: json['id'] as int,
        eventId: json['event_id'] as int,
        studentId: json['student_id'] as int,
        status: json['status'] as String,
        registeredAt: parseServerTime(json['registered_at'] as String),
        cancelledAt: parseOptionalServerTime(json['cancelled_at']),
        event: json['event'] is Map<String, dynamic>
            ? Event.fromJson(json['event'] as Map<String, dynamic>)
            : null,
        student: json['student'] is Map<String, dynamic>
            ? RegisteredStudent.fromJson(
                json['student'] as Map<String, dynamic>)
            : null,
      );
}
