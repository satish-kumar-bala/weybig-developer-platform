import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

const ink = Color(0xff123e3c);
const paper = Color(0xfffaf8f2);
const lime = Color(0xffd5ef83);
const purple = Color(0xff433566);

const berry = Color(0xff6b2453);

const subjectIcons = <String, IconData>{
  'agents': Icons.hub_outlined,
  'robotics': Icons.precision_manufacturing_outlined,
  'automation': Icons.bolt_outlined,
  'software': Icons.code,
  'blockchain': Icons.link,
  'aviation': Icons.flight_outlined,
  'space': Icons.public,
  'energy': Icons.wb_sunny_outlined,
  'agriculture': Icons.eco_outlined,
  'electronics': Icons.memory,
  'vision': Icons.center_focus_strong,
  'security': Icons.shield_outlined,
  'science': Icons.science_outlined,
  'business': Icons.storefront_outlined,
  'social': Icons.forum_outlined,
  'content': Icons.movie_creation_outlined,
  'ads': Icons.ads_click,
  'seo': Icons.travel_explore,
  'email': Icons.mail_outline,
  'crm': Icons.contacts_outlined,
  'analytics': Icons.insights,
  'landing': Icons.web_outlined,
  'referrals': Icons.share_outlined,
  'research': Icons.manage_search,
  'offline': Icons.qr_code_2,
};
const accents = [
  Color(0xffdbedb3),
  Color(0xffe9dafa),
  Color(0xffffddbe),
  Color(0xffc5e7ea),
];

class PageBanner extends StatelessWidget {
  const PageBanner(
    this.title,
    this.caption,
    this.icon, {
    super.key,
    this.dark = ink,
  });
  final String title, caption;
  final IconData icon;
  final Color dark;
  @override
  Widget build(BuildContext context) => Container(
    decoration: BoxDecoration(
      color: dark,
      borderRadius: BorderRadius.circular(24),
    ),
    padding: const EdgeInsets.all(20),
    child: Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontSize: 29,
                  height: 1.06,
                  fontWeight: FontWeight.w800,
                  color: Colors.white,
                  letterSpacing: -1,
                ),
              ),
              const SizedBox(height: 9),
              Text(
                caption,
                style: const TextStyle(
                  color: Colors.white,
                  height: 1.4,
                  fontSize: 14,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(width: 12),
        Transform.rotate(
          angle: -0.12,
          child: Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: lime,
              borderRadius: BorderRadius.circular(18),
            ),
            child: Icon(icon, size: 32, color: ink),
          ),
        ),
      ],
    ),
  );
}

class WorkControls extends StatefulWidget {
  const WorkControls({
    super.key,
    required this.prefs,
    required this.id,
    required this.title,
    required this.checkpoint,
    required this.refresh,
    required this.clear,
  });
  final SharedPreferences prefs;
  final String id, title;
  final Future<void> Function() checkpoint, clear;
  final VoidCallback refresh;
  @override
  State<WorkControls> createState() => _WorkControlsState();
}

class _WorkControlsState extends State<WorkControls> {
  bool busy = false;
  Future<void> apply(bool deleting) async {
    if (busy) return;
    if (deleting) {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          title: const Text('Delete saved work?'),
          content: Text(
            'Clear your local progress for ${widget.title}? This cannot be undone.',
          ),
          actions: [
            TextButton(
              key: const ValueKey('pick-cancel'),
              onPressed: () => Navigator.pop(c, false),
              child: const Text('Keep work'),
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
    }
    setState(() => busy = true);
    try {
      final key = 'paused.${widget.id}';
      if (deleting) {
        await widget.clear();
        if (!await widget.prefs.remove(key)) throw StateError('remove');
      } else if (widget.prefs.getBool(key) == true) {
        if (!await widget.prefs.remove(key)) throw StateError('resume');
      } else {
        await widget.checkpoint();
        if (!await widget.prefs.setBool(key, true)) throw StateError('pause');
      }
      if (mounted) widget.refresh();
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Could not update saved work. Please retry.'),
          ),
        );
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final paused = widget.prefs.getBool('paused.${widget.id}') == true;
    return Wrap(
      spacing: 8,
      children: [
        OutlinedButton.icon(
          key: ValueKey(paused ? 'pick-resume' : 'pick-pause'),
          onPressed: busy ? null : () => apply(false),
          icon: Icon(paused ? Icons.play_arrow : Icons.pause),
          label: Text(paused ? 'Resume' : 'Pause'),
        ),
        TextButton(
          key: const ValueKey('pick-delete'),
          onPressed: busy ? null : () => apply(true),
          child: const Text('Delete saved work'),
        ),
      ],
    );
  }
}
