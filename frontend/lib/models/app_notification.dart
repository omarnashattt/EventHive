import 'event.dart';

class AppNotification {
  const AppNotification({
    required this.id,
    required this.title,
    required this.message,
    required this.isRead,
    required this.createdAt,
    this.eventId,
  });

  final int id;
  final String title;
  final String message;
  final bool isRead;
  final DateTime createdAt;
  final int? eventId;

  factory AppNotification.fromJson(Map<String, dynamic> json) =>
      AppNotification(
        id: json['id'] as int,
        title: json['title'] as String,
        message: json['message'] as String,
        isRead: json['is_read'] as bool,
        createdAt: parseServerTime(json['created_at'] as String),
        eventId: json['event_id'] as int?,
      );
}
