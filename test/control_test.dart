import 'dart:convert';
import 'dart:io';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../tool/control.dart';

void main() {
  final binding = LiveTestWidgetsFlutterBinding.ensureInitialized();
  binding.framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive;
  testWidgets(
    'CLI drives both exercises through HTTP and captures the app',
    (tester) async {
      SharedPreferences.setMockInitialValues({});
      // The headless renderer otherwise substitutes square glyphs for text.
      final sdk = Platform.environment['FLUTTER_ROOT'];
      if (sdk != null) {
        final file = File(
          '$sdk/engine/src/flutter/txt/third_party/fonts/Roboto-Regular.ttf',
        );
        if (await file.exists()) {
          final bytes = ByteData.sublistView(await file.readAsBytes());
          await (FontLoader('Roboto')..addFont(Future.value(bytes))).load();
        }
      }
      await (FontLoader(
        'MaterialIcons',
      )..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'))).load();
      await tester.binding.setSurfaceSize(const Size(390, 820));
      await tester.pumpWidget(controlledApp());
      await tester.pumpAndSettle();
      await tester.runAsync(() async {
        const token = 'integration-test-token';
        final server = await serveControls(
          ScreenControls(tester),
          token,
          port: 0,
        );
        final folder = await Directory.systemTemp.createTemp('weybig-control-');
        Future<ProcessResult> command(List<String> args) => Process.run(
          'python',
          ['tool/weybig.py', '--port', '${server.port}', ...args],
          environment: {'WEYBIG_CONTROL_TOKEN': token},
        );
        Future<Map> action(List<String> args) async {
          final response = await command(args);
          expect(response.exitCode, 0, reason: '$args: ${response.stderr}');
          return jsonDecode(response.stdout as String) as Map;
        }

        try {
          // Learn is the default. Help retains its shortcut.
          expect((await action(['state']))['screen'], 'basics');
          expect((await command(['save'])).exitCode, isNot(0));
          await action(['choose', 'help']);
          final basics = await action(['choose', 'learn']);
          expect(basics['items'], hasLength(15));
          expect(basics['exercises'], hasLength(3));
          await action(['choose', 'agents']);
          expect((await action(['choose', 'answer-1']))['completed'], false);
          expect((await action(['choose', 'answer-0']))['completed'], true);
          await action(['choose', 'pause']);
          expect((await action(['choose', 'resume']))['paused'], false);
          await action(['choose', 'delete']);
          expect((await action(['choose', 'cancel']))['completed'], true);
          await action(['choose', 'delete']);
          expect((await action(['choose', 'confirm']))['completed'], false);
          await action(['back']);
          await action(['back']);
          expect((await action(['choose', 'help']))['guide'], hasLength(14));
          expect((await action(['choose', 'help-labs']))['open'], ['labs']);
          expect((await action(['choose', 'help-labs']))['open'], isEmpty);
          final hackathons = await action(['choose', 'hackathons']);
          expect(hackathons['items'], hasLength(15));
          expect(hackathons.containsKey('competition'), isFalse);
          await action(['choose', 'practice']);
          await action(['choose', 'weybig-alerts']);
          expect((await action(['state']))['id'], 'automation');
          await action(['back']);
          await action(['set', 'evidence', '29 C catches both warm readings']);
          expect(
            (await action(['choose', 'draft']))['savedDraft'],
            '29 C catches both warm readings',
          );
          await action(['back']);
          await action(['choose', 'practice']);
          expect(
            (await action(['state']))['draft'],
            '29 C catches both warm readings',
          );
          final capture = File('${folder.path}/hackathon.png');
          expect((await command(['screenshot', capture.path])).exitCode, 0);
          if (Platform.environment['WEYBIG_CAPTURE_DIR']
              case final String dest) {
            await capture.copy('$dest/hackathon.png');
          }
          await action(['back']);
          // Marketing: the live competition, a topic, its resources and lab.
          final marketing = await action(['choose', 'marketing']);
          expect(marketing['items'], hasLength(15));
          final labs = await action(['choose', 'labs']);
          expect(labs['group'], 'marketing');
          expect(labs['items'], hasLength(15));
          expect((await action(['choose', 'content']))['screen'], 'lab');
          await action(['back']);
          final challenges = await action(['choose', 'challenges']);
          expect(challenges['group'], 'marketing');
          await action(['choose', 'social']);
          await action(['set', 'evidence', 'Monday campus post']);
          await action(['choose', 'draft']);
          await action(['back']);
          expect(
            (await action(['choose', 'social']))['savedDraft'],
            'Monday campus post',
          );
          await action(['back']);
          expect(
            (await action(['choose', 'group-technical']))['items'],
            hasLength(15),
          );
          // Competitions: choose one first, then its own page.
          final competitions = await action(['choose', 'competitions']);
          expect((competitions['competitions'] as List).map((c) => c['id']), [
            'hackathon',
            'marketing-competition',
            'six-or-seven-race',
          ]);
          expect(competitions['competitions'][0]['registered'], isFalse);
          final chosen = await action(['choose', 'marketing-competition']);
          expect(chosen['id'], 'marketing-competition');
          expect(chosen['registered'], isFalse);
          expect(chosen['signedIn'], isFalse);
          // Registration is on weybig.com. The test host has no browser, so
          // the address is offered instead.
          expect(
            (await action([
              'choose',
              'register-marketing-competition',
            ]))['message'],
            startsWith(
              'Could not open https://weybig.com/marketing-competition',
            ),
          );
          await action(['back']);
          await action(['choose', 'hackathon']);
          // Seeing a registration asks for the same email first.
          final asked = await action(['choose', 'signin-hackathon']);
          expect(asked['screen'], 'account');
          expect(asked['purpose'], contains('Weybig Hackathon'));
          await action(['back']);
          expect(
            (await action(['state']))['message'],
            'Sign in with your email to see it.',
          );
          await action(['back']);
          await action(['choose', 'marketing']);
          await action(['choose', 'ads']);
          expect((await action(['choose', 'answer-1']))['completed'], false);
          final topic = await action(['choose', 'answer-0']);
          expect(topic['completed'], true);
          await action(['choose', 'lab']);
          await action(['choose', 'sample']);
          expect(
            (await action(['choose', 'calculate']))['output'],
            contains('3.00%'),
          );
          if (Platform.environment['WEYBIG_CAPTURE_DIR']
              case final String dir) {
            expect((await command(['screenshot', '$dir/lab.png'])).exitCode, 0);
          }
          await action(['choose', 'keep']);
          await action(['back']);
          await action(['choose', 'lab']);
          expect((await action(['state']))['input'], contains('500'));
          await action(['back']);
          expect(topic['task'], isNotEmpty);
          expect(topic['guide']['steps'], hasLength(3));
          expect(
            (topic['tools'] as List).map((t) => t['id']),
            containsAll(['weybig-ads-lab', 'mkt-ad-library']),
          );
          expect(
            (await action(['choose', 'copy-mkt-ad-library']))['message'],
            anyOf(startsWith('Link copied'), startsWith('Could not copy')),
          );
          expect(
            (await action(['choose', 'report-mkt-ad-library']))['message'],
            contains('contact@weybig.com'),
          );
          final topicShot = File('${folder.path}/marketing-topic.png');
          expect((await command(['screenshot', topicShot.path])).exitCode, 0);
          await action(['choose', 'weybig-ads-lab']);
          expect((await action(['state']))['id'], 'ads');
          await action(['back']);
          await action(['back']);
          final marketingShot = File('${folder.path}/marketing.png');
          expect(
            (await command(['screenshot', marketingShot.path])).exitCode,
            0,
          );
          expect(
            ((await action(['state']))['items'] as List).singleWhere(
              (i) => i['id'] == 'ads',
            )['completed'],
            true,
          );
          if (Platform.environment['WEYBIG_CAPTURE_DIR']
              case final String dest) {
            await topicShot.copy('$dest/marketing-topic.png');
            await marketingShot.copy('$dest/marketing.png');
          }
          await action(['choose', 'help']);
          await action(['choose', 'help-resource-empty']);
          final helpShot = File('${folder.path}/help.png');
          expect((await command(['screenshot', helpShot.path])).exitCode, 0);
          if (Platform.environment['WEYBIG_CAPTURE_DIR']
              case final String dest) {
            await helpShot.copy('$dest/help.png');
          }
          await action(['choose', 'learn']);
          for (final lab in ['retrieval', 'automation', 'ads']) {
            await action(['open', lab]);
            await action(['set', 'hypothesis', 'Test the baseline']);
            expect((await command(['save'])).exitCode, isNot(0));
            await action(['set', 'input', 'invalid']);
            expect((await action(['run']))['passed'], false);
            await action([
              'set',
              'input',
              {'retrieval': 'soil', 'automation': '29', 'ads': 'B'}[lab]!,
            ]);
            expect((await action(['run']))['passed'], true);
            await action(['set', 'findings', 'Matches the expected result']);
            await action(['save']);
            final image = File('${folder.path}/$lab.png');
            expect((await command(['screenshot', image.path])).exitCode, 0);
            expect((await image.readAsBytes()).take(8), [
              137,
              80,
              78,
              71,
              13,
              10,
              26,
              10,
            ]);
            if (Platform.environment['WEYBIG_CAPTURE_DIR']
                case final String dest) {
              await image.copy('$dest/$lab.png');
            }
            await action(['back']);
            final saved = await action(['open', lab]);
            expect(saved['hypothesis'], 'Test the baseline');
            expect(saved['findings'], 'Matches the expected result');
            expect(saved['passed'], true);
            await action(['back']);
          }
          await action(['back']); // from Learn the basics to Help
          // A coding agent drives the same app through the MCP server.
          final mcp = await Process.start(
            'python',
            ['tool/weybig_mcp.py'],
            environment: {
              'WEYBIG_CONTROL_TOKEN': token,
              'WEYBIG_CONTROL_PORT': '${server.port}',
            },
          );
          Map<String, dynamic> rpc(int id, String tool, Map args) => {
            'jsonrpc': '2.0',
            'id': id,
            'method': 'tools/call',
            'params': {'name': tool, 'arguments': args},
          };
          for (final message in [
            {
              'jsonrpc': '2.0',
              'id': 1,
              'method': 'initialize',
              'params': {
                'protocolVersion': '2025-06-18',
                'capabilities': {},
                'clientInfo': {'name': 'test', 'version': '1'},
              },
            },
            rpc(2, 'weybig_app_action', {
              'action': 'choose',
              'id': 'marketing',
            }),
            rpc(3, 'weybig_app_state', {}),
            rpc(4, 'weybig_app_screenshot', {}),
          ]) {
            mcp.stdin.writeln(jsonEncode(message));
          }
          await mcp.stdin.close();
          final replies = {
            for (final line
                in await mcp.stdout
                    .transform(utf8.decoder)
                    .transform(const LineSplitter())
                    .toList())
              (jsonDecode(line) as Map)['id']: jsonDecode(line) as Map,
          };
          expect(await mcp.exitCode, 0);
          final viaAgent = jsonDecode(
            replies[2]!['result']['content'][0]['text'],
          );
          expect(viaAgent['screen'], 'marketing');
          expect(viaAgent['items'], hasLength(15));
          expect(
            jsonDecode(replies[3]!['result']['content'][0]['text'])['screen'],
            'marketing',
          );
          expect(replies[4]!['result']['content'][0]['type'], 'image');
        } finally {
          await server.close(force: true);
          await folder.delete(recursive: true);
        }
      });
    },
    timeout: const Timeout(Duration(minutes: 10)),
  );
}
