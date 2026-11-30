import '../models/app_notification.dart';
import 'api_client.dart';

class NotificationPage {
  const NotificationPage(this.items, this.unreadCount);
  final List<AppNotification> items;
  final int unreadCount;
}

class NotificationService {
  NotificationService(this._api);
  final ApiClient _api;

  Future<NotificationPage> list() async {
    final data = await _api.get('/notifications') as Map<String, dynamic>;
    return NotificationPage(
      (data['items'] as List)
          .map((n) => AppNotification.fromJson(n as Map<String, dynamic>))
          .toList(),
      data['unread_count'] as int,
    );
  }

  Future<void> markRead(int id) async => _api.patch('/notifications/$id/read');

  Future<void> markAllRead() async => _api.patch('/notifications/read-all');
}
