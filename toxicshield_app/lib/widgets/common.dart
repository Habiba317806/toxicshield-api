import 'package:flutter/material.dart';

import '../core/labels.dart';
import '../core/theme.dart';

/// The violet shield with a "T", used as the app's logo.
class ShieldLogo extends StatelessWidget {
  const ShieldLogo({super.key, this.size = 96});

  final double size;

  @override
  Widget build(BuildContext context) => Semantics(
        label: 'ToxicShield logo',
        child: SizedBox(
          width: size,
          height: size,
          child: Stack(alignment: Alignment.center, children: [
            Icon(Icons.shield, size: size, color: AppColors.violet),
            Padding(
              padding: EdgeInsets.only(bottom: size * 0.08),
              child: Text('T',
                  style: TextStyle(color: Colors.white, fontSize: size * 0.42, fontWeight: FontWeight.w800)),
            ),
          ]),
        ),
      );
}

/// Coloured pill showing a category, e.g. "Death Threat".
class LabelChip extends StatelessWidget {
  const LabelChip(this.labelId, {super.key, this.confidence});

  final String labelId;
  final double? confidence;

  @override
  Widget build(BuildContext context) {
    final l = labelFor(labelId);
    final text = confidence == null ? l.title : '${l.title}  ${(confidence! * 100).toStringAsFixed(0)}%';
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(color: l.color.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(20)),
      child: Text(text, style: TextStyle(color: l.color, fontWeight: FontWeight.w700, fontSize: 12.5)),
    );
  }
}

/// "Hidden" / "Visible" status pill.
class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.hidden});

  final bool hidden;

  @override
  Widget build(BuildContext context) {
    final color = hidden ? AppColors.danger : AppColors.muted;
    return Row(mainAxisSize: MainAxisSize.min, children: [
      Icon(hidden ? Icons.visibility_off_outlined : Icons.visibility_outlined, size: 15, color: color),
      const SizedBox(width: 4),
      Text(hidden ? 'Hidden' : 'Visible', style: TextStyle(color: color, fontSize: 12.5, fontWeight: FontWeight.w600)),
    ]);
  }
}

/// White rounded card with padding.
class SectionCard extends StatelessWidget {
  const SectionCard({super.key, required this.child, this.padding = const EdgeInsets.all(16), this.onTap});

  final Widget child;
  final EdgeInsets padding;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(onTap: onTap, child: Padding(padding: padding, child: child)),
      );
}

/// Small round platform badge (Facebook, YouTube, X, Instagram).
class PlatformBadge extends StatelessWidget {
  const PlatformBadge(this.platform, {super.key, this.size = 40});

  final String platform;
  final double size;

  static const _info = {
    'facebook': (Icons.facebook, Color(0xFF1877F2), 'Facebook'),
    'youtube': (Icons.smart_display, Color(0xFFFF0000), 'YouTube'),
    'x': (Icons.close, Color(0xFF111111), 'X'),
    'instagram': (Icons.camera_alt_outlined, Color(0xFFD6249F), 'Instagram'),
  };

  @override
  Widget build(BuildContext context) {
    final (icon, color, name) = _info[platform] ?? _info['facebook']!;
    return Semantics(
      label: name,
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(color: color.withValues(alpha: 0.12), shape: BoxShape.circle),
        child: Icon(icon, color: color, size: size * 0.55),
      ),
    );
  }
}

/// Labelled horizontal bar for a score or a share (0..1).
class ScoreBar extends StatelessWidget {
  const ScoreBar({super.key, required this.label, required this.value, required this.color, this.trailing});

  final String label;
  final double value;
  final Color color;
  final String? trailing;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: Row(children: [
          SizedBox(width: 116, child: Text(label, style: const TextStyle(fontSize: 13.5), overflow: TextOverflow.ellipsis)),
          Expanded(
            child: ClipRRect(
              borderRadius: BorderRadius.circular(6),
              child: LinearProgressIndicator(
                value: value.clamp(0, 1),
                minHeight: 10,
                color: color,
                backgroundColor: AppColors.line,
              ),
            ),
          ),
          SizedBox(
            width: 46,
            child: Text(trailing ?? '${(value * 100).round()}%',
                textAlign: TextAlign.right, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
          ),
        ]),
      );
}

/// Small banner so nobody mistakes the sample data for real moderation results.
class SampleDataBanner extends StatelessWidget {
  const SampleDataBanner({super.key});

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(color: const Color(0xFFFFF4D6), borderRadius: BorderRadius.circular(10)),
        child: const Row(children: [
          Icon(Icons.info_outline, size: 18, color: Color(0xFF8A6100)),
          SizedBox(width: 8),
          Expanded(
            child: Text('Sample data - the real server is connected in a later step.',
                style: TextStyle(fontSize: 12.5, color: Color(0xFF8A6100))),
          ),
        ]),
      );
}
