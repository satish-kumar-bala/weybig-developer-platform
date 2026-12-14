import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:weybig_developer/competition_round.dart';

void main() {
  testWidgets('A timed round shows questions, counts down and keeps answers', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: TimedRoundPage(
          competition: 'hackathon',
          round: 'r1',
          accountKey: 'k',
          start: () async => {
            'title': 'Round 1',
            'instructions': 'Twenty minutes. One attempt per team.',
            'seconds_left': 125,
            'started_by': 'ravi@x.com',
            'questions': [
              {
                'id': 'q1',
                'type': 'choice',
                'text': 'Pick B',
                'options': ['A', 'B'],
                'points': 1,
              },
              {
                'id': 'q2',
                'type': 'number',
                'text': 'Pi to 2 places',
                'options': [],
                'points': 2,
              },
            ],
          },
        ),
      ),
    );
    await tester.pump();
    expect(find.text('Round 1'), findsOneWidget);
    expect(find.text('Twenty minutes. One attempt per team.'), findsOneWidget);
    expect(find.text('1. Pick B'), findsOneWidget);
    expect(find.text('2. Pi to 2 places  (2 points)'), findsOneWidget);
    expect(find.text('2:05'), findsOneWidget);
    await tester.pump(const Duration(seconds: 1));
    expect(find.text('2:04'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('pick-q1-1')));
    await tester.enterText(find.byKey(const ValueKey('answer-q2')), '3.14');
    await tester.pump();
    final picked = tester.widget<RadioListTile<String>>(
      find.byKey(const ValueKey('pick-q1-1')),
    );
    expect(picked.value, '1');
    // Sending asks first; "Keep answering" leaves everything as it was.
    await tester.ensureVisible(find.byKey(const ValueKey('pick-send')));
    await tester.tap(find.byKey(const ValueKey('pick-send')));
    for (var i = 0; i < 5; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.text('Send your answers?'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('pick-cancel')));
    for (var i = 0; i < 5; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.text('Send your answers?'), findsNothing);
    await tester.pumpWidget(const SizedBox()); // stop the timer
  });
}
