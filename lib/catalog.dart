import 'design.dart';
import 'dart:convert';
import 'workshop.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';
import 'main.dart';
import 'account.dart';
import 'competition_round.dart';

typedef Entry = Map<String, dynamic>;

const contactEmail = 'contact@weybig.com';

/// Bottom-navigation sections, in order. Their IDs are part of the control API.
/// The active topic group is shared across Learn, Labs and Challenges.
const sections = ['learn', 'labs', 'challenges', 'competitions', 'help'];
const sectionNames = {
  'basics': 'Learn',
  'technicalLabs': 'Labs',
  'marketingLabs': 'Labs',
  'campaigns': 'Challenges',
  'competitions': 'Competitions',
  'hackathons': 'Challenges',
  'marketing': 'Learn',
  'help': 'Help',
};

class AcademyCatalog {
  factory AcademyCatalog(Entry data) {
    final activeProviders = {
      for (final p in List<Entry>.from(data['providers']))
        if (p['enabled'] == true) p['id'],
    };
    return AcademyCatalog._(
      List<Entry>.from(data['lessons']),
      List<Entry>.from(
        data['events'],
      ).where((e) => e['enabled'] == true).toList(),
      List<Entry>.from(data['marketing'] ?? const []),
      List<Entry>.from(data['competitions'] ?? const []),
      List<Entry>.from(data['help'] ?? const []),
      {
        for (final t in List<Entry>.from(data['tools']))
          if (t['enabled'] == true && activeProviders.contains(t['provider']))
            t['id'] as String: t,
      },
    );
  }
  AcademyCatalog._(
    this.lessons,
    this.events,
    this.marketing,
    this.competitions,
    this.help,
    this.tools,
  );
  final List<Entry> lessons, events, marketing, competitions, help;
  final Map<String, Entry> tools;
  Iterable<Entry> resources(Entry entry) =>
      (entry['tools'] as List).map((id) => tools[id]).whereType<Entry>();
  List<Entry> entries(String section) => switch (section) {
    'basics' || 'technicalLabs' => lessons,
    'marketingLabs' => marketing,
    'campaigns' => [
      for (final m in marketing)
        {
          ...m,
          'topic': m['id'],
          'brief': m['task'],
          'organizer': 'Weybig',
          'judging': m['guide']['review'],
        },
    ],
    'hackathons' => events,
    'marketing' => [
      for (final m in marketing)
        {...m, 'title': m['lessonTitle'] ?? m['title']},
    ],
    _ => const [],
  };
  Entry? competition(String section) {
    for (final c in competitions) {
      if (c['section'] == section) return c;
    }
    return null;
  }
}

Future<AcademyCatalog> loadCatalog() async => AcademyCatalog(
  jsonDecode(
        utf8.decode(
          (await rootBundle.load('assets/catalog.json')).buffer.asUint8List(),
        ),
      )
      as Entry,
);

class CatalogPage extends StatefulWidget {
  const CatalogPage({
    super.key,
    required this.catalog,
    required this.prefs,
    required this.section,
    this.entry,
    this.onGroup,
    this.root = false,
  });
  final AcademyCatalog catalog;
  final SharedPreferences prefs;
  final String section;
  final Entry? entry;
  final bool root;
  final ValueChanged<bool>? onGroup;
  @override
  CatalogPageState createState() => CatalogPageState();
}

class CatalogPageState extends State<CatalogPage> {
  late final TextEditingController evidence;
  int? choice;
  String message = '';
  bool writing = false;

  /// This competition as Weybig sees it now for this person: stage, rounds,
  /// finalist or not, results, appeal, certificate (14-Dec-2026).
  Map<String, dynamic>? live;
  final openHelp = <String>{};
  Entry? get entry => widget.entry;
  String get key => '${widget.section}.${entry?['id']}';

  /// Practice and marketing topics are short lessons with a check question.
  bool get quiz => widget.section == 'basics' || widget.section == 'marketing';
  bool get isMarketing => const {
    'marketing',
    'marketingLabs',
    'campaigns',
  }.contains(widget.section);
  bool get labs =>
      widget.section == 'technicalLabs' || widget.section == 'marketingLabs';
  String get stage => quiz
      ? 'learn'
      : labs
      ? 'labs'
      : const {'campaigns', 'hackathons'}.contains(widget.section)
      ? 'challenges'
      : widget.section;
  String rowKey(Entry row) => labs
      ? 'workshop.${row['id'] == 'automation' ? 'practice' : row['id']}'
      : '${widget.section}.${row["id"]}';
  String get sectionName => sectionNames[widget.section] ?? widget.section;
  String get heading => entry?['name'] ?? sectionName;
  List<Entry> get entries => widget.catalog.entries(widget.section);

  @override
  void initState() {
    super.initState();
    evidence = TextEditingController(
      text: quiz ? '' : widget.prefs.getString(key),
    );
    if (quiz && entry != null && widget.prefs.getBool(key) == true) {
      choice = entry!['answer'];
    }
    workChanged.addListener(reloadWork);
    if (widget.section == 'competitions') {
      loadRegistrations().then((_) => loadLive());
    }
  }

  Future<void> loadLive() async {
    final e = entry, key = accountKey;
    if (e == null || key == null || registration(e['id']) == null) return;
    try {
      final r = await callApi('GET', '/me/competitions/${e['id']}', key: key);
      if (mounted) setState(() => live = r);
    } catch (_) {
      /* Offline or not registered any more: the registration card says so. */
    }
  }

