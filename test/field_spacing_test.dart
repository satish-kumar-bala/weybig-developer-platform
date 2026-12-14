import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:weybig_developer/main.dart';

void main() {
  for (final lab in Lab.values) {
    testWidgets('${lab.name} keeps labels and actions clear on a small phone', (
      tester,
    ) async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      await tester.binding.setSurfaceSize(const Size(320, 680));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(
        MaterialApp(
          home: MediaQuery(
            data: const MediaQueryData(
              size: Size(320, 680),
              padding: EdgeInsets.only(bottom: 48),
              viewPadding: EdgeInsets.only(bottom: 48),
              textScaler: TextScaler.linear(1.4),
            ),
            child: Experiment(lab: lab, store: prefs),
          ),
        ),
      );
      await tester.pumpAndSettle();
      Finder field(String key) => find.byKey(ValueKey(key));
      void checkSpacing() {
        expect(
          tester.getTopLeft(field('input')).dy -
              tester.getBottomLeft(field('hypothesis')).dy,
          greaterThanOrEqualTo(16),
        );
        expect(
          tester.getTopLeft(field('run')).dy -
              tester.getBottomLeft(field('input')).dy,
          greaterThanOrEqualTo(12),
        );
      }

      checkSpacing();
      await tester.enterText(
        field('hypothesis'),
        'I expect the experiment to show a result for this sample. I will compare the output.',
      );
      await tester.pumpAndSettle();
      checkSpacing();
      await tester.ensureVisible(field('run'));
      await tester.pumpAndSettle();
      expect(tester.getBottomLeft(field('run')).dy, lessThanOrEqualTo(632.01));
      await tester.tap(field('run'));
      await tester.pumpAndSettle();
      expect(
        tester.getTopLeft(field('findings')).dy -
            tester.getBottomLeft(field('output')).dy,
        greaterThanOrEqualTo(16),
      );
      expect(tester.takeException(), isNull);
    });
  }
}
