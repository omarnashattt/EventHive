import '../models/club.dart';
import 'api_client.dart';

class ClubService {
  ClubService(this._api);
  final ApiClient _api;

  Future<List<Club>> list({String? search}) async {
    final data = await _api.get('/clubs', query: {
      if (search != null && search.isNotEmpty) 'q': search,
    }) as List;
    return data.map((c) => Club.fromJson(c as Map<String, dynamic>)).toList();
  }

  Future<Club> get(int id) async =>
      Club.fromJson(await _api.get('/clubs/$id') as Map<String, dynamic>);

  /// The organizer's own club, or null if they have not created one yet.
  Future<Club?> mine() async {
    try {
      return Club.fromJson(await _api.get('/clubs/me') as Map<String, dynamic>);
    } on ApiException catch (e) {
      if (e.statusCode == 404) return null;
      rethrow;
    }
  }

  Future<Club> create(Map<String, dynamic> fields) async =>
      Club.fromJson(await _api.post('/clubs', fields) as Map<String, dynamic>);

  Future<Club> updateMine(Map<String, dynamic> fields) async => Club.fromJson(
      await _api.patch('/clubs/me', fields) as Map<String, dynamic>);
}
