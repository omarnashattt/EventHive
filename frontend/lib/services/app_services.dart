import 'api_client.dart';
import 'auth_service.dart';
import 'club_service.dart';
import 'event_service.dart';
import 'notification_service.dart';
import 'token_storage.dart';

/// One place that builds the API client and every service on top of it.
/// Provided at the root of the widget tree; screens read it with
/// `context.read<AppServices>()`.
class AppServices {
  AppServices({ApiClient? api, TokenStorage? tokenStorage})
      : api = api ?? ApiClient(),
        tokenStorage = tokenStorage ?? TokenStorage() {
    auth = AuthService(this.api);
    events = EventService(this.api);
    clubs = ClubService(this.api);
    notifications = NotificationService(this.api);
  }

  final ApiClient api;
  final TokenStorage tokenStorage;
  late final AuthService auth;
  late final EventService events;
  late final ClubService clubs;
  late final NotificationService notifications;
}
