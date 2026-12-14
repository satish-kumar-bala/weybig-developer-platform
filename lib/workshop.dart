// weybig:lesson-topics: the lab calculators. Business words here are lesson topics, not our business.
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'design.dart';
import 'package:url_launcher/url_launcher.dart';
import 'catalog.dart';

String evaluateLab(String id, Entry guide, String raw) {
  final values = raw.trim().split('\n').map((s) => s.trim()).toList();
  final labels = List<String>.from(guide['fields']);
  if (values.length != labels.length || values.any((s) => s.isEmpty)) {
    return 'Enter one line per field, in order. Expected ${labels.length} lines.';
  }
  if (id == 'integration') {
    const events = {
      'E1': {'title': 'Robotics', 'room': 'Room 4'},
      'E2': {'title': 'Design', 'room': 'Studio 2'},
    };
    final event = events[values.first.toUpperCase()];
    if (event == null) {
      return '404 • Event not found. Try E1 or E2.';
    }
    final value = event[values[1].toLowerCase()];
    return value == null ? '400 • Choose title or room.' : '200 • $value';
  }
  if (id == 'positioning') {
    return 'For ${values[0]}, ${values[2]} makes it possible to ${values[3]} instead of relying on ${values[1]}.\n\nCheck whether a customer could verify the benefit.';
  }
  if (id == 'gtm' || id == 'pmf') {
    final counts = values
        .skip(id == 'gtm' ? 1 : 0)
        .map((v) => int.tryParse(v) ?? -1)
        .toList();
    if (counts.any((v) => v < 0 || v > 1000000000)) {
      return 'Use whole counts from 0 to 1 billion.';
    }
    final a = counts[0], b = counts[1], c = counts[2];
    if (a == 0 || b > a || c == 0 || (id == 'pmf' && counts[3] > c)) {
      return 'Use positive group sizes or targets. A result cannot exceed the starting count.';
    }
    if (id == 'gtm') {
      return '${values.first} • ${(100 * b / a).toStringAsFixed(1)}% saved an event. $b saves against $c. ${b >= c ? "Target reached." : "${c - b} more saves needed."}';
    }
    final x = b / a, y = counts[3] / c;
    return 'Week two • A ${(100 * x).toStringAsFixed(1)}% · B ${(100 * y).toStringAsFixed(1)}%\n${x == y
        ? "Same repeat rate."
        : x > y
        ? "A has higher repeat use."
        : "B has higher repeat use."} Ask why people returned before drawing conclusions about fit.';
  }
  if (id == 'pricing') {
    final n = values.map((v) => double.tryParse(v) ?? double.nan).toList();
    if (n.any((v) => !v.isFinite || v < 0 || v > 1000000) ||
        n[2] != n[2].round()) {
      return 'Use non-negative amounts up to one million and whole orders.';
    }
    final margin = n[0] - n[1], fixed = n[3];
    final result = margin * n[2] - fixed;
    final threshold = margin > 0
        ? 'Orders to cover costs: ${(fixed / margin - 1e-9).ceil()}'
        : fixed == 0 && margin == 0
        ? 'Every order breaks even.'
        : 'Sales cannot cover costs at this price.';
    return 'Revenue ₹${(n[0] * n[2]).toStringAsFixed(2)} · Monthly result ₹${result.toStringAsFixed(2)}\n$threshold';
  }
  if (id == 'robotics') {
    int x = 0, y = 0;
    final trail = ['(1,1)'];
    for (final move in values.first.toUpperCase().split('')) {
      switch (move) {
        case 'R':
          x++;
        case 'L':
          x--;
        case 'D':
          y++;
        case 'U':
          y--;
        default:
          return 'Use only R, L, D and U without spaces.';
      }
      if (x < 0 || x > 2 || y < 0 || y > 2) {
        return 'Outside the grid after ${trail.length} moves. Try a different route.';
      }
      if (x == 1 && y == 1) {
        return 'Blocked centre at move ${trail.length}. Go around the edge.';
      }
      trail.add('(${x + 1},${y + 1})');
    }
    return '${trail.join(" → ")}\n${x == 2 && y == 2 ? "Destination reached" : "Keep going to (3,3)"}';
  }
  if (!const {
    'practice',
    'aviation',
    'space',
    'energy',
    'agriculture',
    'electronics',
    'blockchain',
    'vision',
    'science',
    'ads',
    'analytics',
    'referrals',
  }.contains(id)) {
    final result = [
      for (final (i, v) in values.indexed) '${labels[i]} — $v',
    ].join('\n');
    final v = values;
    final feedback = switch (id) {
      'agents' =>
        v[0].toLowerCase().contains('dawn') &&
                v[1].toLowerCase().contains('soil')
            ? 'Both note keywords found. Check that you cited A and B and left the unknown volume unanswered.'
            : 'Compare your answers with dawn in A and soil in B.',
      'software' =>
        double.tryParse(v[1]) == 90
            ? 'Expected charge matches 100 × 0.90. The current charge is 10 too high.'
            : 'For the given test, subtract 10% of 100. Enter the charge as a number.',
      'security' =>
        v[0].toLowerCase() == v[1].toLowerCase()
            ? 'Both roles have identical permissions. Review visitor access.'
            : 'The rules differ. Check that visitors cannot open the private draft.',
      'business' =>
        v.last.endsWith('?')
            ? 'Ask this question without suggesting an answer.'
            : 'Turn the last line into an interview question.',
      'social' =>
        '${v.take(7).map((s) => s.toLowerCase()).toSet().length} distinct posts across 7 days. Compare your metric after the last post.',
      'content' =>
        '30-second storyboard • ${v.take(3).join(" → ")}. Time each scene aloud.',
      'seo' =>
        'Title length: ${v[1].length} characters. Search phrase in title: ${v[1].toLowerCase().contains(v.first.toLowerCase()) ? "yes" : "no"}.',
      'email' =>
        '${v.skip(1).where((s) => RegExp(r"\b(stop|unsubscribe|opt out)\b", caseSensitive: false).hasMatch(s)).length} of 2 messages contain common opt-out wording. Nothing was sent.',
      'crm' =>
        '${v.where((s) => RegExp(r"mon|tue|wed|thu|fri|sat|sun|\d", caseSensitive: false).hasMatch(s)).length} of 3 rows include a possible day or date. Check each next action.',
      'landing' =>
        v[1].toLowerCase() == v[2].toLowerCase()
            ? 'The questions are identical. Replace one.'
            : 'Form preview\n${v.first}\n${v[1]}  ______\n${v[2]}  ______\n[ ${v.last} ]',
      'research' =>
        '${v.skip(1).take(3).map((s) => s.toLowerCase()).toSet().length} distinct offers. Does your gap apply to all three?',
      'offline' =>
        v.last.startsWith('https://') &&
                Uri.tryParse(v.last)?.host.isNotEmpty == true
            ? 'QR destination host: ${Uri.parse(v.last).host}. Test the page before printing.'
            : 'Use a full https link for your QR destination.',
      _ => 'Check that each line adds new information.',
    };
    return '$result\n\nDraft preview • Self-review\n$feedback';
  }
  final n = values.map((s) => double.tryParse(s) ?? double.nan).toList();
  if (n.any((v) => !v.isFinite || v < 0 || v > 1e9)) {
    return 'Use positive numbers or zero, without units.';
  }
  if (const {
        'aviation',
        'space',
        'vision',
        'ads',
        'analytics',
        'referrals',
      }.contains(id) &&
      n.any((v) => v != v.round())) {
    return 'Use whole counts.';
  }
  final a = n[0], b = n[1], c = n.length > 2 ? n[2] : 0;
  switch (id) {
    case 'practice':
      return n
          .map(
            (t) =>
                '$t °C → alerts at ${[22, 26, 29, 34].where((v) => v >= t).join(", ")} °C. ${t > 26 && t <= 29 ? "Both warm readings only." : "Adjust the threshold."}',
          )
          .join('\n');
    case 'aviation':
      return c > a || c > b || a + b - c > 100
          ? 'Check the overlap and total field size.'
          : 'Coverage ${a + b - c}% · missed ${100 - a - b + c} cells';
    case 'space':
      return a > 100 || b > 100
          ? 'Use counts up to 100.'
          : 'Water cover changed by ${b - a} percentage points.';
    case 'energy':
      return b > 24 || c > 24
          ? 'Hours must be 0–24.'
          : 'Before ${a * b} kWh · after ${a * c} kWh · saved ${(a * (b - c)).toStringAsFixed(2)} kWh/day';
    case 'agriculture':
      return b == 0
          ? 'Area must exceed zero.'
          : 'Yield ${(a / b).toStringAsFixed(2)} tonnes per hectare';
    case 'electronics':
      return a < 1
          ? 'Start at minute 1.'
          : 'Age ${a - 1} min · ${a - 1 > b ? "Stale" : "Fresh"}';
    case 'blockchain':
      return b + c > a
          ? 'Rejected. Amount and fee exceed your balance.'
          : 'Simulated balance after transfer: ${a - b - c} tokens.';
    case 'vision':
      return a > 20 || b > 20
          ? 'Use counts up to 20.'
          : 'Accuracy ${a * 5}% → ${b * 5}%';
    case 'science':
      return 'Mean ${(a + b) / 2} s · range ${(a - b).abs()} s';
    case 'analytics':
      final top = n.reduce((v, w) => v > w ? v : w);
      return 'Total ${a + b + c} sessions. Largest: ${[for (final (i, v) in n.indexed)
        if (v == top) labels[i]].join(", ")} ($top).';
    default:
      return a == 0 || b > a
          ? 'Use a nonzero total and a second count no larger than the first.'
          : '${id == "ads" ? "Click" : "Registration"} rate: ${(100 * b / a).toStringAsFixed(2)}%';
  }
}

