import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../core/labels.dart';
import '../core/theme.dart';
import '../models/models.dart';

/// Donut of comments per category with a legend (Dashboard "Toxicity Breakdown").
class CategoryDonut extends StatelessWidget {
  const CategoryDonut({super.key, required this.byLabel});

  final Map<String, int> byLabel;

  @override
  Widget build(BuildContext context) {
    final total = byLabel.values.fold<int>(0, (a, b) => a + b);
    final entries = kLabels.where((l) => (byLabel[l.id] ?? 0) > 0).toList();
    return Row(children: [
      SizedBox(
        width: 130,
        height: 130,
        child: PieChart(PieChartData(
          sectionsSpace: 2,
          centerSpaceRadius: 36,
          startDegreeOffset: -90,
          sections: [
            for (final l in entries)
              PieChartSectionData(value: byLabel[l.id]!.toDouble(), color: l.color, radius: 24, showTitle: false),
          ],
        )),
      ),
      const SizedBox(width: 16),
      Expanded(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          for (final l in entries)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 3),
              child: Row(children: [
                Container(width: 10, height: 10, decoration: BoxDecoration(color: l.color, shape: BoxShape.circle)),
                const SizedBox(width: 8),
                Expanded(child: Text(l.title, style: const TextStyle(fontSize: 13))),
                Text('${(byLabel[l.id]! / (total == 0 ? 1 : total) * 100).round()}%',
                    style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
              ]),
            ),
        ]),
      ),
    ]);
  }
}

/// Toxic comments per day (Statistics screen).
class DailyLineChart extends StatelessWidget {
  const DailyLineChart({super.key, required this.daily});

  final List<DailyCount> daily;

  @override
  Widget build(BuildContext context) {
    final maxY = daily.fold<int>(0, (m, d) => d.count > m ? d.count : m).toDouble();
    final step = daily.length <= 7 ? 1 : (daily.length / 6).ceil();
    return SizedBox(
      height: 190,
      child: LineChart(LineChartData(
        minY: 0,
        maxY: (maxY + 2).ceilToDouble(),
        gridData: FlGridData(
          drawVerticalLine: false,
          getDrawingHorizontalLine: (_) => const FlLine(color: AppColors.line, strokeWidth: 1),
        ),
        borderData: FlBorderData(show: false),
        titlesData: FlTitlesData(
          topTitles: const AxisTitles(),
          rightTitles: const AxisTitles(),
          leftTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 28,
              interval: maxY > 8 ? 4 : 2,
              getTitlesWidget: (v, meta) => Text(v.toInt().toString(),
                  style: const TextStyle(fontSize: 11, color: AppColors.muted)),
            ),
          ),
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 24,
              interval: 1,
              getTitlesWidget: (v, meta) {
                final i = v.toInt();
                if (i < 0 || i >= daily.length || i % step != 0) return const SizedBox.shrink();
                return Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(DateFormat('d MMM').format(daily[i].day),
                      style: const TextStyle(fontSize: 10.5, color: AppColors.muted)),
                );
              },
            ),
          ),
        ),
        lineBarsData: [
          LineChartBarData(
            spots: [for (var i = 0; i < daily.length; i++) FlSpot(i.toDouble(), daily[i].count.toDouble())],
            isCurved: true,
            preventCurveOverShooting: true,
            color: AppColors.violet,
            barWidth: 3,
            dotData: FlDotData(show: daily.length <= 14),
            belowBarData: BarAreaData(show: true, color: AppColors.violet.withValues(alpha: 0.12)),
          ),
        ],
      )),
    );
  }
}
