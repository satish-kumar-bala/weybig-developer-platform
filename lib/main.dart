import 'design.dart';
import 'dart:convert';
import 'catalog.dart';
import 'account.dart';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() => runApp(const PilotApp());

class PilotApp extends StatelessWidget {
  const PilotApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'Weybig Developer',
    theme: ThemeData(
      colorSchemeSeed: const Color(0xff006b5d),
      useMaterial3: true,
      scaffoldBackgroundColor: paper,
      appBarTheme: const AppBarTheme(
        backgroundColor: paper,
        foregroundColor: ink,
        centerTitle: false,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
      ),
      navigationBarTheme: const NavigationBarThemeData(
        backgroundColor: Colors.white,
        indicatorColor: lime,
        labelTextStyle: WidgetStatePropertyAll(TextStyle(fontSize: 11)),
      ),
    ),
    home: const Studio(),
  );
}

/// Hands-on labs: small experiments that run inside the app, offline.
/// The enum names are the exercise IDs used by the control API and CLI.
enum Lab {
  retrieval(
    'Find the right note',
    'AI agents',
    'An AI agent searches three farm notes before it answers. Choose a search '
        'word that finds only the note about watering (note A).',
    'moisture',
    'Search word',
    'Notes the agent can search\nA · Check soil moisture before irrigating.\n'
        'B · Record air temperature at noon.\nC · Log daily water use.',
    'How an agent\'s search step picks its sources, and why a precise search '
        'word matters before the agent answers.',
  ),
  automation(
    'Set a temperature alert',
    'Automation',
    'A greenhouse sends an alert when it gets too warm. Choose the temperature '
        'that alerts for both warm readings and stays quiet for both normal ones.',
    '30',
    'Alert at or above (°C)',
    'Sample readings\nNormal: 22 °C and 26 °C\nWarm: 29 °C and 34 °C',
    'How an automation rule (a threshold) decides when to act, and how to test '
        'the rule against readings whose right answer you already know.',
  ),
  ads(
    'Pick the winning ad',
    'Marketing',
    'Three ads ran for a week. Choose the ad to keep spending on: the one that '
        'turns the biggest share of views into clicks.',
    'C',
    'Ad to keep (A, B or C)',
    'Results after one week\nAd A: 2,000 views, 40 clicks\n'
        'Ad B: 500 views, 15 clicks\nAd C: 4,000 views, 60 clicks',
    'Why marketers compare rates (clicks per view), not totals, before '
        'deciding where the budget goes.',
  );

  const Lab(
    this.title,
    this.track,
    this.brief,
    this.starter,
    this.field,
    this.data,
    this.learn,
  );
  final String title, track, brief, starter, field, data, learn;

  ({String log, bool passed}) run(String input) {
    if (this == ads) {
      const results = {'A': (2000, 40), 'B': (500, 15), 'C': (4000, 60)};
      final pick = input.trim().toUpperCase();
      if (!results.containsKey(pick)) {
        return (log: 'Enter A, B or C.', passed: false);
      }
      final rows = results.entries.map(
        (e) =>
            'Ad ${e.key}  ·  ${(100 * e.value.$2 / e.value.$1).toStringAsFixed(1)}% of views clicked'
            '${e.key == pick ? '  ·  your choice' : ''}',
      );
      return (
        log: [
          ...rows,
          pick == 'B'
              ? 'Ad B turns the biggest share of views into clicks.'
              : 'Compare the share of views clicked, not the total clicks.',
        ].join('\n'),
        passed: pick == 'B',
      );
    }
    if (this == retrieval) {
      const notes = [
        'A · Check soil moisture before irrigating.',
        'B · Record air temperature at noon.',
        'C · Log daily water use.',
      ];
      final term = input.toLowerCase().trim();
      final hits = notes
          .where(
            (n) =>
                term.isNotEmpty && n.substring(4).toLowerCase().contains(term),
          )
          .toList();
      return (
        log: hits.isEmpty ? 'No documents retrieved.' : hits.join('\n'),
        passed: hits.length == 1 && hits.first == notes.first,
      );
    }
    final threshold = double.tryParse(input.trim());
    if (threshold == null || !threshold.isFinite) {
      return (log: 'Enter a numeric temperature.', passed: false);
    }
    const readings = {22: false, 26: false, 29: true, 34: true};
    final rows = readings.entries.map(
      (e) =>
          '${e.key} °C  ·  ${e.key >= threshold ? "Alert" : "Quiet"}  ·  ${(e.key >= threshold) == e.value ? "Pass" : "Check"}',
    );
    return (
      log: rows.join('\n'),
      passed: readings.entries.every((e) => (e.key >= threshold) == e.value),
    );
  }
}

