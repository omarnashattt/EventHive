/// Form validators. They give quick feedback in the UI; the backend validates
/// every request again and has the final word.
class Validators {
  Validators._();

  static final _email = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

  static String? required(String? value, [String label = 'This field']) =>
      (value == null || value.trim().isEmpty) ? '$label is required' : null;

  static String? Function(String?) minLength(int min, String label) => (value) {
        final empty = required(value, label);
        if (empty != null) return empty;
        return value!.trim().length < min
            ? '$label must be at least $min characters'
            : null;
      };

  static String? email(String? value) {
    final empty = required(value, 'Email');
    if (empty != null) return empty;
    return _email.hasMatch(value!.trim())
        ? null
        : 'Enter a valid email address';
  }

  static String? password(String? value) {
    if (value == null || value.isEmpty) return 'Password is required';
    if (value.length < 8) return 'Password must be at least 8 characters';
    return null;
  }

  static String? positiveInt(String? value, String label) {
    final empty = required(value, label);
    if (empty != null) return empty;
    final n = int.tryParse(value!.trim());
    if (n == null || n < 1) return '$label must be a whole number above 0';
    if (n > 100000) return '$label is too large';
    return null;
  }
}