/// Draw the same coordinates returned by the route check.
class RouteBoard extends StatelessWidget {
  const RouteBoard(this.report, {super.key});
  final String report;
  @override
  Widget build(BuildContext context) {
    final path = RegExp(
      r'\([1-3],[1-3]\)',
    ).allMatches(report).map((m) => m.group(0)).toList();
    return Column(
      children: [
        for (int y = 1; y <= 3; y++)
          Row(
            children: [
              for (int x = 1; x <= 3; x++)
                Expanded(
                  child: Builder(
                    builder: (_) {
                      final step = path.indexOf('($x,$y)');
                      final blocked = x == 2 && y == 2;
                      final label = blocked
                          ? 'Blocked'
                          : x == 1 && y == 1
                          ? 'Start'
                          : x == 3 && y == 3
                          ? 'Goal'
                          : step > 0
                          ? 'Move $step'
                          : '';
                      return Container(
                        margin: const EdgeInsets.all(2),
                        padding: const EdgeInsets.symmetric(
                          vertical: 10,
                          horizontal: 2,
                        ),
                        decoration: BoxDecoration(
                          color: blocked
                              ? purple
                              : step >= 0
                              ? lime
                              : Colors.white,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          label,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            color: blocked ? Colors.white : ink,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      );
                    },
                  ),
                ),
            ],
          ),
      ],
    );
  }
}

class Workshop extends StatefulWidget {
  const Workshop({
    super.key,
    required this.item,
    required this.prefs,
    required this.tools,
    this.fromList = false,
  });
  final Entry item;
  final bool fromList;
  final SharedPreferences prefs;
  final List<Entry> tools;
  @override
  WorkshopState createState() => WorkshopState();
}

class WorkshopState extends State<Workshop> {
  late final Entry guide = widget.item['labGuide'];
  late final String id =
      widget.item['topic'] == 'automation' || widget.item['id'] == 'automation'
      ? 'practice'
      : widget.item['topic'] ?? widget.item['id'];
  late final String storage = 'workshop.$id';
  late final input = TextEditingController(
    text: widget.prefs.getString(storage) ?? '',
  );
  String output = '', notice = '';
  final runAnchor = GlobalKey();
  final resultAnchor = GlobalKey();