class Studio extends StatefulWidget {
  const Studio({super.key});
  @override
  State<Studio> createState() => _StudioState();
}

class _StudioState extends State<Studio> with WidgetsBindingObserver {
  int tab = 0;
  bool marketing = false;
  String get activeSection => switch (sections[tab]) {
    'learn' => marketing ? 'marketing' : 'basics',
    'labs' => marketing ? 'marketingLabs' : 'technicalLabs',
    'challenges' => marketing ? 'campaigns' : 'hackathons',
    final other => other,
  };
  Future<(SharedPreferences, AcademyCatalog)> load() async {
    final loaded = (await SharedPreferences.getInstance(), await loadCatalog());
    sync(loaded.$1);
    return loaded;
  }

  late var ready = load();

  /// Agents' changes arrive when the app opens or comes back to the front.
  Future<void> sync(SharedPreferences prefs) async {
    try {
      final done = await syncWork(prefs);
      if (mounted && done.isNotEmpty && done != 'Up to date.') {
        ScaffoldMessenger.maybeOf(
          context,
        )?.showSnackBar(SnackBar(content: Text(done)));
      }
    } catch (_) {
      /* Offline: the work stays on the phone; the next open tries again. */
    }
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      ready.then((loaded) => sync(loaded.$1));
    }
  }

  @override
  Widget build(BuildContext context) => FutureBuilder(
    future: ready,
    builder: (context, snapshot) {
      if (snapshot.hasError) {
        return Scaffold(
          body: Center(
            child: FilledButton(
              onPressed: () => setState(() => ready = load()),
              child: const Text('Retry opening notebook'),
            ),
          ),
        );
      }
      final data = snapshot.data;
      if (data == null) {
        return const Scaffold(body: Center(child: CircularProgressIndicator()));
      }
      return Scaffold(
        body: CatalogPage(
          key: ValueKey(activeSection),
          catalog: data.$2,
          prefs: data.$1,
          section: activeSection,
          onGroup: tab < 3
              ? (value) => setState(() => marketing = value)
              : null,
          root: true,
        ),
        bottomNavigationBar: NavigationBar(
          selectedIndex: tab,
          onDestinationSelected: (v) => setState(() => tab = v),
          destinations: const [
            NavigationDestination(
              key: ValueKey('pick-basics'),
              icon: Icon(Icons.school_outlined),
              label: 'Learn',
            ),
            NavigationDestination(
              key: ValueKey('pick-labs'),
              icon: Icon(Icons.science_outlined),
              label: 'Labs',
            ),
            NavigationDestination(
              key: ValueKey('pick-challenges'),
              icon: Icon(Icons.lightbulb_outline),
              label: 'Challenges',
            ),
            NavigationDestination(
              key: ValueKey('pick-competitions'),
              icon: Icon(Icons.emoji_events_outlined),
              label: 'Competitions',
            ),
            NavigationDestination(
              key: ValueKey('pick-help'),
              icon: Icon(Icons.help_outline),
              label: 'Help',
            ),
          ],
        ),
      );
    },
  );
}

class Experiment extends StatefulWidget {
  const Experiment({super.key, required this.lab, required this.store});
  final Lab lab;
  final SharedPreferences store;
  @override
  State<Experiment> createState() => _ExperimentState();
}

class _ExperimentState extends State<Experiment> {
  late final TextEditingController input, hypothesis, findings;
  ({String log, bool passed})? result;
  bool saving = false;
  @override
  void initState() {
    super.initState();
    final saved =
        jsonDecode(widget.store.getString(widget.lab.name) ?? '{}') as Map;
    input = TextEditingController(text: saved['input'] ?? widget.lab.starter);
    hypothesis = TextEditingController(text: saved['hypothesis']);
    findings = TextEditingController(text: saved['findings']);
    if (saved.isNotEmpty && (saved['ran'] ?? true)) {
      result = widget.lab.run(input.text);
    }
  }

  @override
  void dispose() {
    input.dispose();
    hypothesis.dispose();
    findings.dispose();
    super.dispose();
  }

