import 'package:material_ui/material_ui.dart';

/// Full-width filled button that shows a spinner and ignores taps while busy.
class PrimaryButton extends StatelessWidget {
  const PrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.loading = false,
    this.icon,
  });

  final String label;
  final VoidCallback? onPressed;
  final bool loading;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final child = loading
        ? const SizedBox(
            height: 20,
            width: 20,
            child: CircularProgressIndicator(strokeWidth: 2),
          )
        : Text(label);
    return SizedBox(
      width: double.infinity,
      height: 48,
      child: icon != null && !loading
          ? FilledButton.icon(
              onPressed: onPressed, icon: Icon(icon), label: child)
          : FilledButton(onPressed: loading ? null : onPressed, child: child),
    );
  }
}
