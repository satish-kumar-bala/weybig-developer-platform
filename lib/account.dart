// Account screen: connect a coding agent, see and disconnect connected devices
// and agents, an optional email, sign out, delete the account.
// Work sync (step 2): the phone keeps the work. It shares a copy for connected
// agents and saves the changes they send, whenever the app opens.
// Plan: the account design (kept privately).
import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'main.dart' show Lab;

const apiBase = String.fromEnvironment(
  'WEYBIG_API',
  defaultValue:
      'https://xg5fvfrykcq7d2kydlhhtvzgfm0jfepc.lambda-url.ap-south-1.on.aws/v1',
);

class ApiFailure implements Exception {
  ApiFailure(this.message, [this.status = 0]);
  final String message;
  final int status;
  @override
  String toString() => message;
}

Future<Map<String, dynamic>> callApi(
  String method,
  String path, {
  Map<String, dynamic>? body,
  String? key,
}) async {
  final client = HttpClient()..connectionTimeout = const Duration(seconds: 15);
  try {
    final request = await client.openUrl(method, Uri.parse('$apiBase$path'));
    request.headers.contentType = ContentType.json;
    if (key != null) request.headers.set('Authorization', 'Bearer $key');
    final bytes = body == null ? <int>[] : utf8.encode(jsonEncode(body));
    // State the size: some servers ignore a body sent in chunks without one.
    request.contentLength = bytes.length;
    if (bytes.isNotEmpty) request.add(bytes);
    final response = await request.close().timeout(const Duration(seconds: 30));
    final text = await response.transform(utf8.decoder).join();
    final data = text.isEmpty ? <String, dynamic>{} : jsonDecode(text) as Map;
    if (response.statusCode >= 400) {
      throw ApiFailure(
        (data['error'] ?? 'Something went wrong. Try again.') as String,
        response.statusCode,
      );
    }
    return data.cast<String, dynamic>();
  } on ApiFailure {
    rethrow;
  } on Exception {
    throw ApiFailure('No internet connection. Check it and try again.');
  } finally {
    client.close();
  }
}

/// Bumped when changes from an agent are saved, so open screens show them.
final workChanged = ValueNotifier<int>(0);

const workSections = ['basics', 'marketing', 'hackathons'];

/// The phone's work, read from what the screens save on this phone.
Map<String, dynamic> phoneWork(SharedPreferences prefs) {
  final work = <String, dynamic>{
    for (final s in workSections) s: <String, dynamic>{},
    'labs': [
      for (final lab in Lab.values)
        if (prefs.containsKey(lab.name)) lab.name,
    ],
  };
  for (final k in prefs.getKeys()) {
    final parts = k.split('.');
    final (field, section, id) = switch (parts) {
      ['paused', final s, final i] => ('paused', s, i),
      ['choice', final s, final i] => ('choice', s, i),
      [final s, final i] => (s == 'hackathons' ? 'draft' : 'completed', s, i),
      _ => ('', '', ''),
    };
    if (!workSections.contains(section)) continue;
    final item = (work[section] as Map<String, dynamic>).putIfAbsent(
      id,
      () => <String, dynamic>{},
    );
    item[field] = prefs.get(k);
  }
  return work;
}

/// Saves one agent change exactly as the matching tap would.
/// Returns false when the item is paused on this phone (not saved).
Future<bool> applyChange(
  SharedPreferences prefs,
  Map<String, dynamic> change,
) async {
  final key = '${change['section']}.${change['id']}';
  final paused = prefs.getBool('paused.$key') == true;
  switch (change['type']) {
    case 'complete' when !paused:
      await prefs.setBool(key, true);
      await prefs.setInt('choice.$key', change['choice'] as int);
    case 'draft' when !paused:
      await prefs.setString(key, change['text'] as String);
    case 'pause':
      await prefs.setBool('paused.$key', true);
    case 'resume':
      await prefs.remove('paused.$key');
    case 'delete':
      await prefs.remove(key);
      await prefs.remove('choice.$key');
      await prefs.remove('paused.$key');
    default:
      return false;
  }
  return true;
}

