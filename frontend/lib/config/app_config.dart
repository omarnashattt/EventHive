import 'package:flutter/foundation.dart';

/// App-wide configuration. Only the API address lives here; the frontend never
/// holds database credentials or server secrets.
class AppConfig {
  AppConfig._();

  /// Override at build/run time:
  ///   flutter run --dart-define=API_BASE_URL=http://192.168.1.20:5000/api
  static const String _override = String.fromEnvironment('API_BASE_URL');

  static String get apiBaseUrl {
    if (_override.isNotEmpty) return _override;
    // The Android emulator reaches the host machine through 10.0.2.2.
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:5000/api';
    }
    return 'http://localhost:5000/api';
  }

  static const Duration requestTimeout = Duration(seconds: 15);
}
