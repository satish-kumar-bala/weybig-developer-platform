import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:weybig_developer/account.dart';

void main() {
  test(
    'agent changes are saved like taps, and paused work is protected',
    () async {
      SharedPreferences.setMockInitialValues({
        'paused.hackathons.agents': true,
      });
      final prefs = await SharedPreferences.getInstance();
      expect(
        await applyChange(prefs, {
          'type': 'complete',
          'section': 'basics',
          'id': 'automation',
          'choice': 1,
        }),
        isTrue,
      );
      expect(
        await applyChange(prefs, {
          'type': 'draft',
          'section': 'hackathons',
          'id': 'robotics',
          'text': 'Evidence',
        }),
        isTrue,
      );
      expect(
        await applyChange(prefs, {
          'type': 'draft',
          'section': 'hackathons',
          'id': 'agents',
          'text': 'x',
        }),
        isFalse,
      );
      expect(prefs.getBool('basics.automation'), isTrue);
      expect(prefs.getInt('choice.basics.automation'), 1);
      expect(prefs.getString('hackathons.robotics'), 'Evidence');
      expect(prefs.getString('hackathons.agents'), isNull);

      final work = phoneWork(prefs);
      expect(work['basics'], {
        'automation': {'completed': true, 'choice': 1},
      });
      expect(work['hackathons'], {
        'robotics': {'draft': 'Evidence'},
        'agents': {'paused': true},
      });

      await applyChange(prefs, {
        'type': 'resume',
        'section': 'hackathons',
        'id': 'agents',
      });
      await applyChange(prefs, {
        'type': 'delete',
        'section': 'basics',
        'id': 'automation',
      });
      expect(prefs.getBool('paused.hackathons.agents'), isNull);
      expect(phoneWork(prefs)['basics'], isEmpty);
    },
  );
}
