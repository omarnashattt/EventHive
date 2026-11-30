import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../state/notification_provider.dart';

class ShellTab {
  const ShellTab({
    required this.label,
    required this.icon,
    required this.selectedIcon,
    required this.builder,
    this.showsUnreadBadge = false,
  });

  final String label;
  final IconData icon;
  final IconData selectedIcon;
  final WidgetBuilder builder;
  final bool showsUnreadBadge;
}

/// Bottom-navigation scaffold shared by the student and organizer dashboards.
/// Tabs are rebuilt when selected so their data is always fresh.
class RoleShell extends StatefulWidget {
  const RoleShell({super.key, required this.tabs});

  final List<ShellTab> tabs;

  @override
  State<RoleShell> createState() => _RoleShellState();
}

class _RoleShellState extends State<RoleShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final unread = context.watch<NotificationProvider>().unreadCount;
    final tab = widget.tabs[_index];
    return Scaffold(
      body: KeyedSubtree(key: ValueKey(_index), child: tab.builder(context)),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) {
          setState(() => _index = i);
          context.read<NotificationProvider>().refresh();
        },
        destinations: [
          for (final t in widget.tabs)
            NavigationDestination(
              label: t.label,
              icon: Badge(
                isLabelVisible: t.showsUnreadBadge && unread > 0,
                label: Text('$unread'),
                child: Icon(t.icon),
              ),
              selectedIcon: Icon(t.selectedIcon),
            ),
        ],
      ),
    );
  }
}
