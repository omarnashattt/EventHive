class Club {
  const Club({
    required this.id,
    required this.name,
    this.description,
    this.contactEmail,
    this.organizerId,
    this.organizerName,
  });

  final int id;
  final String name;
  final String? description;
  final String? contactEmail;
  final int? organizerId;
  final String? organizerName;

  factory Club.fromJson(Map<String, dynamic> json) => Club(
        id: json['id'] as int,
        name: json['name'] as String,
        description: json['description'] as String?,
        contactEmail: json['contact_email'] as String?,
        organizerId: json['organizer_id'] as int?,
        organizerName: json['organizer_name'] as String?,
      );
}
