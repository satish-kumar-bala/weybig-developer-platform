import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:weybig_developer/catalog.dart';
import 'package:weybig_developer/main.dart';

void main() {
  test('Every academy has a valid check and an available free resource', () {
    final data =
        jsonDecode(File('assets/catalog.json').readAsStringSync()) as Entry;
    final catalog = AcademyCatalog(data);
    expect(catalog.lessons.map((x) => x['id']).toSet(), hasLength(14));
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
      expect(catalog.marketing.map((x) => x['id']).toSet(), hasLength(11));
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