/// Receive waiting changes, then share the phone's copy. Nothing happens
/// without an account (no agent was ever connected on this phone).
Future<String> syncWork(SharedPreferences prefs) async {
  final key = prefs.getString('account.key');
  if (key == null) return '';
  final inbox = await callApi('GET', '/me/inbox', key: key);
  final changes = (inbox['changes'] as List).cast<Map<String, dynamic>>();
  var saved = 0, skipped = 0;
  final from = <String>{};
  for (final change in changes) {
    if (await applyChange(prefs, change)) {
      saved++;
      from.add('${change['from']}');
    } else {
      skipped++;
    }
  }
  if (changes.isNotEmpty) {
    await callApi(
      'DELETE',
      '/me/inbox',
      body: {
        'ids': [for (final c in changes) c['change_id']],
      },
      key: key,
    );
    workChanged.value++;
  }
  await callApi(
    'PUT',
    '/me/snapshot',
    body: {'work': phoneWork(prefs)},
    key: key,
  );
  if (changes.isEmpty) return 'Up to date.';
  return [
    if (saved > 0)
      '$saved ${saved == 1 ? 'change' : 'changes'} from ${from.join(', ')} saved on this phone.',
    if (skipped > 0) '$skipped not saved: paused on this phone.',
  ].join(' ');
}

class AccountPage extends StatefulWidget {
  const AccountPage({super.key, required this.prefs, this.purpose});
  final SharedPreferences prefs;

  /// Why the email is asked for (entering a competition); the page closes once it is added.
  final String? purpose;
  @override
  State<AccountPage> createState() => AccountPageState();
}

// Design, 12 December 2026: lessons, labs and practice need no sign-in
// and stay on the phone. A verified email is needed only to connect an agent
// (any agent) and to enter a competition.
class AccountPageState extends State<AccountPage> {
  final email = TextEditingController();
  final code = TextEditingController();
  final agentCode = TextEditingController();
  bool codeSent = false, busy = false;
  String message = '';
  List<Map<String, dynamic>> agents = [];

  String? get key => widget.prefs.getString('account.key');
  String? get linkedEmail => widget.prefs.getString('account.email');

  @override
  void initState() {
    super.initState();
    if (key != null) loadAgents();
  }

  @override
  void dispose() {
    email.dispose();
    code.dispose();
    agentCode.dispose();
    super.dispose();
  }

  Map<String, dynamic> snapshot() => {
    'screen': 'account',
    'signedIn': key != null,
    if (linkedEmail != null) 'email': linkedEmail,
    if (widget.purpose != null) 'purpose': widget.purpose,
    'emailStep': key != null
        ? 'signed-in'
        : codeSent
        ? 'enter-code'
        : 'enter-email',
    'message': message,
    'busy': busy,
    'agents': [
      for (final a in agents)
        {
          'id': a['id'],
          'name': a['name'],
          'kind': a['kind'],
          'thisDevice': a['this_one'],
        },
    ],
  };

  String get deviceName => 'Weybig app on ${Platform.operatingSystem}';

