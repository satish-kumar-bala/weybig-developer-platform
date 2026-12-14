import 'dart:convert';
import 'package:weybig_developer/workshop.dart';
import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:weybig_developer/main.dart';
import 'package:weybig_developer/catalog.dart';
import 'package:weybig_developer/account.dart';

final frameKey = GlobalKey();
Widget controlledApp() =>
    RepaintBoundary(key: frameKey, child: const PilotApp());

class ScreenControls {
  ScreenControls(this.driver);
  final WidgetController driver;
  Finder field(String name) => find.byKey(ValueKey(name));

  Future<void> tap(Finder target) async {
    if (target.evaluate().length != 1) {
      throw StateError('Control unavailable on this screen');
    }
    await driver.ensureVisible(target);
    await driver.pump();
    await driver.tap(target);
    await driver.pumpAndSettle();
  }

  Map<String, dynamic> state() {
    if (find.byType(AlertDialog).evaluate().isNotEmpty) {
      return {
        'screen': 'confirm-delete',
        'actions': ['confirm', 'cancel'],
      };
    }
    final labPage = find.byType(Workshop);
    if (labPage.evaluate().isNotEmpty) {
      return driver.state<WorkshopState>(labPage).snapshot();
    }
    final account = find.byType(AccountPage);
    if (account.evaluate().isNotEmpty) {
      return driver.state<AccountPageState>(account).snapshot();
    }
    final catalog = find.byType(CatalogPage);
    if (catalog.evaluate().isNotEmpty) {
      return driver.state<CatalogPageState>(catalog).snapshot();
    }
    final page = find.byType(Experiment);
    if (page.evaluate().isEmpty) {
      return {
        'screen': 'studio',
        'sections': sections,
        'exercises': [
          for (final lab in Lab.values)
            if (field('open-${lab.name}').evaluate().isNotEmpty)
              {
                'id': lab.name,
                'title': lab.title,
                'track': lab.track,
                'saved':
                    (driver.widget<ListTile>(field('open-${lab.name}')).trailing
                            as Icon)
                        .icon ==
                    Icons.bookmark,
              },
        ],
        'canRetry': find.text('Retry opening notebook').evaluate().isNotEmpty,
      };
    }
    return {
      'screen': 'experiment',
      'paused': field('pick-resume').evaluate().isNotEmpty,
      'id': driver.widget<Experiment>(page).lab.name,
      for (final key in ['hypothesis', 'input', 'findings'])
        if (field(key).evaluate().isNotEmpty)
          key: driver.widget<TextField>(field(key)).controller!.text,
      if (field('output').evaluate().isNotEmpty) ...{
        'output': driver.widget<SelectableText>(field('output')).data,
        'passed':
            driver.widget<Text>(field('verdict')).data ==
            'Acceptance check passed',
      },
    };
  }

