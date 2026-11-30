enum UserRole { student, organizer }

UserRole parseRole(String? value) =>
    value == 'organizer' ? UserRole.organizer : UserRole.student;

class User {
  const User({
    required this.id,
    required this.fullName,
    required this.email,
    required this.role,
    this.clubId,
  });

  final int id;
  final String fullName;
  final String email;
  final UserRole role;
  final int? clubId;

  bool get isOrganizer => role == UserRole.organizer;
  bool get isStudent => role == UserRole.student;

  String get roleLabel => isOrganizer ? 'Club Organizer' : 'Student';

  factory User.fromJson(Map<String, dynamic> json) => User(
        id: json['id'] as int,
        fullName: json['full_name'] as String,
        email: json['email'] as String,
        role: parseRole(json['role'] as String?),
        clubId: json['club_id'] as int?,
      );
}
