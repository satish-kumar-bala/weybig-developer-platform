import 'dart:async';

import 'package:flutter/material.dart';

import 'account.dart';
import 'design.dart';

/// A timed round (14-Dec-2026). The server keeps the clock: the timer here
/// only shows it. When it reaches zero the answers are sent by themselves.
/// One attempt per team; the score is shown after the round closes.
class TimedRoundPage extends StatefulWidget {
  const TimedRoundPage({
    super.key,
    required this.competition,
    required this.round,
    required this.accountKey,
    this.start,
  });

  final String competition, round, accountKey;

  /// Lets tests supply the started round instead of calling Weybig.
  final Future<Map<String, dynamic>> Function()? start;

  @override
  State<TimedRoundPage> createState() => _TimedRoundPageState();
}

class _TimedRoundPageState extends State<TimedRoundPage> {
  Map<String, dynamic>? round;
  final answers = <String, String>{};
  final typed = <String, TextEditingController>{};
  int secondsLeft = 0;
  Timer? timer;
  String message = '';
  bool sending = false, finished = false;

  String get base =>
      '/me/competitions/${widget.competition}/rounds/${widget.round}';

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    timer?.cancel();
    for (final c in typed.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> load() async {
    try {
      final r =
          await (widget.start ??
              () => callApi('POST', '$base/start', key: widget.accountKey))();
      if (!mounted) return;
      setState(() {
        round = r;
        secondsLeft = (r['seconds_left'] as num).toInt();
      });
      timer = Timer.periodic(const Duration(seconds: 1), (_) {
        if (!mounted) return;
        setState(() => secondsLeft = secondsLeft > 0 ? secondsLeft - 1 : 0);
        if (secondsLeft == 0 && !finished && !sending) send(timeUp: true);
      });
    } on ApiFailure catch (e) {
      if (mounted) setState(() => message = e.message);
    }
  }

  Future<void> send({bool timeUp = false}) async {
    if (!timeUp) {
      final missing = (round!['questions'] as List)
          .where((q) => (answers[q['id']] ?? '').trim().isEmpty)
          .length;
      final ok = await showDialog<bool>(
        context: context,
        builder: (d) => AlertDialog(
          title: const Text('Send your answers?'),
          content: Text(
            missing == 0
                ? 'You cannot change them after this. One attempt per team.'
                : '$missing question(s) have no answer. You cannot change '
                      'them after this. One attempt per team.',
          ),
          actions: [
            TextButton(
              key: const ValueKey('pick-cancel'),
              onPressed: () => Navigator.pop(d, false),
              child: const Text('Keep answering'),
            ),
            FilledButton(
              key: const ValueKey('pick-confirm'),
              onPressed: () => Navigator.pop(d, true),
              child: const Text('Send'),
            ),
          ],
        ),
      );
      if (ok != true || !mounted) return;
    }
    setState(() => sending = true);
    try {
      final r = await callApi(
        'POST',
        '$base/answers',
        body: {'answers': answers},
        key: widget.accountKey,
      );
      timer?.cancel();
      setState(() {
        finished = true;
        message = r['late'] == true
            ? r['message'] as String
            : 'Your answers are in. Your score appears here after the round '
                  'closes.';
      });
    } on ApiFailure catch (e) {
      setState(() => message = e.message);
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  String get clock {
    final m = secondsLeft ~/ 60, s = secondsLeft % 60;
    return '$m:${s.toString().padLeft(2, '0')}';
  }

  Widget question(Map q, int i, TextTheme theme) {
    final id = q['id'] as String;
    final head = Text(
      '${i + 1}. ${q['text']}${(q['points'] ?? 1) != 1 ? '  (${q['points']} points)' : ''}',
      style: theme.titleMedium,
    );
    if (q['type'] == 'choice') {
      final options = List<String>.from(q['options']);
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          head,
          RadioGroup<String>(
            groupValue: answers[id],
            onChanged: finished
                ? (_) {}
                : (v) => setState(() => answers[id] = v ?? ''),
            child: Column(
              children: [
                for (var o = 0; o < options.length; o++)
                  RadioListTile<String>(
                    key: ValueKey('pick-$id-$o'),
                    value: '$o',
                    title: Text(options[o]),
                  ),
              ],
            ),
          ),
        ],
      );
    }
    final controller = typed.putIfAbsent(id, TextEditingController.new);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        head,
        TextField(
          key: ValueKey('answer-$id'),
          controller: controller,
          enabled: !finished,
          keyboardType: q['type'] == 'number'
              ? const TextInputType.numberWithOptions(
                  decimal: true,
                  signed: true,
                )
              : TextInputType.text,
          decoration: InputDecoration(
            hintText: q['type'] == 'number' ? 'A number' : 'Your answer',
          ),
          onChanged: (v) => answers[id] = v,
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context).textTheme;
    final r = round;
    return Scaffold(
      appBar: AppBar(
        title: Text(r?['title'] ?? 'Round'),
        actions: [
          if (r != null && !finished)
            Padding(
              padding: const EdgeInsets.only(right: 16),
              child: Center(
                child: Text(
                  clock,
                  key: const ValueKey('timer'),
                  semanticsLabel: '$secondsLeft seconds left',
                  style: theme.titleLarge?.copyWith(
                    color: secondsLeft < 60 ? Colors.red.shade700 : null,
                  ),
                ),
              ),
            ),
        ],
      ),
      body: r == null
          ? Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: message.isEmpty
                    ? const CircularProgressIndicator()
                    : Text(message, textAlign: TextAlign.center),
              ),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                if ((r['instructions'] as String).isNotEmpty)
                  Card(
                    color: lime,
                    elevation: 0,
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Text(r['instructions']),
                    ),
                  ),
                for (final (i, q) in (r['questions'] as List).indexed)
                  Padding(
                    padding: const EdgeInsets.only(top: 16),
                    child: question(q as Map, i, theme),
                  ),
                const SizedBox(height: 20),
                if (message.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Text(message, semanticsLabel: message),
                  ),
                if (!finished)
                  FilledButton(
                    key: const ValueKey('pick-send'),
                    onPressed: sending ? null : () => send(),
                    child: Text(sending ? 'Sending…' : 'Send my answers'),
                  )
                else
                  FilledButton(
                    key: const ValueKey('pick-done'),
                    onPressed: () => Navigator.pop(context, true),
                    child: const Text('Done'),
                  ),
              ],
            ),
    );
  }
}

