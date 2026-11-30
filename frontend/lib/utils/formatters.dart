import 'package:intl/intl.dart';

final _day = DateFormat('EEE, d MMM yyyy');
final _time = DateFormat('h:mm a');
final _short = DateFormat('d MMM, h:mm a');

String formatDay(DateTime dt) => _day.format(dt);

String formatTime(DateTime dt) => _time.format(dt);

String formatShort(DateTime dt) => _short.format(dt);

/// "Mon, 1 Dec 2026 · 3:00 PM – 5:00 PM", or both full dates if it spans days.
String formatRange(DateTime start, DateTime end) {
  final sameDay = start.year == end.year &&
      start.month == end.month &&
      start.day == end.day;
  if (sameDay) {
    return '${formatDay(start)} · ${formatTime(start)} – ${formatTime(end)}';
  }
  return '${formatShort(start)} – ${formatShort(end)}';
}
