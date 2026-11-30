import 'event.dart';

enum AttendanceStatus { present, absent }

AttendanceStatus parseAttendance(String value) =>
    value == 'present' ? AttendanceStatus.present : AttendanceStatus.absent;

class AttendanceRecord {
  const AttendanceRecord({
    required this.eventId,
    required this.studentId,
    required this.status,
    this.studentName,
    this.markedAt,
  });

  final int eventId;
  final int studentId;
  final String? studentName;
  final AttendanceStatus status;
  final DateTime? markedAt;

  factory AttendanceRecord.fromJson(Map<String, dynamic> json) =>
      AttendanceRecord(
        eventId: json['event_id'] as int,
        studentId: json['student_id'] as int,
        studentName: json['student_name'] as String?,
        status: parseAttendance(json['status'] as String),
        markedAt: parseOptionalServerTime(json['marked_at']),
      );
}

class AttendanceSheet {
  const AttendanceSheet({
    required this.records,
    required this.present,
    required this.absent,
    required this.registered,
  });

  final List<AttendanceRecord> records;
  final int present;
  final int absent;
  final int registered;

  factory AttendanceSheet.fromJson(Map<String, dynamic> json) {
    final summary = json['summary'] as Map<String, dynamic>;
    return AttendanceSheet(
      records: (json['records'] as List)
          .map((r) => AttendanceRecord.fromJson(r as Map<String, dynamic>))
          .toList(),
      present: summary['present'] as int,
      absent: summary['absent'] as int,
      registered: summary['registered'] as int,
    );
  }
}
