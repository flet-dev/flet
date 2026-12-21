import 'package:material_ui/material_ui.dart';

import '../utils/launch_url.dart';

/// A red box that shows an error in place of a control.
///
/// Its text is selectable. Text in a selection area takes its mouse cursor
/// from [DefaultSelectionStyle], so the "Learn more" link sets it there to
/// show a hand.
class ErrorControl extends StatelessWidget {
  /// The error, in the first line.
  final String message;

  /// More detail about the error, shown under [message] as plain text.
  final String? description;

  /// A page that explains the error, linked by "Learn more" under the
  /// description and opened in a new browser tab or the default browser.
  final String? url;

  const ErrorControl(this.message, {super.key, this.description, this.url});

  @override
  Widget build(BuildContext context) {
    debugPrint("ErrorControl build: $message");
    List<Widget> lines = [
      Text(message, style: const TextStyle(color: Colors.white, fontSize: 12))
    ];
    if (description != null) {
      lines.addAll([
        const SizedBox(height: 5),
        Text(description!,
            style: const TextStyle(color: Colors.white70, fontSize: 11))
      ]);
    }
    if (url != null) {
      lines.addAll([
        const SizedBox(height: 5),
        DefaultSelectionStyle.merge(
          mouseCursor: SystemMouseCursors.click,
          child: GestureDetector(
            onTap: () => openWebBrowser(Url(url!, "_blank")),
            child: Text("Learn more",
                style: const TextStyle(
                    color: Colors.white,
                    fontSize: 11,
                    decoration: TextDecoration.underline,
                    decorationColor: Colors.white)),
          ),
        )
      ]);
    }
    return SelectionArea(
        child: Container(
      padding: const EdgeInsets.all(5),
      decoration: BoxDecoration(
          color: Colors.red, borderRadius: BorderRadius.circular(3)),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: lines,
      ),
    ));
  }
}
