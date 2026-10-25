import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../models/models.dart';
import '../state/providers.dart';
import '../widgets/async_view.dart';
import '../widgets/charts.dart';
import '../widgets/common.dart';
import 'comments_screen.dart';

/// Design screen 4: dashboard / overview.
class DashboardScreen extends ConsumerWidget {
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final me = ref.watch(meProvider);
    final stats = ref.watch(statsProvider(7));
    final comments = ref.watch(commentsProvider);
    return Scaffold(
      appBar: AppBar(
        title: const Row(children: [ShieldLogo(size: 30), SizedBox(width: 8), Text('ToxicShield')]),
        actions: [
          IconButton(
            tooltip: 'Settings',
            icon: const Icon(Icons.account_circle_outlined),
            onPressed: () => context.go('/settings'),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(statsProvider(7));
          await ref.read(commentsProvider.notifier).refresh();
        },
        child: ListView(padding: const EdgeInsets.all(16), children: [
          const SampleDataBanner(),
          const SizedBox(height: 14),
          Text('Hello, ${me.value?.name ?? ''}! 👋',
              style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
          const SizedBox(height: 2),
          const Text("Here's a quick overview of your safety.", style: TextStyle(color: AppColors.muted)),
          const SizedBox(height: 14),
          const _PlatformRow(),
          const SizedBox(height: 14),
          asyncView(stats, (s) => _StatsCards(s), onRetry: () => ref.invalidate(statsProvider(7))),
          const SizedBox(height: 14),
          Row(children: [
            const Expanded(child: Text('Recently flagged', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700))),
            TextButton(onPressed: () => context.go('/home/comments'), child: const Text('See all')),
          ]),
          asyncView(comments, (list) => Column(children: [
                for (final c in list.take(3))
                  Padding(padding: const EdgeInsets.only(bottom: 10), child: CommentCard(comment: c, compact: true)),
              ])),
        ]),
      ),
    );
  }
}

class _PlatformRow extends StatelessWidget {
  const _PlatformRow();

  @override
  Widget build(BuildContext context) => const SectionCard(
        padding: EdgeInsets.symmetric(vertical: 12, horizontal: 8),
        child: Row(mainAxisAlignment: MainAxisAlignment.spaceAround, children: [
          _Platform('facebook', 'Connected', true),
          _Platform('instagram', 'Soon', false),
          _Platform('youtube', 'Soon', false),
          _Platform('x', 'Soon', false),
        ]),
      );
}

class _Platform extends StatelessWidget {
  const _Platform(this.platform, this.status, this.on);

  final String platform;
  final String status;
  final bool on;

  @override
  Widget build(BuildContext context) => Column(children: [
        PlatformBadge(platform, size: 42),
        const SizedBox(height: 6),
        Text(status, style: TextStyle(fontSize: 12, color: on ? AppColors.success : AppColors.muted, fontWeight: FontWeight.w600)),
      ]);
}

class _StatsCards extends StatelessWidget {
  const _StatsCards(this.s);

  final StatsSummary s;

  @override
  Widget build(BuildContext context) {
    final down = s.changePercent <= 0;
    return Column(children: [
      SectionCard(
        onTap: () => context.go('/stats'),
        child: Row(children: [
          const ShieldLogo(size: 52),
          const SizedBox(width: 14),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Total toxic comments detected', style: TextStyle(color: AppColors.muted, fontSize: 13.5)),
              Text('${s.totalToxic}', style: const TextStyle(fontSize: 34, fontWeight: FontWeight.w800)),
              Row(children: [
                Icon(down ? Icons.arrow_downward : Icons.arrow_upward, size: 15,
                    color: down ? AppColors.success : AppColors.danger),
                Flexible(
                  child: Text(' ${s.changePercent.abs().round()}% than last week',
                      style: TextStyle(fontSize: 13, color: down ? AppColors.success : AppColors.danger)),
                ),
              ]),
            ]),
          ),
        ]),
      ),
      const SizedBox(height: 14),
      SectionCard(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('Toxicity breakdown', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
          const SizedBox(height: 12),
          CategoryDonut(byLabel: s.byLabel),
        ]),
      ),
    ]);
  }
}
