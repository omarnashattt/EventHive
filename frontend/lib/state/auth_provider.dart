import 'package:flutter/foundation.dart';

import '../models/user.dart';
import '../services/api_client.dart';
import '../services/app_services.dart';

enum AuthStatus { unknown, authenticated, unauthenticated }

/// Holds the logged-in user and token. The role shown in the UI comes from
/// the server's user record; the backend enforces it on every request.
class AuthProvider extends ChangeNotifier {
  AuthProvider(this._services) {
    _services.api.onUnauthorized = _handleUnauthorized;
  }

  final AppServices _services;

  AuthStatus _status = AuthStatus.unknown;
  User? _user;

  AuthStatus get status => _status;
  User? get user => _user;
  bool get isLoggedIn => _status == AuthStatus.authenticated;

  /// Restore a saved session on app start.
  Future<void> bootstrap() async {
    final token = await _services.tokenStorage.read();
    if (token == null) {
      _setLoggedOut();
      return;
    }
    _services.api.token = token;
    try {
      _user = await _services.auth.me();
      _status = AuthStatus.authenticated;
      notifyListeners();
    } on ApiException catch (e) {
      if (e.isNetworkError) {
        // Keep the token; the user can retry once the server is reachable.
        _services.api.token = null;
        _status = AuthStatus.unauthenticated;
        notifyListeners();
      } else {
        await _clearSession();
      }
    }
  }

  Future<void> login(String email, String password) async {
    final result = await _services.auth.login(email, password);
    await _startSession(result.token, result.user);
  }

  Future<void> register({
    required String fullName,
    required String email,
    required String password,
    required UserRole role,
    String? clubName,
  }) async {
    final result = await _services.auth.register(
      fullName: fullName,
      email: email,
      password: password,
      role: role,
      clubName: clubName,
    );
    await _startSession(result.token, result.user);
  }

  Future<void> logout() async {
    try {
      await _services.auth.logout(); // revokes the token server-side
    } on ApiException {
      // Log out locally even if the server is unreachable.
    }
    await _clearSession();
  }

  Future<void> updateProfile(Map<String, dynamic> changes) async {
    _user = await _services.auth.updateProfile(changes);
    notifyListeners();
  }

  /// Re-fetch the user, e.g. after an organizer creates their club.
  Future<void> refreshUser() async {
    _user = await _services.auth.me();
    notifyListeners();
  }

  Future<void> _startSession(String token, User user) async {
    _services.api.token = token;
    await _services.tokenStorage.write(token);
    _user = user;
    _status = AuthStatus.authenticated;
    notifyListeners();
  }

  Future<void> _clearSession() async {
    _services.api.token = null;
    await _services.tokenStorage.clear();
    _setLoggedOut();
  }

  void _setLoggedOut() {
    _user = null;
    _status = AuthStatus.unauthenticated;
    notifyListeners();
  }

  void _handleUnauthorized() {
    if (_status == AuthStatus.authenticated) {
      _clearSession();
    }
  }
}
