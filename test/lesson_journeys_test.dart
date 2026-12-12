import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:weybig_developer/catalog.dart';

void main() {
  for (final section in ['basics', 'marketing']) {
    testWidgets(
      'Every $section topic can be completed and reopened with progress',
      (tester) async {
        final catalog = AcademyCatalog(
          jsonDecode(File('assets/catalog.json').readAsStringSync()) as Entry,
        );
        SharedPreferences.setMockInitialValues({});
        final prefs = await SharedPreferences.getInstance();
        await tester.pumpWidget(
          MaterialApp(
            home: CatalogPage(catalog: catalog, prefs: prefs, section: section),
          ),
        );
        Future<void> tapKey(String key) async {
          final widget = find.byKey(ValueKey(key));
          await tester.ensureVisible(widget);
          await tester.tap(widget);
          await tester.pumpAndSettle();
        }

        expect(catalog.entries(section), isNotEmpty);
        for (final lesson in catalog.entries(section)) {
          final id = lesson['id'];
          await tapKey('pick-$id');
          await tapKey('pick-answer-${1 - (lesson['answer'] as int)}');
          expect(find.text('Try again.'), findsOneWidget);
          await tapKey('pick-answer-${lesson['answer']}');
          expect(find.text('Completed on this device.'), findsOneWidget);
          await tapKey('back');
          await tapKey('pick-$id');
          expect(
            tester
                .state<CatalogPageState>(find.byType(CatalogPage))
                .snapshot()['completed'],
            true,
          );
          expect(
            prefs.getBool('$section.$id'),
            isTrue,
            reason: 'saved under its own section',
          );
          await tapKey('back');
        }
      },
    );
  }
}