/// A judged round: describe what you made, add a link and how you used AI.
/// Changes are allowed until the round closes; each send gives a receipt.
class SubmissionPage extends StatefulWidget {
  const SubmissionPage({
    super.key,
    required this.competition,
    required this.round,
    required this.accountKey,
  });

  final String competition, accountKey;
  final Map<String, dynamic> round;

  @override
  State<SubmissionPage> createState() => _SubmissionPageState();
}

class _SubmissionPageState extends State<SubmissionPage> {
  late final text = TextEditingController(
    text: widget.round['mine']?['text'] ?? '',
  );
  late final link = TextEditingController(
    text: widget.round['mine']?['link'] ?? '',
  );
  late final aiUse = TextEditingController(
    text: widget.round['mine']?['ai_use'] ?? '',
  );
  String message = '';
  bool sending = false;

  @override
  void dispose() {
    text.dispose();
    link.dispose();
    aiUse.dispose();
    super.dispose();
  }

  Future<void> send() async {
    setState(() => sending = true);
    try {
      final r = await callApi(
        'POST',
        '/me/competitions/${widget.competition}/rounds/${widget.round['id']}/submission',
        body: {'text': text.text, 'link': link.text, 'ai_use': aiUse.text},
        key: widget.accountKey,
      );
      setState(
        () => message =
            'Received ${r['submitted']}. Receipt ${r['receipt']}. '
            'You can change it until the round closes.',
      );
    } on ApiFailure catch (e) {
      setState(() => message = e.message);
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = widget.round;
    final mine = r['mine'] as Map?;
    return Scaffold(
      appBar: AppBar(title: Text(r['title'] ?? 'Submission')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if ((r['instructions'] as String? ?? '').isNotEmpty)
            Card(
              color: lime,
              elevation: 0,
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Text(r['instructions']),
              ),
            ),
          if (mine != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                'Last sent ${mine['submitted']} by ${mine['by']} · receipt '
                '${mine['receipt']}',
              ),
            ),
          const SizedBox(height: 12),
          TextField(
            key: const ValueKey('submission'),
            controller: text,
            minLines: 5,
            maxLines: 12,
            maxLength: 8000,
            decoration: const InputDecoration(
              labelText: 'What you made and how it works',
              border: OutlineInputBorder(),
            ),
          ),
          if (r['ask_link'] == true)
            TextField(
              key: const ValueKey('link'),
              controller: link,
              keyboardType: TextInputType.url,
              decoration: const InputDecoration(
                labelText: 'Link (https://…), for example GitHub or a demo',
              ),
            ),
          if (r['ask_ai_use'] == true)
            TextField(
              key: const ValueKey('ai-use'),
              controller: aiUse,
              minLines: 2,
              maxLines: 5,
              decoration: const InputDecoration(
                labelText: 'How you used AI (or that you did not)',
              ),
            ),
          const SizedBox(height: 16),
          if (message.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(message, semanticsLabel: message),
            ),
          FilledButton(
            key: const ValueKey('pick-submit'),
            onPressed: sending ? null : send,
            child: Text(
              sending
                  ? 'Sending…'
                  : mine == null
                  ? 'Submit'
                  : 'Send the new version',
            ),
          ),
        ],
      ),
    );
  }
}
