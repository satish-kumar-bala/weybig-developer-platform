import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'control.dart';

Future<void> main() async {
  final binding = WidgetsFlutterBinding.ensureInitialized();
  runApp(controlledApp());
  await binding.endOfFrame;
  await serveControls(
    ScreenControls(LiveWidgetController(binding)),
    const String.fromEnvironment('CONTROL_TOKEN'),
  );
}
