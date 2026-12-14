import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:weybig_developer/catalog.dart';
import 'package:weybig_developer/main.dart';

import 'package:weybig_developer/workshop.dart';

void main() {
  test('All topic labs run the sample and reject missing fields', () {
    final data =
        jsonDecode(File('assets/catalog.json').readAsStringSync()) as Entry;
    final all = [...data['events'], ...data['marketing']];
    expect(all, hasLength(30));
    for (final e in all) {
      final g = e['labGuide'];
      final id = e['id'];
      final result = evaluateLab(id, g, g['example'].join('\n'));
      expect(
        result,
        contains(switch (id) {
          'robotics' => 'Destination reached',
          'practice' => 'Both warm',
          'aviation' => '95',
          'space' => '-7',
          'energy' => '4.00',
          'agriculture' => '4.00',
          'electronics' => 'Stale',
          'blockchain' => '2.0',
          'vision' => '85',
          'science' => '20',
          'ads' => '3.00%',
          'analytics' => '235',
          'referrals' => '15.00%',
          'gtm' => '12.0%',
          'pmf' => '60.0%',
          'pricing' => '₹300.00',
          'positioning' => 'Club Calendar',
          'integration' => '200 • Room 4',
          _ => 'Draft preview',
        }),
        reason: id,
      );
      expect(evaluateLab(id, g, ''), contains('one line'));
      if (id == 'gtm') {
        expect(
          evaluateLab(id, g, 'Stand\n40\n8\n10'),
          contains('2 more saves'),
        );
      }
      if (id == 'pmf') {
        expect(evaluateLab(id, g, '20\n12\n40\n28'), contains('B has higher'));
      }
      if (id == 'pricing') {
        expect(evaluateLab(id, g, '150\n60\n6\n300'), contains('₹240.00'));
      }
      if (id == 'integration') {
        expect(evaluateLab(id, g, 'E9\nroom'), contains('404'));
        expect(evaluateLab(id, g, 'E1\nwrong'), contains('400'));
      }
      if (id == 'robotics') {
        expect(evaluateLab(id, g, 'RD'), contains('Blocked'));
      }
      if (id == 'ads') {
        expect(evaluateLab(id, g, '50\n100'), contains('nonzero'));
      }
    }
  });

  test('Every academy has a valid check and an available free resource', () {
    final data =
        jsonDecode(File('assets/catalog.json').readAsStringSync()) as Entry;
    final catalog = AcademyCatalog(data);
    expect(catalog.lessons.map((x) => x['id']).toSet(), hasLength(15));
    for (final lesson in catalog.lessons) {
      expect(
        lesson['answer'],
        inInclusiveRange(0, (lesson['choices'] as List).length - 1),
      );
      expect(catalog.resources(lesson), isNotEmpty);
    }
  });
  test(
    'Marketing, competitions, help and every resource link are complete',
    () {
      final data =
          jsonDecode(File('assets/catalog.json').readAsStringSync()) as Entry;
      final catalog = AcademyCatalog(data);
      expect(catalog.marketing.map((x) => x['id']).toSet(), hasLength(15));
      for (final topic in catalog.marketing) {
        for (final field in [
          'name',
          'title',
          'body',
          'question',
          'why',
          'task',
          'outcome',
        ]) {
          expect(topic[field], isNotEmpty, reason: '${topic['id']} $field');
        }
        expect(
          topic['answer'],
          inInclusiveRange(0, (topic['choices'] as List).length - 1),
        );
        expect(catalog.resources(topic), isNotEmpty, reason: topic['id']);
      }
      // No item may point at a resource that does not exist.
      final ids = {for (final t in data['tools'] as List) t['id']};
      for (final item in [
        ...catalog.lessons,
        ...catalog.events,
        ...catalog.marketing,
      ]) {
        for (final id in item['tools'] as List) {
          expect(ids, contains(id), reason: '${item['id']} -> $id');
        }
      }
      // Every resource opens either a lab in this app or an https page.
      for (final tool in catalog.tools.values) {
        if (tool['lab'] case final String lab) {
          expect(Lab.values.map((l) => l.name), contains(lab));
        } else {
          expect(Uri.parse(tool['url']).scheme, 'https', reason: tool['id']);
        }
        expect(tool['detail'], isNotEmpty, reason: tool['id']);
      }
      // Every lab can be reached from a resource as well as the Practice tab.
      expect(
        catalog.tools.values.map((t) => t['lab']).whereType<String>().toSet(),
        Lab.values.map((l) => l.name).toSet(),
      );
      expect(catalog.competitions.map((c) => c['section']).toSet(), {
        'hackathons',
        'marketing',
        'race',
      });
      for (final c in catalog.competitions) {
        expect(Uri.parse(c['url']).host, 'weybig.com');
        expect(c['facts'], isNotEmpty);
      }
      final help = catalog.help.map((h) => h['id']).toList();
      expect(help.toSet(), hasLength(help.length));
      expect(
        help,
        containsAll([
          'labs',
          'resources',
          'resource-empty',
          'errors',
          'agents',
          'contact',
        ]),
      );
    },
  );
  test('Removing a provider preserves the event and its independent tools', () {
    final data =
        jsonDecode(File('assets/catalog.json').readAsStringSync()) as Entry;
    final node = (data['tools'] as List).singleWhere(
      (t) => t['id'] == 'tool-automation',
    );
    (data['providers'] as List).removeWhere((p) => p['id'] == node['provider']);
    final catalog = AcademyCatalog(data);
    expect(
      catalog.events.map((e) => e['topic']).toSet(),
      catalog.lessons.map((e) => e['id']).toSet(),
    );
    final event = catalog.events.singleWhere((e) => e['topic'] == 'automation');
    expect(catalog.resources(event).map((t) => t['id']), ['weybig-alerts']);
    expect(
      catalog.resources(
        catalog.lessons.singleWhere((l) => l['id'] == 'automation'),
      ),
      isEmpty,
    );
    event['enabled'] = false;
    expect(
      AcademyCatalog(data).events.any((e) => e['id'] == event['id']),
      isFalse,
    );
  });
}
