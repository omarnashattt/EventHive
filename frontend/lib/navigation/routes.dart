import 'package:material_ui/material_ui.dart';

import '../models/club.dart';
import '../models/event.dart';

/// Route names and typed navigation helpers.
///
/// This file imports no screens, so any screen can use it without creating an
/// import cycle. The table that maps names to screens is in app_router.dart,
/// and only app.dart imports that.
class AppRoutes {
  AppRoutes._();

  static const register = '/register';
  static const eventDetails = '/event';
  static const eventForm = '/event/form';
  static const eventManage = '/event/manage';
  static const clubProfile = '/club';
  static const clubEdit = '/club/edit';

  // Typed helpers so call sites can't pass the wrong argument type.
  static Future<void> openEvent(BuildContext context, int eventId) =>
      Navigator.pushNamed(context, eventDetails, arguments: eventId);

  static Future<bool?> openEventForm(BuildContext context, {Event? existing}) =>
      Navigator.pushNamed<bool>(context, eventForm, arguments: existing);

  static Future<void> openEventManage(BuildContext context, int eventId) =>
      Navigator.pushNamed(context, eventManage, arguments: eventId);

  static Future<void> openClub(BuildContext context, int clubId) =>
      Navigator.pushNamed(context, clubProfile, arguments: clubId);

  static Future<bool?> openClubEdit(BuildContext context, {Club? existing}) =>
      Navigator.pushNamed<bool>(context, clubEdit, arguments: existing);
}
