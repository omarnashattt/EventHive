import 'package:flutter/foundation.dart';

import '../models/app_notification.dart';
import '../services/api_client.dart';
import '../services/notification_service.dart';

/// Notification list plus the unread count shown as a badge in the nav bar.
class NotificationProvider extends ChangeNotifier {
  NotificationProvider(this._service);

  final NotificationService _service;

  List<AppNotification> _items = const [];
  int _unread = 0;
  bool _loading = false;
  String? _error;

  List<AppNotification> get items => _items;
  int get unreadCount => _unread;
  bool get loading => _loading;
  String? get error => _error;

  Future<void> refresh() async {
    _loading = true;
    _error = null;
    notifyListeners();
    try {
      final page = await _service.list();
      _items = page.items;
      _unread = page.unreadCount;
    } on ApiException catch (e) {
      _error = e.message;
    } finally {
      _loading = false;
      notifyListeners();
    }
  }

  Future<void> markRead(AppNotification note) async {
    if (note.isRead) return;
    await _service.markRead(note.id);
    await refresh();
  }

  Future<void> markAllRead() async {
    await _service.markAllRead();
    await refresh();
  }

  void clear() {
    _items = const [];
    _unread = 0;
    _error = null;
    notifyListeners();
  }
}
