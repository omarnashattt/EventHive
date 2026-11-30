import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config/app_config.dart';

/// Error raised for any failed API call. [fieldErrors] holds per-field
/// validation messages from the backend's `errors` object.
class ApiException implements Exception {
  ApiException(this.message,
      {this.statusCode, Map<String, String>? fieldErrors})
      : fieldErrors = fieldErrors ?? const {};

  final String message;
  final int? statusCode;
  final Map<String, String> fieldErrors;

  bool get isNetworkError => statusCode == null;

  /// Message plus any field errors, suitable for a snackbar.
  String get details => fieldErrors.isEmpty
      ? message
      : '$message: ${fieldErrors.values.join(' ')}';

  @override
  String toString() => details;
}

/// Thin JSON-over-HTTP client for the Flask API.
///
/// Every response uses the envelope `{success, message, data | errors}`;
/// this class unwraps `data` on success and throws [ApiException] otherwise.
class ApiClient {
  ApiClient({http.Client? httpClient, String? baseUrl})
      : _http = httpClient ?? http.Client(),
        baseUrl = baseUrl ?? AppConfig.apiBaseUrl;

  final http.Client _http;
  final String baseUrl;

  /// JWT for the logged-in user, attached as a Bearer token.
  String? token;

  /// Called when an authenticated request gets 401 (expired/revoked token).
  void Function()? onUnauthorized;

  Future<dynamic> get(String path, {Map<String, String>? query}) =>
      _send('GET', path, query: query);

  Future<dynamic> post(String path, [Object? body]) =>
      _send('POST', path, body: body);

  Future<dynamic> put(String path, [Object? body]) =>
      _send('PUT', path, body: body);

  Future<dynamic> patch(String path, [Object? body]) =>
      _send('PATCH', path, body: body);

  Future<dynamic> delete(String path) => _send('DELETE', path);

  Future<dynamic> _send(
    String method,
    String path, {
    Object? body,
    Map<String, String>? query,
  }) async {
    var uri = Uri.parse('$baseUrl$path');
    if (query != null && query.isNotEmpty) {
      uri = uri.replace(queryParameters: query);
    }
    final request = http.Request(method, uri)
      ..headers['Accept'] = 'application/json';
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    final hadToken = token != null;
    if (hadToken) request.headers['Authorization'] = 'Bearer $token';

    final http.Response response;
    try {
      final streamed =
          await _http.send(request).timeout(AppConfig.requestTimeout);
      response = await http.Response.fromStream(streamed);
    } on TimeoutException {
      throw ApiException(
          'The server took too long to respond. Please try again.');
    } catch (_) {
      throw ApiException(
          'Cannot reach the EventHive server. Check your connection.');
    }

    Map<String, dynamic>? json;
    if (response.body.isNotEmpty) {
      try {
        final decoded = jsonDecode(response.body);
        if (decoded is Map<String, dynamic>) json = decoded;
      } on FormatException {
        json = null;
      }
    }

    final ok = response.statusCode >= 200 && response.statusCode < 300;
    if (ok && json != null && json['success'] == true) {
      return json['data'];
    }

    if (response.statusCode == 401 && hadToken) {
      onUnauthorized?.call();
    }
    final errors = <String, String>{};
    final rawErrors = json?['errors'];
    if (rawErrors is Map) {
      rawErrors.forEach((key, value) => errors['$key'] = '$value');
    }
    throw ApiException(
      (json?['message'] as String?) ??
          'Request failed (${response.statusCode})',
      statusCode: response.statusCode,
      fieldErrors: errors,
    );
  }
}
