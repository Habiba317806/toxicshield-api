import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/labels.dart';
import '../core/theme.dart';
import '../state/providers.dart';
import '../widgets/async_view.dart';
import '../widgets/charts.dart';
import '../widgets/common.dart';

/// Design screen 7: statistics and insights.
class StatsScreen extends ConsumerStatefulWidget {
  const StatsScreen({super.key});

  @override
  ConsumerState<StatsScreen> createState() => _StatsScreenState();
}

class _StatsScreenState extends ConsumerState<StatsScreen> {
  int _days = 7;

  @override
  Widget build(BuildContext context) {
    final stats = ref.watch(statsProvider(_days));
    return Scaffold(
      appBar: AppBar(title: const Text('Statistics')),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        SegmentedButton<int>(
          segments: const [
            ButtonSegment(value: 7, label: Text('7 Days')),
            ButtonSegment(value: 30, label: Text('30 Days')),
          ],
          selected: {_days},
          onSelectionChanged: (s) => setState(() => _days = s.first),
        ),
        const SizedBox(height: 14),
        asyncView(stats, (s) {
          final down = s.changePercent <= 0;
          final toxicTotal = s.byLabel.entries.fold<int>(0, (a, e) => a + e.value);
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            SectionCard(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('Toxic comments detected', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
                  Text('${s.totalToxic}', style: const TextStyle(fontSize: 34, fontWeight: FontWeight.w800)),
                  const SizedBox(width: 8),
                  Flexible(
                    child: Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Text('${down ? '↓' : '↑'} ${s.changePercent.abs().round()}% vs previous $_days days',
                          style: TextStyle(color: down ? AppColors.success : AppColors.danger, fontSize: 13)),
                    ),
                  ),
                ]),
                const SizedBox(height: 12),
                DailyLineChart(daily: s.daily),
              ]),
            ),
            const SizedBox(height: 14),
            SectionCard(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('Toxicity by category', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                const SizedBox(height: 8),
                for (final l in kLabels)
                  ScoreBar(
                    label: l.title,
                    value: (s.byLabel[l.id] ?? 0) / (toxicTotal == 0 ? 1 : toxicTotal),
                    color: l.color,
                  ),
              ]),
            ),
            const SizedBox(height: 14),
            const SampleDataBanner(),
          ]);
        }, onRetry: () => ref.invalidate(statsProvider(_days))),
      ]),
    );
  }
}