  Future<Object> act(String name, Map<String, dynamic> args) async {
    switch (name) {
      case 'state':
        break;
      case 'choose':
        final id = args['id'];
        if (const {'basics', 'hackathons', 'marketing'}.contains(id)) {
          await tap(
            field(id == 'hackathons' ? 'pick-challenges' : 'pick-basics'),
          );
          await tap(
            field(
              id == 'marketing'
                  ? 'pick-group-marketing'
                  : 'pick-group-technical',
            ),
          );
        } else if (id == 'learn' && field('pick-learn').evaluate().isEmpty) {
          await tap(field('pick-basics'));
        } else if (id == 'automation' && state()['screen'] == 'hackathons') {
          await tap(field('pick-practice'));
        } else {
          await tap(field('pick-$id'));
        }
      case 'open':
        if (!Lab.values.any((l) => l.name == args['id'])) {
          throw const FormatException('Unknown exercise');
        }
        await tap(field('open-${args["id"]}'));
      case 'set':
        final key = args['field'], value = args['value'];
        if (![
                  'hypothesis',
                  'input',
                  'findings',
                  'evidence',
                  'email',
                  'code',
                  'agent-code',
                  // 14-Dec-2026: competitions (a submission, its link, AI use, an appeal)
                  // and a timed round's typed answers (answer-<question id>).
                  'submission',
                  'link',
                  'ai-use',
                  'appeal',
                ].contains(key) &&
                !(key is String && key.startsWith('answer-')) ||
            value is! String) {
          throw const FormatException('Expected field and text value');
        }
        final target = field(key as String);
        await tap(target);
        final editable = driver.state<EditableTextState>(
          find.descendant(of: target, matching: find.byType(EditableText)),
        );
        editable.updateEditingValue(
          TextEditingValue(
            text: value,
            selection: TextSelection.collapsed(offset: value.length),
          ),
        );
        await driver.pumpAndSettle();
      case 'run':
      case 'back':
        await tap(field(name));
      case 'save':
        await tap(field(name));
        for (
          var i = 0;
          i < 50 &&
              driver.widget<OutlinedButton>(field('save')).onPressed == null;
          i++
        ) {
          await driver.pump(const Duration(milliseconds: 100));
        }
        if (find.text('Experiment saved on this phone.').evaluate().isEmpty ||
            find.text('Could not save. Please retry.').evaluate().isNotEmpty) {
          throw StateError('Save was not confirmed');
        }
      case 'retry':
        await tap(find.text('Retry opening notebook'));
      default:
        throw const FormatException('Unknown action');
    }
    return state();
  }

  Future<List<int>> screenshot() async {
    await driver.pump();
    final boundary =
        frameKey.currentContext!.findRenderObject() as RenderRepaintBoundary;
    final image = await boundary.toImage(
      pixelRatio: View.of(frameKey.currentContext!).devicePixelRatio,
    );
    try {
      return (await image.toByteData(
        format: ui.ImageByteFormat.png,
      ))!.buffer.asUint8List();
    } finally {
      image.dispose();
    }
  }
}

Future<HttpServer> serveControls(
  ScreenControls ui,
  String token, {
  int port = 8778,
}) async {
  if (token.length < 16) {
    throw ArgumentError('Provide a control token of at least 16 characters');
  }
  final server = await HttpServer.bind(InternetAddress.loopbackIPv4, port);
  bool busy = false;
  server.listen((request) async {
    final response = request.response;
    response.headers.contentType = ContentType.json;
    bool acquired = false;
    try {
      if (request.headers.value('authorization') != 'Bearer $token') {
        response.statusCode = 401;
        response.write(jsonEncode({'error': 'Unauthorized'}));
      } else if (busy) {
        response.statusCode = 409;
        response.write(jsonEncode({'error': 'Another action is in progress'}));
      } else {
        acquired = busy = true;
        if (request.method == 'GET' && request.uri.path == '/v1/screenshot') {
          final bytes = await ui.screenshot();
          response.headers.contentType = ContentType('image', 'png');
          response.add(bytes);
        } else if (request.method == 'GET' && request.uri.path == '/v1/state') {
          response.write(jsonEncode(ui.state()));
        } else if (request.method == 'POST' &&
            request.uri.path == '/v1/action') {
          final body = jsonDecode(await utf8.decoder.bind(request).join());
          if (body is! Map<String, dynamic> || body['action'] is! String) {
            throw const FormatException('Expected JSON action');
          }
          response.write(jsonEncode(await ui.act(body['action'], body)));
        } else {
          response.statusCode = 404;
          response.write(jsonEncode({'error': 'Unknown endpoint'}));
        }
      }
    } on FormatException catch (e) {
      response.statusCode = 400;
      response.write(jsonEncode({'error': e.message}));
    } on StateError catch (e) {
      response.statusCode = 409;
      response.write(jsonEncode({'error': e.message}));
    } catch (e) {
      response.statusCode = 500;
      response.write(jsonEncode({'error': e.toString()}));
    } finally {
      if (acquired) busy = false;
      await response.close();
    }
  });
  return server;
}