  Future<void> run(Future<String> Function() work) async {
    if (busy) return;
    setState(() {
      busy = true;
      message = '';
    });
    try {
      final done = await work();
      if (mounted) setState(() => message = done);
    } on ApiFailure catch (error) {
      if (error.status == 401 && key != null) await forget();
      if (mounted) setState(() => message = error.message);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> forget() async {
    await widget.prefs.remove('account.key');
    await widget.prefs.remove('account.email');
    agents = [];
  }

  Future<void> fetchAgents() async {
    final result = await callApi('GET', '/me/agents', key: key);
    agents = (result['agents'] as List).cast<Map<String, dynamic>>();
  }

  Future<void> loadAgents() => run(() async {
    await fetchAgents();
    return '';
  });

  Future<void> connect() => run(() async {
    if (agentCode.text.trim().isEmpty) {
      return 'Type the code your agent shows after "weybig login".';
    }
    final result = await callApi(
      'POST',
      '/login/approve',
      body: {'code': agentCode.text},
      key: key,
    );
    agentCode.clear();
    await fetchAgents();
    await syncWork(widget.prefs); // the agent can see the work at once
    return '${result['connected']} is connected.';
  });

  Future<void> sync() => run(() => syncWork(widget.prefs));

  Future<void> sendCode() => run(() async {
    final sent = await callApi(
      'POST',
      '/auth/email/start',
      body: {'email': email.text},
    );
    codeSent = true;
    return 'We sent a 6-digit code to ${sent['email']}. It works for 10 minutes.';
  });

  Future<void> verify() => run(() async {
    final result = await callApi(
      'POST',
      '/auth/email/verify',
      body: {'email': email.text, 'code': code.text, 'device': deviceName},
      key: key,
    );
    if (result['key'] != null) {
      await widget.prefs.setString('account.key', result['key'] as String);
    }
    await widget.prefs.setString('account.email', result['email'] as String);
    code.clear();
    codeSent = false;
    if (widget.purpose != null) {
      if (mounted) Navigator.pop(context, true);
      return 'Signed in with ${result['email']}.';
    }
    await fetchAgents();
    await syncWork(widget.prefs);
    return 'Signed in with ${result['email']}.';
  });

  Future<void> disconnect(Map<String, dynamic> agent) => run(() async {
    await callApi('DELETE', '/me/agents/${agent['id']}', key: key);
    if (agent['this_one'] == true) {
      await forget();
      return 'This phone is disconnected from the account.';
    }
    await fetchAgents();
    return '${agent['name']} is disconnected.';
  });

  Future<void> signOut() => run(() async {
    try {
      await callApi('DELETE', '/me/agents/current', key: key);
    } on ApiFailure catch (error) {
      if (error.status != 401) rethrow;
    }
    await forget();
    return 'Signed out. Your work on this phone is kept.';
  });

  Future<void> deleteAccount() async {
    final linked = linkedEmail;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Delete your account?'),
        content: Text(
          'This disconnects every agent${linked == null ? '' : ' and removes $linked'}. '
          'It cannot be undone. Your work saved on this phone stays on this phone.',
        ),
        actions: [
          TextButton(
            key: const ValueKey('pick-cancel'),
            onPressed: () => Navigator.pop(c, false),
            child: const Text('Keep account'),
          ),
          FilledButton(
            key: const ValueKey('pick-confirm'),
            onPressed: () => Navigator.pop(c, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    await run(() async {
      await callApi(
        'DELETE',
        '/me',
        body: {'confirm': linked ?? 'delete'},
        key: key,
      );
      await forget();
      return 'Your account is deleted.';
    });
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context).textTheme;
    return Scaffold(
      appBar: AppBar(
        leading: const BackButton(key: ValueKey('back')),
        title: const Text('Account'),
      ),
      body: SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (widget.purpose case final purpose?)
                Text(purpose, style: theme.titleMedium)
              else
                const Text(
                  'Lessons, labs and practice need no sign-in, and your work '
                  'stays on this phone. An email is needed only to connect a '
                  'coding agent or to enter a competition.',
                ),
              const SizedBox(height: 20),
              if (key == null)
                ...emailSection(theme)
              else ...[
                Text('Signed in as $linkedEmail', style: theme.titleMedium),
                const SizedBox(height: 20),
                ...agentSection(theme),
                const SizedBox(height: 28),
                OutlinedButton(
                  key: const ValueKey('pick-sign-out'),
                  onPressed: busy ? null : signOut,
                  child: const Text('Sign out'),
                ),
                TextButton(
                  key: const ValueKey('pick-delete-account'),
                  onPressed: busy ? null : deleteAccount,
                  child: const Text('Delete my account'),
                ),
              ],
              if (busy)
                const Padding(
                  padding: EdgeInsets.only(top: 16),
                  child: Center(child: CircularProgressIndicator()),
                ),
              if (message.isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 16),
                  child: Text(
                    message,
                    key: const ValueKey('account-message'),
                    style: theme.bodyLarge,
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  List<Widget> agentSection(TextTheme theme) => [
    Text('Connect a coding agent', style: theme.titleLarge),
    const SizedBox(height: 8),
    const Text(
      'Let Claude Code, Codex, Antigravity or any coding agent work with you. '
      'On your computer, run "weybig login". It shows a code like KX7-4PQ. '
      'Type it here.',
    ),
    const SizedBox(height: 16),
    TextField(
      key: const ValueKey('agent-code'),
      controller: agentCode,
      textCapitalization: TextCapitalization.characters,
      decoration: const InputDecoration(labelText: 'Code from your agent'),
    ),
    const SizedBox(height: 12),
    FilledButton(
      key: const ValueKey('pick-connect'),
      onPressed: busy ? null : connect,
      child: const Text('Connect'),
    ),
    ...[
      const SizedBox(height: 20),
      Row(
        children: [
          Expanded(
            child: Text(
              'Connected devices and agents',
              style: theme.titleMedium,
            ),
          ),
          IconButton(
            key: const ValueKey('pick-refresh'),
            tooltip: 'Refresh',
            onPressed: busy ? null : loadAgents,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      const Text(
        'Agents see a copy of your work from the last time this app was '
        'opened. Changes they make are saved here when you open the app.',
      ),
      OutlinedButton.icon(
        key: const ValueKey('pick-sync'),
        onPressed: busy ? null : sync,
        icon: const Icon(Icons.sync),
        label: const Text('Sync now'),
      ),
      for (final a in agents)
        Card(
          child: ListTile(
            leading: Icon(
              a['kind'] == 'agent'
                  ? Icons.smart_toy_outlined
                  : Icons.phone_android,
            ),
            title: Text(
              '${a['name']}${a['this_one'] == true ? ' (this phone)' : ''}',
            ),
            subtitle: Text(a['kind'] == 'agent' ? 'Coding agent' : 'App'),
            trailing: TextButton(
              key: ValueKey('pick-disconnect-${a['id']}'),
              onPressed: busy ? null : () => disconnect(a),
              child: const Text('Disconnect'),
            ),
          ),
        ),
    ],
  ];

  List<Widget> emailSection(TextTheme theme) => [
    Text('Your email', style: theme.titleLarge),
    const SizedBox(height: 8),
    ...[
      const Text(
        'We email you a 6-digit code. Use the email you registered with on '
        'weybig.com.',
      ),
      const SizedBox(height: 16),
      TextField(
        key: const ValueKey('email'),
        controller: email,
        enabled: !codeSent,
        keyboardType: TextInputType.emailAddress,
        decoration: const InputDecoration(labelText: 'Your email'),
      ),
      const SizedBox(height: 12),
      if (!codeSent)
        OutlinedButton(
          key: const ValueKey('pick-send-code'),
          onPressed: busy ? null : sendCode,
          child: const Text('Email me a code'),
        )
      else ...[
        TextField(
          key: const ValueKey('code'),
          controller: code,
          keyboardType: TextInputType.number,
          maxLength: 6,
          decoration: const InputDecoration(labelText: '6-digit code'),
        ),
        FilledButton(
          key: const ValueKey('pick-verify'),
          onPressed: busy ? null : verify,
          child: const Text('Continue'),
        ),
        TextButton(
          key: const ValueKey('pick-change-email'),
          onPressed: busy
              ? null
              : () => setState(() {
                  codeSent = false;
                  message = '';
                }),
          child: const Text('Use a different email'),
        ),
      ],
    ],
  ];
}
