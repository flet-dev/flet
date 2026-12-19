import 'package:flet/flet.dart';
import 'package:flutter_test/flutter_test.dart';

FletBackend backend({bool? isolated, FletBackend? parent}) {
  final backend = FletBackend(
    pageUri: Uri.parse('mock'),
    assetsDir: '',
    multiView: false,
    extensions: [],
    isolated: isolated,
    parentFletBackend: parent,
  );
  addTearDown(backend.dispose);
  return backend;
}

void main() {
  test('an embedded app can opt in and its descendants inherit isolation', () {
    final root = backend(isolated: false);
    expect(backend(parent: root).isolated, isFalse);

    final isolated = backend(parent: root, isolated: true);
    expect(isolated.isolated, isTrue);
    final child = backend(parent: isolated);
    expect(child.isolated, isTrue);
    expect(backend(parent: child, isolated: false).isolated, isTrue);
  });
}