  Future<void> save() async {
    setState(() => saving = true);
    var message = 'Experiment saved on this phone.';
    try {
      final ok = await widget.store.setString(
        widget.lab.name,
        jsonEncode({
          'input': input.text,
          'hypothesis': hypothesis.text,
          'findings': findings.text,
          'output': result?.log,
          'passed': result?.passed,
        }),
      );
      if (!ok) message = 'Could not save. Please retry.';
    } catch (_) {
      message = 'Could not save. Please retry.';
    }
    if (!mounted) return;
    setState(() => saving = false);
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    final lab = widget.lab;
    return Scaffold(
      appBar: AppBar(
        leading: const BackButton(key: ValueKey('back')),
        title: Text(lab.track),
      ),
      body: SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              PageBanner(lab.title, lab.track, Icons.science_outlined),
              const SizedBox(height: 12),
              if (widget.store.getBool('paused.${lab.name}') == true)
                const Text('Experiment paused. Resume to continue.')
              else ...[
                const SizedBox(height: 12),
                Text(
                  '1. Your task',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                Text(lab.brief),
                const SizedBox(height: 12),
                Text(lab.data),
                const SizedBox(height: 8),
                Text(
                  'What you learn: ${lab.learn}',
                  style: const TextStyle(fontStyle: FontStyle.italic),
                ),
                const SizedBox(height: 16),
                Text(
                  '2. How this lab works',
                  key: const ValueKey('lab-howto'),
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                Text(switch (lab) {
                  Lab.retrieval =>
                    'Predict which note contains the word “moisture”. Leave that word in the search box for your first run. Then try “air” and compare the note you find.',
                  Lab.automation =>
                    'Predict which temperatures will trigger an alert at 30 °C. Try the starting value first, then change it to 29 and compare.',
                  Lab.ads =>
                    'Predict which ad gets the most clicks per 100 views. Try C first. Divide clicks by views and multiply by 100, then try the ad with the highest rate.',
                }),
                const Text(
                  'Write your prediction if you like, then tap Run experiment.',
                ),
                const SizedBox(height: 16),
                TextField(
                  key: const ValueKey('hypothesis'),
                  controller: hypothesis,
                  maxLines: 4,
                  minLines: 1,
                  decoration: const InputDecoration(
                    labelText: 'What do you expect?',
                  ),
                ),
                const SizedBox(height: 20),
                TextField(
                  key: const ValueKey('input'),
                  controller: input,
                  decoration: InputDecoration(labelText: lab.field),
                  onChanged: (_) => setState(() => result = null),
                ),
                const SizedBox(height: 16),
                FilledButton(
                  key: const ValueKey('run'),
                  onPressed: () => setState(() => result = lab.run(input.text)),
                  child: const Text('Run experiment'),
                ),
                if (result case final r?) ...[
                  const SizedBox(height: 16),
                  Text(
                    r.passed
                        ? 'Acceptance check passed'
                        : 'Not passed yet: change the setting and run again',
                    key: const ValueKey('verdict'),
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  SelectableText(r.log, key: const ValueKey('output')),
                  const SizedBox(height: 12),
                  Text(
                    '3. Explain what happened',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  Text(
                    r.passed
                        ? 'Write what worked and why. Tap Save to notebook to keep the result.'
                        : 'Compare this result with your prediction. Change the input above and run again.',
                  ),

                  const SizedBox(height: 20),
                  TextField(
                    key: const ValueKey('findings'),
                    controller: findings,
                    minLines: 2,
                    maxLines: 5,
                    decoration: const InputDecoration(
                      labelText: 'Findings and limitations',
                    ),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton(
                    key: const ValueKey('save'),
                    onPressed: saving ? null : save,
                    child: const Text('Save to notebook'),
                  ),
                ],
              ],
              WorkControls(
                prefs: widget.store,
                id: lab.name,
                title: lab.title,
                checkpoint: () async {
                  if (!await widget.store.setString(
                    lab.name,
                    jsonEncode({
                      'input': input.text,
                      'hypothesis': hypothesis.text,
                      'findings': findings.text,
                      'ran': result != null,
                    }),
                  )) {
                    throw StateError('save');
                  }
                },
                clear: () async {
                  if (!await widget.store.remove(lab.name)) {
                    throw StateError('delete');
                  }
                  input.text = lab.starter;
                  hypothesis.clear();
                  findings.clear();
                  result = null;
                },
                refresh: () => setState(() {}),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
