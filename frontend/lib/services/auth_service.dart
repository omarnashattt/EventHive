import '../models/user.dart';
import 'api_client.dart';

class AuthResult {
  const AuthResult(this.token, this.user);
  final String token;
  final User user;
}

class AuthService {
  AuthService(this._api);
  final ApiClient _api;

  AuthResult _parse(dynamic data) {
    final map = data as Map<String, dynamic>;
    return AuthResult(
      map['token'] as String,
      User.fromJson(map['user'] as Map<String, dynamic>),
    );
  }

  Future<AuthResult> login(String email, String password) async => _parse(
      await _api.post('/auth/login', {'email': email, 'password': password}));

  Future<AuthResult> register({
    required String fullName,
    required String email,
    required String password,
    required UserRole role,
    String? clubName,
  }) async {
    final data = await _api.post('/auth/register', {
      'full_name': fullName,
      'email': email,
      'password': password,
      'role': role.name,
      if (clubName != null && clubName.isNotEmpty) 'club_name': clubName,
    });
    return _parse(data);
  }

  Future<User> me() async =>
      User.fromJson(await _api.get('/auth/me') as Map<String, dynamic>);

  Future<void> logout() async => _api.post('/auth/logout');

  Future<User> updateProfile(Map<String, dynamic> changes) async =>
      User.fromJson(
          await _api.patch('/auth/me', changes) as Map<String, dynamic>);
}