  void reveal(GlobalKey anchor, double alignment) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final target = anchor.currentContext;
      if (mounted && target != null) {
        Scrollable.ensureVisible(
          target,
          alignment: alignment,
          duration: const Duration(milliseconds: 240),
          curve: Curves.easeOut,
        );
      }
    });
  }

  bool get paused => widget.prefs.getBool('paused.$storage') == true;
  String get exampleResult =>
      evaluateLab(id, guide, guide['example'].join('\n'));
  Entry snapshot() => {
    'screen': 'lab',
    'fromList': widget.fromList,
    'id': id,
    'guide': guide,
    'sampleResult': exampleResult,
    'input': input.text,
    'output': output,
    'message': notice,
    'paused': paused,
    'tools': widget.tools,
  };
  @override
  void dispose() {
    input.dispose();
    super.dispose();
  }

  Future<void> save() async {
    if (!await widget.prefs.setString(storage, input.text)) {
      throw StateError('save');
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context).textTheme;
    return Scaffold(
      appBar: AppBar(
        leading: const BackButton(key: ValueKey('back')),
        title: const Text('Hands-on lab'),
      ),
      body: SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              PageBanner(
                guide['title'],
                'Free on this phone • No account needed',
                Icons.science_outlined,
              ),
              if (!paused) ...[
                const SizedBox(height: 14),
                Text(guide['task'], style: theme.bodyLarge),
                const SizedBox(height: 14),
                Text('1. Understand the sample', style: theme.titleMedium),
                Text(guide['explanation']),
                if (id == 'robotics') ...[
                  const SizedBox(height: 8),
                  const Text('Sample route • RRDD'),
                  RouteBoard(exampleResult),
                ],
                const SizedBox(height: 12),
                for (final (i, label) in (guide['fields'] as List).indexed)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Text('$label  ·  ${guide["example"][i]}'),
                  ),
                const SizedBox(height: 8),
                Text('2. Try it yourself', style: theme.titleMedium),
                Text(
                  input.text.isEmpty
                      ? 'Tap Load sample to fill the box. Then tap Run lab.'
                      : 'Edit one line at a time, then tap Run lab. Load sample replaces the text in this box.',
                ),
                OutlinedButton(
                  key: const ValueKey('pick-sample'),
                  onPressed: () => setState(() {
                    input.text = guide['example'].join('\n');
                    FocusScope.of(context).unfocus();
                    reveal(runAnchor, 0.68);
                    output = '';
                    notice = '';
                  }),
                  child: const Text('Load sample'),
                ),
                const SizedBox(height: 12),
                Text(
                  guide['fields'].length == 1
                      ? 'Use one line.'
                      : 'Keep one value per line in the same order as the sample.',
                ),
                const SizedBox(height: 16),
                TextField(
                  key: const ValueKey('input'),
                  controller: input,
                  minLines: 2,
                  maxLines: 10,
                  onChanged: (_) => setState(() {
                    output = '';
                    notice = '';
                  }),
                  decoration: const InputDecoration(labelText: 'Your inputs'),
                ),
                const SizedBox(height: 12),
                SizedBox(key: runAnchor),
                FilledButton(
                  key: const ValueKey('pick-calculate'),
                  onPressed: () => setState(() {
                    FocusScope.of(context).unfocus();
                    output = evaluateLab(id, guide, input.text);
                    reveal(resultAnchor, 0.18);
                    notice = '';
                  }),
                  child: const Text('Run lab'),
                ),
                if (output.isNotEmpty) ...[
                  const SizedBox(height: 14),
                  Text(
                    '3. Read your result',
                    key: resultAnchor,
                    style: theme.titleMedium,
                  ),
                  if (id == 'robotics' && output.startsWith('(1,1)'))
                    RouteBoard(output),
                  SelectableText(output),
                  ExpansionTile(
                    key: const ValueKey('pick-expected'),
                    title: const Text('What should the sample produce?'),
                    children: [
                      Padding(
                        padding: const EdgeInsets.all(12),
                        child: Text(exampleResult),
                      ),
                    ],
                  ),
                  Text('4. Change one thing', style: theme.titleMedium),
                  Text(guide['tryNext']),
                  const SizedBox(height: 12),
                  const Text(
                    'Run again to compare. Save the inputs you want to keep on this phone.',
                  ),

                  FilledButton.tonal(
                    key: const ValueKey('pick-keep'),
                    onPressed: input.text.trim().isEmpty
                        ? null
                        : () async {
                            try {
                              await save();
                              if (mounted) {
                                setState(
                                  () => notice =
                                      'Saved on this phone. Reopen and run again to reproduce the result.',
                                );
                              }
                            } catch (_) {
                              if (mounted) {
                                setState(
                                  () => notice = 'Save failed. Try again.',
                                );
                              }
                            }
                          },
                    child: const Text('Save lab inputs'),
                  ),
                  Text(notice),
                ],
                const SizedBox(height: 12),
                Text('Where to go next', style: theme.titleMedium),
                Text(
                  widget.fromList
                      ? 'Tap Back to pick another lab. Choose this topic in Challenges when you are ready for a project.'
                      : widget.item['brief'] != null
                      ? 'Tap Back to return to your project. Record your observations in the draft. Saving lab inputs alone does not submit an entry.'
                      : widget.item['workedExample'] != null
                      ? 'Tap Back to return to the lesson. Find the campaign project in Challenges under Marketing.'
                      : 'Tap Back to return to the beginner question. A correct answer finishes the lesson.',
                ),
                if (widget.tools.isNotEmpty) ...[
                  const SizedBox(height: 16),
                  Text(
                    'Optional tools for further practice',
                    style: theme.titleMedium,
                  ),
                  const Text(
                    'Opens an external site. Some tools need a computer or a free account. Check the free limits before you sign up.',
                  ),
                  for (final tool in widget.tools)
                    Card(
                      child: ListTile(
                        key: ValueKey('pick-${tool["id"]}'),
                        title: Text(tool['name']),
                        subtitle: Text(tool['detail']),
                        trailing: const Icon(Icons.open_in_new),
                        onTap: () async {
                          try {
                            if (await launchUrl(
                              Uri.parse(tool['url']),
                              mode: LaunchMode.externalApplication,
                            )) {
                              return;
                            }
                          } catch (_) {}
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(
                                content: SelectableText(
                                  'Open in your browser: ${tool["url"]}',
                                ),
                              ),
                            );
                          }
                        },
                      ),
                    ),
                ],
              ],
              WorkControls(
                prefs: widget.prefs,
                id: storage,
                title: guide['title'],
                checkpoint: save,
                clear: () async {
                  if (!await widget.prefs.remove(storage)) {
                    throw StateError('delete');
                  }
                  input.clear();
                  output = '';
                  notice = '';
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
