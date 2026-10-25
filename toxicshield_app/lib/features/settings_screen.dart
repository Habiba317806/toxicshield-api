import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/labels.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../state/providers.dart';
import '../widgets/async_view.dart';
import '../widgets/common.dart';

/// Design screen 8: settings, connected Pages and moderation rules.
class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final me = ref.watch(meProvider);
    final pages = ref.watch(pagesProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        SectionCard(
          child: Row(children: [
            CircleAvatar(
              radius: 28,
              backgroundColor: AppColors.violetSoft,
              child: Text((me.value?.name ?? '?').characters.first,
                  style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700, color: AppColors.violet)),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(me.value?.name ?? '', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                const Text('Logged in with Facebook', style: TextStyle(color: AppColors.muted, fontSize: 13)),
              ]),
            ),
          ]),
        ),
        const SizedBox(height: 18),
        const Text('Protected Pages', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        asyncView(pages, (list) => Column(children: [
              for (final p in list) Padding(padding: const EdgeInsets.only(bottom: 12), child: PageSettingsCard(page: p)),
            ]), onRetry: () => ref.invalidate(pagesProvider)),
        const SizedBox(height: 6),
        SectionCard(
          padding: EdgeInsets.zero,
          child: Column(children: [
            _tile(Icons.link, 'Connected accounts', onTap: () => context.go('/settings/connect')),
            const Divider(height: 1),
            _tile(Icons.privacy_tip_outlined, 'Privacy & Security',
                onTap: () => _info(context, 'Privacy',
                    'Page tokens are stored encrypted on the server and never sent to this phone. '
                    'The full policy is at toxicshield-api.onrender.com/privacy.')),
            const Divider(height: 1),
            _tile(Icons.info_outline, 'About ToxicShield',
                onTap: () => _info(context, 'About ToxicShield',
                    'A student project: a fine-tuned DistilBERT model that detects six kinds of hate comments '
                    'and hides them on your Facebook Page.')),
            const Divider(height: 1),
            _tile(Icons.logout, 'Log out', color: AppColors.danger, onTap: () {
              ref.read(loggedInProvider.notifier).logOut();
              context.go('/welcome');
            }),
          ]),
        ),
      ]),
    );
  }

  Widget _tile(IconData icon, String text, {required VoidCallback onTap, Color? color}) => ListTile(
        leading: Icon(icon, color: color ?? AppColors.ink),
        title: Text(text, style: TextStyle(color: color, fontWeight: FontWeight.w500)),
        trailing: color == null ? const Icon(Icons.chevron_right) : null,
        onTap: onTap,
      );

  void _info(BuildContext context, String title, String text) => showDialog<void>(
        context: context,
        builder: (_) => AlertDialog(
          title: Text(title),
          content: Text(text),
          actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('OK'))],
        ),
      );
}

/// Safe mode, confidence threshold, categories to hide and Hide/Delete for one Page.
class PageSettingsCard extends ConsumerWidget {
  const PageSettingsCard({super.key, required this.page});

  final ConnectedPage page;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    void save(ConnectedPage p) => ref.read(pagesProvider.notifier).save(p);
    final allSelected = page.hideLabels.isEmpty;
    return SectionCard(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          const PlatformBadge('facebook', size: 36),
          const SizedBox(width: 10),
          Expanded(child: Text(page.name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700))),
        ]),
        const SizedBox(height: 6),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text('Hide toxic comments automatically'),
          subtitle: Text(page.dryRun ? 'Safe mode: comments are only logged' : 'On: toxic comments are hidden'),
          value: !page.dryRun,
          onChanged: (on) => save(page.copyWith(dryRun: !on)),
        ),
        Text('Only hide when the model is at least ${(page.threshold * 100).round()}% sure',
            style: const TextStyle(fontSize: 14)),
        Slider(
          value: page.threshold,
          min: 0.5,
          max: 0.95,
          divisions: 9,
          label: '${(page.threshold * 100).round()}%',
          onChanged: (v) => save(page.copyWith(threshold: v)),
        ),
        const Text('Categories to hide', style: TextStyle(fontSize: 14)),
        const SizedBox(height: 6),
        Wrap(spacing: 8, runSpacing: 6, children: [
          for (final l in kToxicLabels)
            FilterChip(
              label: Text(l.title),
              selected: allSelected || page.hideLabels.contains(l.id),
              selectedColor: l.color.withValues(alpha: 0.15),
              checkmarkColor: l.color,
              onSelected: (on) {
                final current = allSelected ? kToxicLabels.map((x) => x.id).toList() : List.of(page.hideLabels);
                on ? current.add(l.id) : current.remove(l.id);
                // all selected is stored as an empty list (= every toxic category)
                save(page.copyWith(hideLabels: current.length == kToxicLabels.length ? const [] : current));
              },
            ),
        ]),
        const SizedBox(height: 12),
        const Text('What to do with toxic comments', style: TextStyle(fontSize: 14)),
        const SizedBox(height: 6),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'hide', label: Text('Hide'), icon: Icon(Icons.visibility_off_outlined)),
            ButtonSegment(value: 'delete', label: Text('Delete'), icon: Icon(Icons.delete_outline)),
          ],
          selected: {page.action},
          onSelectionChanged: (s) => save(page.copyWith(action: s.first)),
        ),
        if (page.action == 'delete')
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text('Deleted comments cannot be restored. Hide can be undone.',
                style: TextStyle(color: AppColors.danger, fontSize: 12.5)),
          ),
      ]),
    );
  }
}
