import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:weybig_developer/main.dart';

void main() {
  test('Fixtures check both correct and incorrect inputs', () {
    expect(Lab.retrieval.run('soil').passed, isTrue);
    expect(Lab.retrieval.run('').passed, isFalse);
    expect(Lab.automation.run('29').passed, isTrue);
    expect(Lab.automation.run('26').passed, isFalse);
    expect(Lab.automation.run('NaN').passed, isFalse);
    expect(Lab.ads.run('B').passed, isTrue);
    expect(Lab.ads.run(' b ').passed, isTrue);
    expect(Lab.ads.run('C').passed, isFalse, reason: 'most clicks, worst rate');
    expect(Lab.ads.run('A').passed, isFalse);
    expect(Lab.ads.run('Z').log, 'Enter A, B or C.');
    expect(Lab.ads.run('C').log, contains('1.5% of views clicked'));
  });
  testWidgets('Open a challenge and save a reproducible result', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(const PilotApp());
    await tester.pumpAndSettle();
    // The labs open from Help, Learn the basics.
    await tester.tap(find.byKey(const ValueKey('pick-help')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('pick-learn')));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Find the right note'));
    await tester.tap(find.text('Find the right note'));
    await tester.pumpAndSettle();
    expect(find.textContaining('How this lab works'), findsOneWidget);
    expect(find.textContaining('What you learn'), findsOneWidget);
    await tester.ensureVisible(find.text('Run experiment'));
    await tester.tap(find.text('Run experiment'));
    await tester.pumpAndSettle();
    expect(find.text('Acceptance check passed'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Save to notebook'),
      180,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Save to notebook'));
    await tester.pumpAndSettle();
    expect(
      (await SharedPreferences.getInstance()).containsKey('retrieval'),
      isTrue,
    );
  });
}
