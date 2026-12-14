import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:weybig_developer/catalog.dart';

void main() {
  for (final section in ['basics', 'hackathons', 'marketing', 'campaigns']) {
    testWidgets(
      '$section shows explanations before tasks and guides every lab',
      (tester) async {
        SharedPreferences.setMockInitialValues({});
        final prefs = await SharedPreferences.getInstance();
        final catalog = AcademyCatalog(
          jsonDecode(File('assets/catalog.json').readAsStringSync()) as Entry,
        );
        await tester.binding.setSurfaceSize(const Size(360, 740));
        addTearDown(() => tester.binding.setSurfaceSize(null));
        Finder key(String id) => find.byKey(ValueKey(id));
        Future<void> tap(String id) async {
          await tester.ensureVisible(key(id));
          await tester.pumpAndSettle();
          await tester.tap(key(id));
          await tester.pumpAndSettle();
        }

        double y(Finder f) => tester.getTopLeft(f.first).dy;
        for (final e in catalog.entries(section)) {
          await tester.pumpWidget(
            MaterialApp(
              key: ValueKey(e['id']),
              home: CatalogPage(
                catalog: catalog,
                prefs: prefs,
                section: section,
                entry: e,
              ),
            ),
          );
          await tester.pumpAndSettle();
          if (section != 'hackathons' && section != 'campaigns') {
            expect(
              y(find.text(e['body'])),
              lessThan(y(find.text('An example'))),
            );
            expect(
              y(find.text('An example')),
              lessThan(y(find.text(e['question']))),
            );
            expect(y(key('pick-answer-0')), lessThan(y(key('pick-lab'))));
            {
              expect(find.text('Project steps'), findsNothing);
            }
          } else {
            expect(
              y(find.text('What you need')),
              lessThan(y(find.text('Project steps'))),
            );
            await tap('pick-beginner');
            expect(
              find.text(
                (section == 'campaigns' ? catalog.marketing : catalog.lessons)
                    .firstWhere((l) => l['id'] == e['topic'])['body'],
              ),
              findsOneWidget,
            );
            await tap('back');
          }
          await tap('pick-lab');
          expect(
            y(find.text(e['labGuide']['explanation'])),
            lessThan(y(key('pick-sample'))),
          );
          await tap('pick-sample');
          await tap('pick-calculate');
          expect(y(find.text('3. Read your result')), lessThan(740));
          expect(y(find.text('3. Read your result')), greaterThan(0));
          expect(
            y(find.text('3. Read your result')),
            lessThan(y(find.text(e['labGuide']['tryNext']))),
          );
          expect(
            y(find.text(e['labGuide']['tryNext'])),
            lessThan(y(key('pick-keep'))),
          );
          await tap('back');
          expect(tester.takeException(), isNull);
        }
      },
      timeout: const Timeout(Duration(minutes: 5)),
    );
  }
}