  Future<void> openRound(Entry c, Map r) async {
    final key = accountKey!;
    await Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => r['kind'] == 'quiz'
            ? TimedRoundPage(
                competition: c['id'],
                round: r['id'],
                accountKey: key,
              )
            : SubmissionPage(
                competition: c['id'],
                round: Map<String, dynamic>.from(r),
                accountKey: key,
              ),
      ),
    );
    await loadLive();
  }

  Future<void> sendAppeal(Entry c) async {
    final text = TextEditingController();
    final send = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: const Text('Appeal (one per team)'),
        content: TextField(
          key: const ValueKey('appeal'),
          controller: text,
          minLines: 3,
          maxLines: 6,
          maxLength: 2000,
          decoration: const InputDecoration(
            hintText: 'What should we look at again, and why?',
          ),
        ),
        actions: [
          TextButton(
            key: const ValueKey('pick-cancel'),
            onPressed: () => Navigator.pop(d, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            key: const ValueKey('pick-confirm'),
            onPressed: () => Navigator.pop(d, true),
            child: const Text('Send'),
          ),
        ],
      ),
    );
    final words = text.text;
    text.dispose();
    if (send != true || !mounted) return;
    try {
      await callApi(
        'POST',
        '/me/competitions/${c['id']}/appeal',
        body: {'text': words},
        key: accountKey,
      );
      setState(() => message = 'Your appeal is sent. The answer appears here.');
      await loadLive();
    } on ApiFailure catch (e) {
      setState(() => message = e.message);
    }
  }

  static const stageNames = {
    'coming_soon': 'Coming soon',
    'registration_open': 'Registration open',
    'round1': 'Round 1',
    'final': 'Final',
    'judging': 'Judging',
    'results': 'Results',
    'closed': 'Finished',
  };

  String when(String iso) {
    if (iso.isEmpty) return 'not set yet';
    final t = DateTime.tryParse(iso)?.toLocal();
    if (t == null) return iso;
    const m = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'May',
      'Jun',
      'Jul',
      'Aug',
      'Sep',
      'Oct',
      'Nov',
      'Dec',
    ];
    return '${t.day} ${m[t.month - 1]} ${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
  }

  /// Rounds, finalist status, results, appeal and certificate.
  List<Widget> takingPart(Entry c, TextTheme theme) {
    final l = live;
    if (l == null) return const [];
    final rounds = List<Map>.from(l['rounds'] ?? const []);
    final results = l['results'] as Map?;
    final cert = l['certificate'] as Map?;
    final appeal = l['appeal'] as Map?;
    return [
      const SizedBox(height: 18),
      Text(
        'Now: ${stageNames[l['stage']] ?? l['stage']}',
        key: const ValueKey('stage'),
        style: theme.titleMedium,
      ),
      if (l['finalist'] == true)
        const Card(
          color: lime,
          elevation: 0,
          child: ListTile(
            leading: Icon(Icons.emoji_events),
            title: Text('You are in the final'),
          ),
        )
      else if (l['finalist'] == false)
        const Padding(
          padding: EdgeInsets.only(top: 6),
          child: Text(
            'Not selected for the final this time. Thank you for taking part.',
          ),
        ),
      if ((l['rules'] as String? ?? '').isNotEmpty) ...[
        const SizedBox(height: 8),
        ExpansionTile(
          key: const ValueKey('pick-rules'),
          tilePadding: EdgeInsets.zero,
          title: const Text('Rules'),
          children: [Text(l['rules'])],
        ),
      ],
      for (final r in rounds)
        Card(
          elevation: 0,
          margin: const EdgeInsets.only(top: 10),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(r['title'], style: theme.titleMedium),
                Text(
                  [
                    r['kind'] == 'quiz'
                        ? 'Timed: ${r['minutes']} minutes, ${r['questions']} questions'
                        : 'Submit your work',
                    if (r['who'] == 'finalists') 'finalists only',
                    'opens ${when(r['opens'])}',
                    'closes ${when(r['closes'])}',
                  ].join(' · '),
                ),
                if ((r['instructions'] as String).isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 6),
                    child: Text(r['instructions']),
                  ),
                if (r['mine'] case final Map mine) ...[
                  const SizedBox(height: 6),
                  if (r['kind'] == 'quiz')
                    Text(
                      mine['score'] != null
                          ? 'Your team scored ${mine['score']} of ${mine['max']}.'
                          : mine['finished'] == true
                          ? 'Your team has finished. The score appears after the round closes.'
                          : 'Started by ${mine['started_by']}. Time ends ${when(mine['deadline'])}.',
                    )
                  else
                    Text(
                      'Sent ${when(mine['submitted'])} · receipt ${mine['receipt']}',
                    ),
                ],
                if (r['can_take_part'] != true &&
                    (r['why_not'] as String).isNotEmpty)
                  Text(
                    r['why_not'],
                    style: TextStyle(color: Colors.grey.shade700),
                  ),
                if (r['state'] == 'open' &&
                    r['can_take_part'] == true &&
                    !(r['kind'] == 'quiz' && r['mine']?['finished'] == true))
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: FilledButton(
                      key: ValueKey('pick-round-${r['id']}'),
                      onPressed: () => openRound(c, r),
                      child: Text(
                        r['kind'] == 'quiz'
                            ? (r['mine'] == null
                                  ? 'Start the round'
                                  : 'Continue')
                            : (r['mine'] == null
                                  ? 'Submit'
                                  : 'Change my submission'),
                      ),
                    ),
                  )
                else if (r['state'] == 'not_open')
                  const Text('Not open yet.')
                else if (r['state'] == 'closed')
                  const Text('Closed.'),
              ],
            ),
          ),
        ),
      if (results != null) ...[
        const SizedBox(height: 18),
        Text('Results', style: theme.titleMedium),
        for (final p in List<Map>.from(results['places'] ?? const []))
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: CircleAvatar(child: Text('${p['place']}')),
            title: Text(
              p['team'] == '' ? (p['people'] as List).join(', ') : p['team'],
            ),
            subtitle: Text(
              [
                if ((p['people'] as List).isNotEmpty)
                  (p['people'] as List).join(', '),
                if ((p['prize'] as String).isNotEmpty) p['prize'],
              ].join(' · '),
            ),
          ),
        if ((results['note'] as String? ?? '').isNotEmpty)
          Text(results['note']),
        if (appeal != null)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Text(
              'Your appeal: ${appeal['text']}'
              '${(appeal['answer'] as String).isNotEmpty ? '\nOur answer: ${appeal['answer']}' : '\nWe will answer here.'}',
            ),
          )
        else if (l['withdrawn'] != true)
          TextButton(
            key: ValueKey('pick-appeal-${c['id']}'),
            onPressed: () => sendAppeal(c),
            child: const Text('Send an appeal (one per team)'),
          ),
      ],
      if (cert != null)
        Card(
          key: const ValueKey('certificate'),
          margin: const EdgeInsets.only(top: 16),
          shape: RoundedRectangleBorder(
            side: const BorderSide(color: purple, width: 2),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              children: [
                Text('Certificate of participation', style: theme.titleMedium),
                const SizedBox(height: 8),
                Text(
                  cert['name'] == '' ? 'Participant' : cert['name'],
                  style: theme.headlineSmall,
                ),
                if ((cert['team'] as String).isNotEmpty)
                  Text('Team ${cert['team']}'),
                const SizedBox(height: 6),
                Text(
                  'took part in the ${cert['competition']}'
                  '${cert['place'] != null ? ' and placed #${cert['place']['place']}' : ''}.',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 6),
                Text(
                  '${cert['date']} · Weybig · ID ${cert['id']}',
                  style: theme.bodySmall,
                ),
              ],
            ),
          ),
        ),
    ];
  }

  void reloadWork() {
    if (!mounted) return;
    setState(() {
      final e = entry;
      if (e == null) return;
      if (!quiz) {
        evidence.text = widget.prefs.getString(key) ?? '';
        return;
      }
      choice = widget.prefs.getBool(key) == true
          ? e['answer']
          : widget.prefs.getInt('choice.$key');
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (quiz && choice == null) choice = widget.prefs.getInt('choice.$key');
  }

  @override
  void dispose() {
    workChanged.removeListener(reloadWork);
    evidence.dispose();
    super.dispose();
  }

  Entry snapshot() => {
    'screen': widget.section,
    'stage': stage,
    if (widget.onGroup != null) 'groups': ['technical', 'marketing'],
    if (const {'learn', 'labs', 'challenges'}.contains(stage))
      'group': isMarketing ? 'marketing' : 'technical',
    if (widget.root) 'sections': sections,
    if (widget.section == 'help') ...{
      'guide': widget.catalog.help,
      'open': openHelp.toList(),
    },
    if ((labs || (widget.section == 'basics' && !widget.root)) && entry == null)
      'exercises': [
        for (final lab in Lab.values)
          {
            'id': lab.name,
            'title': lab.title,
            'track': lab.track,
            'saved': widget.prefs.containsKey(lab.name),
          },
      ],
    if (widget.section == 'competitions' && entry == null)
      'competitions': [
        for (final c in widget.catalog.competitions)
          {
            'id': c['id'],
            'name': c['name'],
            'status': c['status'],
            'registered': registration(c['id']) != null,
            'registration': registration(c['id']),
          },
      ],
    if (entry != null) 'paused': widget.prefs.getBool('paused.$key') ?? false,
    'title': heading,
    'message': message,
    if (entry == null &&
        widget.section != 'help' &&
        widget.section != 'competitions')
      'items': [
        for (final e in entries)
          {
            'id': e['id'],
            'name': e['name'],
            'title': labs ? e['labGuide']['title'] : e['title'],
            if (!quiz) 'saved': widget.prefs.containsKey(rowKey(e)),
            if (quiz)
              'completed':
                  widget.prefs.getBool('${widget.section}.${e['id']}') ?? false,
          },
      ],
    if (widget.section == 'competitions' && entry != null) ...{
      'id': entry!['id'],
      'status': entry!['status'],
      'facts': entry!['facts'],
      'registered': registration(entry!['id']) != null,
      'registration': registration(entry!['id']),
      'signedIn': accountKey != null,
      if (live case final l?) ...{
        'stage': l['stage'],
        'finalist': l['finalist'],
        'rounds': [
          for (final r in l['rounds'])
            {'id': r['id'], 'state': r['state'], 'mine': r['mine']},
        ],
        'results': l['results'],
        'certificate': l['certificate'],
      },
    },
    if (entry case final e? when widget.section != 'competitions') ...{
      'id': e['id'],
      'tools': widget.catalog.resources(e).toList(),
      'guide': e['guide'],
      'labGuide': e['labGuide'],
      if (quiz) ...{
        'lesson': e['body'],
        'example': e['workedExample'] ?? e['guide']['example'],
        if (choice != null) 'feedback': e['why'],
        'question': e['question'],
        'choices': e['choices'],
        'selection': choice,
        'completed': widget.prefs.getBool(key) ?? false,
        if (e['task'] != null) 'task': e['task'],
        if (e['outcome'] != null) 'deliverable': e['outcome'],
      } else ...{
        'beginnerLesson': e['topic'],
        'organizer': e['organizer'],
        'brief': e['brief'],
        'deliverable': e['outcome'],
        'judging': e['judging'],
        'status': 'Practice',
        'draft': evidence.text,
        'savedDraft': widget.prefs.getString(key),
      },
    },
  };

  Future<void> persist(Future<bool> Function() write, String success) async {
    setState(() => writing = true);
    var status = 'Could not save on this device. Try again.';
    try {
      if (await write()) status = success;
    } catch (_) {
      /* Show retry feedback below. */
    }
    if (mounted) {
      setState(() {
        writing = false;
        message = status;
      });
    }
  }

  Future<bool> copy(String text) async {
    try {
      await Clipboard.setData(ClipboardData(text: text));
      return true;
    } catch (_) {
      return false;
    }
  }

  /// Opens an https address in the browser. If that fails the address is
  /// copied, so the learner can paste it into a browser themselves.
  Future<void> openAddress(String url) async {
    try {
      final uri = Uri.parse(url);
      if (uri.scheme == 'https' &&
          await launchUrl(uri, mode: LaunchMode.externalApplication)) {
        return;
      }
    } catch (_) {
      /* Fall back to copying the address below. */
    }
    final copied = await copy(url);
    if (mounted) {
      setState(
        () => message = copied
            ? 'Could not open $url. The address is copied: paste it into your browser.'
            : 'Could not open $url. Copy the address and paste it into your browser.',
      );
    }
  }

  Future<void> useTool(Entry tool) async {
    if (tool['lab'] case final String id) {
      await openLab(Lab.values.byName(id));
    } else {
      await openAddress(tool['url']);
    }
  }

  Future<void> copyTool(Entry tool) async {
    final copied = await copy(tool['url']);
    if (mounted) {
      setState(
        () => message = copied
            ? 'Link copied: ${tool['url']}'
            : 'Could not copy. The address is ${tool['url']}',
      );
    }
  }

  /// Opens an email to Weybig with the resource details filled in.
  Future<void> reportTool(Entry tool) async {
    final subject = 'Resource problem: ${tool['name']}';
    final body =
        'The resource "${tool['name']}" (${tool['url'] ?? tool['id']}) '
        'on the "$heading" page has a problem.\n\nWhat I saw:\n';
    final mail = Uri.parse(
      'mailto:$contactEmail?subject=${Uri.encodeComponent(subject)}'
      '&body=${Uri.encodeComponent(body)}',
    );
    var opened = false;
    try {
      opened = await launchUrl(mail);
    } catch (_) {
      /* Show the address below. */
    }
    if (mounted) {
      setState(
        () => message = opened
            ? 'Your email app opened with the details. Send the email to report the problem.'
            : 'Email $contactEmail and say that "${tool['name']}" has a problem.',
      );
    }
  }

  Future<void> openEntry(Entry row, {String? section}) async {
    await Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => CatalogPage(
          catalog: widget.catalog,
          prefs: widget.prefs,
          section: section ?? widget.section,
          entry: row,
        ),
      ),
    );
    if (mounted) setState(() {});
  }

  Future<void> openWorkshop(Entry item) async {
    await Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => Workshop(
          item: item,
          prefs: widget.prefs,
          fromList: labs,
          tools: widget.catalog
              .resources(item)
              .where((t) => t['url'] != null)
              .toList(),
        ),
      ),
    );
    if (mounted) setState(() {});
  }

  Future<void> openLab(Lab lab) async {
    await Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => Experiment(lab: lab, store: widget.prefs),
      ),
    );
    if (mounted) setState(() {});
  }

  Color get dark => isMarketing
      ? berry
      : labs
      ? const Color(0xff135979)
      : switch (widget.section) {
          'basics' => ink,
          'marketing' => berry,
          _ => purple,
        };

  IconData get sectionIcon => labs
      ? Icons.science_outlined
      : switch (widget.section) {
          'basics' => Icons.school_outlined,
          'hackathons' || 'campaigns' => Icons.lightbulb_outline,
          'competitions' => Icons.emoji_events_outlined,
          'marketing' => Icons.campaign_outlined,
          _ => Icons.help_outline,
        };

  String get sectionCaption => switch (stage) {
    'learn' =>
      'Start with an example and answer one question. No experience needed.',
    'labs' =>
      'Pick a topic, run a sample and change one thing to see what happens.',
    'challenges' =>
      'Build a project and save your draft. Enter live events in Competitions.',
    'competitions' =>
      'Choose a competition to see the details and your registration.',
    _ => 'Answers about labs, free resources, problems and contact.',
  };

  @override
  Widget build(BuildContext context) {
    final e = entry;
    final theme = Theme.of(context).textTheme;
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        leading: widget.root ? null : const BackButton(key: ValueKey('back')),
        title: Text(widget.root ? 'Weybig Developer' : sectionName),
        actions: [
          if (widget.root)
            IconButton(
              key: const ValueKey('pick-account'),
              tooltip: 'Account',
              icon: Icon(
                widget.prefs.getString('account.key') == null
                    ? Icons.account_circle_outlined
                    : Icons.account_circle,
              ),
              onPressed: () async {
                await Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (_) => AccountPage(prefs: widget.prefs),
                  ),
                );
                if (mounted) setState(() {});
              },
            ),
        ],
      ),
      body: SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (widget.section == 'help')
                ...helpPage()
              else if (widget.section == 'competitions')
                ...(e == null
                    ? competitionsPage(theme)
                    : competitionPage(e, theme))
              else if (e == null)
                ...listPage(theme)
              else
                ...detailPage(e, theme),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> openBasics() async {
    await Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => CatalogPage(
          catalog: widget.catalog,
          prefs: widget.prefs,
          section: 'basics',
        ),
      ),
    );
    if (mounted) setState(() {});
  }

  List<Widget> helpPage() => [
    PageBanner('Help', sectionCaption, Icons.help_outline, dark: purple),
    const SizedBox(height: 12),
    Card(
      color: lime,
      elevation: 0,
      child: ListTile(
        key: const ValueKey('pick-learn'),
        leading: const Icon(Icons.school_outlined),
        title: const Text('Learn the basics'),
        subtitle: const Text('15 lessons with labs and 3 extra experiments'),
        trailing: const Icon(Icons.chevron_right),
        onTap: openBasics,
      ),
    ),
    const SizedBox(height: 12),
    for (final t in widget.catalog.help)
      Card(
        color: Colors.white,
        elevation: 0,
        margin: const EdgeInsets.only(top: 7),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            ListTile(
              key: ValueKey('pick-help-${t['id']}'),
              title: Text(
                t['title'],
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              trailing: Icon(
                openHelp.contains(t['id'])
                    ? Icons.expand_less
                    : Icons.expand_more,
              ),
              onTap: () => setState(
                () => openHelp.contains(t['id'])
                    ? openHelp.remove(t['id'])
                    : openHelp.add(t['id']),
              ),
            ),
            if (openHelp.contains(t['id']))
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                child: Text(t['body'], key: ValueKey('help-${t['id']}')),
              ),
          ],
        ),
      ),
  ];

  String? get accountKey => widget.prefs.getString('account.key');

  /// A registration made on weybig.com for one competition, as last read
  /// from Weybig (the phone keeps the last answer for offline use).
  Map<String, dynamic>? registration(String id) {
    final raw = widget.prefs.getString('reg.$id');
    return raw == null ? null : Map<String, dynamic>.from(jsonDecode(raw));
  }

  bool get checked => widget.prefs.getString('reg.checkedEmail') != null;

  /// Since 13-Dec-2026 people register on weybig.com; the app finds the
  /// registration by the same verified email (leader or team member).
  Future<void> loadRegistrations() async {
    final key = accountKey;
    if (key == null) return;
    try {
      final result = await callApi('GET', '/me/registrations', key: key);
      final found = {
        for (final r in result['registrations']) r['competition'] as String: r,
      };
      for (final c in widget.catalog.competitions) {
        final r = found[c['id']];
        if (r == null) {
          await widget.prefs.remove('reg.${c['id']}');
        } else {
          await widget.prefs.setString('reg.${c['id']}', jsonEncode(r));
        }
      }
      await widget.prefs.setString('reg.checkedEmail', result['email']);
      if (mounted) setState(() {});
    } catch (_) {
      /* Offline: show what the phone remembers. */
    }
  }

  Future<void> signInToSee(Entry c) async {
    if (accountKey == null) {
      await Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => AccountPage(
            prefs: widget.prefs,
            purpose:
                'Use the email you registered with on weybig.com to see your '
                '${c['name']} registration.',
          ),
        ),
      );
      if (!mounted) return;
      if (accountKey == null) {
        setState(() => message = 'Sign in with your email to see it.');
        return;
      }
    }
    await loadRegistrations();
  }

  /// The team leader withdraws the registration; a team member leaves the
  /// team (this is also how an invitation is declined).
  Future<void> leave(Entry c, Map<String, dynamic> r) async {
    final leader = r['role'] == 'leader';
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: Text(
          leader
              ? 'Withdraw from ${c['name']}?'
              : 'Leave the team${r['team'] != '' ? ' ${r['team']}' : ''}?',
        ),
        content: Text(
          leader
              ? 'Your whole registration is withdrawn. You can register again '
                    'on weybig.com while registrations are open.'
              : 'You are taken off this team for ${c['name']}. The team '
                    'leader can add you again.',
        ),
        actions: [
          TextButton(
            key: const ValueKey('pick-cancel'),
            onPressed: () => Navigator.pop(d, false),
            child: const Text('Stay'),
          ),
          FilledButton(
            key: const ValueKey('pick-confirm'),
            onPressed: () => Navigator.pop(d, true),
            child: Text(leader ? 'Withdraw' : 'Leave the team'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => writing = true);
    var status = '';
    try {
      final result = await callApi(
        'DELETE',
        '/me/registrations/${c['id']}',
        key: accountKey,
      );
      status = result['done'] == 'left_team'
          ? 'You have left the team for ${c['name']}.'
          : 'You have withdrawn from ${c['name']}.';
      await loadRegistrations();
    } on ApiFailure catch (error) {
      status = error.message;
    } catch (_) {
      status = 'Could not reach Weybig. Check your internet and try again.';
    }
    if (mounted) {
      setState(() {
        writing = false;
        message = status;
      });
    }
  }

  String registeredLabel(Map<String, dynamic>? r) => switch (r) {
    null => '',
    {'status': 'withdrawn'} => 'Withdrawn',
    {'role': 'member'} => 'In a team',
    _ => 'Registered',
  };

  List<Widget> competitionsPage(TextTheme theme) => [
    PageBanner(sectionName, sectionCaption, sectionIcon, dark: purple),
    const SizedBox(height: 18),
    Text('Choose a competition', style: theme.titleLarge),
    for (final c in widget.catalog.competitions)
      Card(
        color: lime,
        elevation: 0,
        margin: const EdgeInsets.only(top: 10),
        child: ListTile(
          key: ValueKey('pick-${c['id']}'),
          contentPadding: const EdgeInsets.all(14),
          leading: Icon(switch (c['section']) {
            'marketing' => Icons.campaign_outlined,
            'race' => Icons.directions_run,
            _ => Icons.lightbulb_outline,
          }),
          title: Text(c['name'], style: theme.titleMedium),
          subtitle: Text(
            [
              registeredLabel(registration(c['id'])),
              c['status'],
            ].where((t) => t.isNotEmpty).join(' · '),
          ),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => openEntry(c),
        ),
      ),
    const SizedBox(height: 14),
    Card(
      elevation: 0,
      child: ListTile(
        key: const ValueKey('pick-instagram'),
        leading: const Icon(Icons.photo_camera_outlined),
        title: const Text('Follow @weybig12 on Instagram'),
        subtitle: const Text(
          'News, dates and the 6 or 7 Race clue hints. YouTube coming soon.',
        ),
        trailing: const Icon(Icons.open_in_new),
        onTap: () => openAddress('https://www.instagram.com/weybig12/'),
      ),
    ),
    if (message.isNotEmpty)
      Padding(
        padding: const EdgeInsets.only(top: 12),
        child: Text(message, semanticsLabel: message),
      ),
  ];

  /// One competition: details, how to register (on weybig.com) and the
  /// person's own registration. Rounds, submissions and results come below.
  List<Widget> competitionPage(Entry c, TextTheme theme) {
    final r = registration(c['id']);
    final email = widget.prefs.getString('reg.checkedEmail');
    return [
      const SizedBox(height: 4),
      Card(
        color: lime,
        elevation: 0,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(c['status'], style: theme.labelLarge),
              Text(c['name'], style: theme.titleLarge),
              const SizedBox(height: 4),
              Text(c['summary']),
              const SizedBox(height: 8),
              for (final fact in c['facts']) Text('• $fact'),
              const SizedBox(height: 10),
              if (r == null || r['status'] == 'withdrawn')
                FilledButton.icon(
                  key: ValueKey('pick-register-${c['id']}'),
                  onPressed: () => openAddress(c['url']),
                  icon: const Icon(Icons.open_in_new),
                  label: const Text('Register on weybig.com'),
                )
              else
                TextButton.icon(
                  key: ValueKey('pick-details-${c['id']}'),
                  onPressed: () => openAddress(c['url']),
                  icon: const Icon(Icons.open_in_new),
                  label: const Text('Details on weybig.com'),
                ),
            ],
          ),
        ),
      ),
      const SizedBox(height: 18),
      Text('Your registration', style: theme.titleMedium),
      const SizedBox(height: 6),
      if (accountKey == null) ...[
        const Text(
          'Registered on weybig.com? Sign in with the same email to see your '
          'registration and your team here.',
        ),
        TextButton.icon(
          key: ValueKey('pick-signin-${c['id']}'),
          onPressed: writing ? null : () => signInToSee(c),
          icon: const Icon(Icons.mail_outline),
          label: const Text('Sign in with my email'),
        ),
      ] else if (r == null)
        Text(
          checked
              ? 'No registration for ${c['name']} with $email. Register on '
                    'weybig.com with this email, or ask your team leader to '
                    'add this email to the team.'
              : 'Checking…',
        )
      else
        Card(
          elevation: 0,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  r['status'] == 'withdrawn'
                      ? 'Withdrawn'
                      : r['role'] == 'member'
                      ? 'You are in ${r['leader']}\'s team'
                      : 'Registered${r['number'] != 0 ? ' · #${r['number']}' : ''}',
                  style: theme.titleMedium,
                ),
                if (r['team'] != '') Text('Team: ${r['team']}'),
                if ((r['members'] as List).isNotEmpty)
                  Text('Members: ${(r['members'] as List).join(', ')}'),
                Text('Email: $email'),
                if (r['confirmed'] != true && r['role'] == 'leader')
                  const Text(
                    'Not confirmed yet: open the email from Weybig and press '
                    'the confirm link.',
                  ),
                if (r['status'] != 'withdrawn')
                  TextButton(
                    key: ValueKey('pick-leave-${c['id']}'),
                    onPressed: writing ? null : () => leave(c, r),
                    child: Text(
                      r['role'] == 'member'
                          ? 'Leave the team (decline)'
                          : 'Withdraw',
                    ),
                  ),
              ],
            ),
          ),
        ),
      if (message.isNotEmpty)
        Padding(
          padding: const EdgeInsets.only(top: 12),
          child: Text(message, semanticsLabel: message),
        ),
      if (r != null && r['status'] != 'withdrawn' && live == null) ...[
        const SizedBox(height: 18),
        Text('What happens next', style: theme.titleMedium),
        const Text(
          'The date, rules and round 1 are announced here, by email and on '
          'Instagram @weybig12.',
        ),
      ],
      ...takingPart(c, theme),
    ];
  }

  List<Widget> listPage(TextTheme theme) {
    return [
      PageBanner(sectionName, sectionCaption, sectionIcon, dark: dark),
      const SizedBox(height: 14),
      if (widget.onGroup != null) ...[
        Row(
          children: [
            for (final group in [false, true])
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 3),
                  child: ChoiceChip(
                    key: ValueKey(
                      group ? 'pick-group-marketing' : 'pick-group-technical',
                    ),
                    selected: isMarketing == group,
                    showCheckmark: false,
                    selectedColor: ink,
                    labelStyle: TextStyle(
                      color: isMarketing == group ? Colors.white : ink,
                      fontWeight: FontWeight.w600,
                    ),
                    label: Center(
                      child: Text(group ? 'Marketing' : 'Technical'),
                    ),
                    onSelected: (_) => widget.onGroup!(group),
                  ),
                ),
              ),
          ],
        ),
        const SizedBox(height: 14),
      ],
      Text(
        '${isMarketing ? "Marketing" : "Technical"} topics · ${entries.length}',
        style: theme.titleMedium,
      ),
      for (final (index, row) in entries.indexed)
        Card(
          color: Colors.white,
          elevation: 0,
          margin: const EdgeInsets.only(top: 7),
          child: ListTile(
            key: ValueKey('pick-${row["id"]}'),
            leading: CircleAvatar(
              backgroundColor: accents[index % accents.length],
              child: Icon(
                subjectIcons[row['topic'] ?? row['id']] ?? sectionIcon,
                color: ink,
              ),
            ),
            title: Text(
              row['name'],
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            subtitle: Text(labs ? row['labGuide']['title'] : row['title']),
            trailing: Icon(
              widget.prefs.getBool('paused.${rowKey(row)}') == true
                  ? Icons.pause_circle_outline
                  : quiz &&
                        widget.prefs.getBool(
                              '${widget.section}.${row["id"]}',
                            ) ==
                            true
                  ? Icons.check_circle
                  : !quiz && widget.prefs.containsKey(rowKey(row))
                  ? Icons.bookmark
                  : Icons.chevron_right,
            ),
            onTap: () => labs ? openWorkshop(row) : openEntry(row),
          ),
        ),
      if (labs || (widget.section == 'basics' && !widget.root)) ...[
        const SizedBox(height: 18),
        Text('Hands-on labs', style: theme.titleLarge),
        const Text(
          'Each lesson has a lab. In these three extra experiments, change a setting, '
          'say what you expect, run it, and the app checks your answer. '
          'No internet, account or install needed.',
          key: ValueKey('labs-explainer'),
        ),
        for (final lab in Lab.values)
          ListTile(
            key: ValueKey('open-${lab.name}'),
            title: Text(lab.title),
            subtitle: Text('${lab.track} · about 5 minutes'),
            leading: const Icon(Icons.science_outlined),
            trailing: Icon(
              widget.prefs.containsKey(lab.name)
                  ? Icons.bookmark
                  : Icons.chevron_right,
            ),
            onTap: () => openLab(lab),
          ),
      ],
    ];
  }

  List<Widget> detailPage(Entry e, TextTheme theme) {
    final linkedLab = switch ((widget.section, e['id'])) {
      ('basics', 'agents') => Lab.retrieval,
      ('basics', 'automation') => Lab.automation,
      _ => null,
    };
    final tools = widget.catalog.resources(e).toList();

    final intro = quiz
        ? null
        : (isMarketing
                  ? widget.catalog.entries('marketing')
                  : widget.catalog.lessons)
              .where((v) => v['id'] == e['topic'])
              .firstOrNull;
    Widget headingText(String label) => Padding(
      padding: const EdgeInsets.only(top: 18, bottom: 8),
      child: Text(
        label,
        style: theme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
      ),
    );
    Widget example(String text) => Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xffe6f3d7),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Text(text, style: theme.bodyLarge),
    );
    return [
      PageBanner(
        e['title'],
        '${e["name"]}  •  ${quiz ? "One question" : "Project draft"}',
        subjectIcons[e['topic'] ?? e['id']] ?? sectionIcon,
        dark: dark,
      ),
      if (widget.prefs.getBool('paused.$key') == true)
        const Text('Paused on this device. Resume to continue.')
      else ...[
        if (quiz) ...[
          headingText('The idea'),
          Text(e['body'], style: theme.bodyLarge),
          headingText('An example'),
          example(e['workedExample'] ?? e['guide']['example']),
          headingText('Your turn • Tap one answer'),
          Text(e['question'], style: theme.bodyLarge),
          const SizedBox(height: 10),
          for (var i = 0; i < e['choices'].length; i++)
            OutlinedButton(
              key: ValueKey('pick-answer-$i'),
              onPressed: writing
                  ? null
                  : () async {
                      setState(() => choice = i);
                      if (i == e['answer']) {
                        await persist(
                          () => widget.prefs.setBool(key, true),
                          'Completed on this device.',
                        );
                      } else {
                        setState(() => message = 'Try again.');
                      }
                    },
              child: Text(e['choices'][i]),
            ),

          if (choice != null) ...[
            headingText(
              choice == e['answer']
                  ? 'Correct • Lesson complete'
                  : 'Try another answer',
            ),
            Text(e['why']),
          ],
          if (message.isNotEmpty) Text(message, semanticsLabel: message),
          if (quiz) ...[
            const Divider(height: 32),
            Text('Optional lab', style: theme.titleLarge),
            const Text(
              'One correct answer finishes the lesson. Try the lab if you want more practice.',
            ),
          ],
        ],
        if (!quiz) ...[
          headingText(
            isMarketing ? 'Your marketing project' : 'Your challenge',
          ),
          Text(e['brief'], style: theme.bodyLarge),
          if (!quiz) ...[
            headingText('What you need'),
            Text(e['guide']['needs']),
            if (intro != null)
              OutlinedButton.icon(
                key: const ValueKey('pick-beginner'),
                icon: const Icon(Icons.school_outlined),
                label: Text('New to ${e["name"]}? Learn the basics'),
                onPressed: () => openEntry(
                  intro,
                  section: isMarketing ? 'marketing' : 'basics',
                ),
              ),
          ],
          headingText('What to produce'),
          example(e['guide']['output']),
          headingText('Project steps'),
          for (final (index, step) in (e['guide']['steps'] as List).indexed)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 7),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  CircleAvatar(
                    radius: 13,
                    backgroundColor: dark,
                    child: Text(
                      '${index + 1}',
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(step, style: const TextStyle(height: 1.45)),
                  ),
                ],
              ),
            ),
          if (e['guide']['example'] != null) ...[
            const SizedBox(height: 10),
            Text('Example excerpt', style: theme.titleMedium),
            Text(e['guide']['example']),
          ],

          headingText('Phone lab'),
          Text(
            e['id'] == 'robotics'
                ? 'Use this lab for the two routes in your project.'
                : 'Try this related exercise with sample data. Return here for the full project.',
          ),
        ],
        const SizedBox(height: 12),
        FilledButton.icon(
          key: const ValueKey('pick-lab'),
          icon: const Icon(Icons.science_outlined),
          label: Text('Open lab · ${e["labGuide"]["title"]}'),
          onPressed: () => openWorkshop(e),
        ),
        if (!quiz) ...[
          headingText('How to finish'),
          Text(
            isMarketing
                ? 'Keep your work in your chosen tool. Save a summary or link below on this device.'
                : e['guide']['finish'],
          ),
        ],
        if (!quiz) ...[
          headingText(
            isMarketing ? 'Check your project' : 'What judges look for',
          ),
          Text(e['judging']),
          const SizedBox(height: 12),
          const Text('Saving a draft does not send it to judges.'),
          const SizedBox(height: 16),
          TextField(
            key: const ValueKey('evidence'),
            controller: evidence,
            maxLines: 3,
            decoration: const InputDecoration(
              labelText: 'Your results and what you learned',
            ),
          ),
          const SizedBox(height: 12),
          FilledButton(
            key: const ValueKey('pick-draft'),
            onPressed: writing
                ? null
                : () async {
                    if (evidence.text.trim().isEmpty) {
                      setState(() => message = 'Enter evidence before saving.');
                      return;
                    }
                    await persist(
                      () => widget.prefs.setString(key, evidence.text),
                      'Draft saved on this device.',
                    );
                  },
            child: const Text('Save practice draft'),
          ),
        ],
        if (!quiz && message.isNotEmpty) Text(message, semanticsLabel: message),
        const SizedBox(height: 20),
        if (linkedLab != null)
          ListTile(
            key: ValueKey('open-${linkedLab.name}'),
            leading: const Icon(Icons.science_outlined),
            title: Text(linkedLab.title),
            subtitle: const Text('Hands-on lab inside this app'),
            onTap: () => openLab(linkedLab),
          ),
        if (tools.isNotEmpty) ...[
          Text('Free resources', style: theme.titleMedium),
          const Text(
            'Items marked Weybig or Lab are our own. The others are free sites run by other organisations.',
          ),
        ],
        for (final tool in tools)
          Card(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                ListTile(
                  key: ValueKey('pick-${tool["id"]}'),
                  title: Text(tool['name']),
                  subtitle: Text(tool['detail']),
                  trailing: Icon(
                    tool.containsKey('url')
                        ? Icons.open_in_new
                        : Icons.chevron_right,
                  ),
                  onTap: () => useTool(tool),
                ),
                if (tool.containsKey('url'))
                  Wrap(
                    spacing: 4,
                    children: [
                      TextButton.icon(
                        key: ValueKey('pick-copy-${tool["id"]}'),
                        onPressed: () => copyTool(tool),
                        icon: const Icon(Icons.copy, size: 18),
                        label: const Text('Copy link'),
                      ),
                      TextButton.icon(
                        key: ValueKey('pick-report-${tool["id"]}'),
                        onPressed: () => reportTool(tool),
                        icon: const Icon(Icons.flag_outlined, size: 18),
                        label: const Text('Report a problem'),
                      ),
                    ],
                  ),
              ],
            ),
          ),
      ],
      const SizedBox(height: 16),
      WorkControls(
        prefs: widget.prefs,
        id: key,
        title: heading,
        refresh: () => setState(() => message = ''),
        checkpoint: () async {
          if (quiz) {
            if (choice != null &&
                !await widget.prefs.setInt('choice.$key', choice!)) {
              throw StateError('save');
            }
          } else if (!await widget.prefs.setString(key, evidence.text)) {
            throw StateError('save');
          }
        },
        clear: () async {
          if (!await widget.prefs.remove(key) ||
              !await widget.prefs.remove('choice.$key')) {
            throw StateError('delete');
          }
          choice = null;
          evidence.clear();
        },
      ),
    ];
  }
}
