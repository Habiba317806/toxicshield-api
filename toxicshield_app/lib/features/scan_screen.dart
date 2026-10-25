import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/labels.dart';
import '../core/theme.dart';
import '../models/models.dart';
import '../state/providers.dart';
import '../widgets/common.dart';

/// Extra screen: paste any text and see what the model says.
class ScanScreen extends ConsumerStatefulWidget {
  const ScanScreen({super.key});

  @override
  ConsumerState<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends ConsumerState<ScanScreen> {
  final _text = TextEditingController();
  Prediction? _result;
  bool _busy = false;

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  Future<void> _scan() async {
    final text = _text.text.trim();
    if (text.isEmpty) return;
    FocusScope.of(context).unfocus();
    setState(() => _busy = true);
    try {
      final r = await ref.read(repositoryProvider).scan(text);
      if (mounted) setState(() => _result = r);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Scan a comment')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const Text('Paste or type any comment to check it with the ToxicShield model.',
              style: TextStyle(color: AppColors.muted)),
          const SizedBox(height: 12),
          TextField(
            controller: _text,
            minLines: 3,
            maxLines: 6,
            textInputAction: TextInputAction.newline,
            decoration: InputDecoration(
              hintText: 'e.g. "I will find you and hurt you"',
              filled: true,
              fillColor: Colors.white,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none),
            ),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: _busy ? null : _scan,
            icon: _busy
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.search),
            label: const Text('Check comment'),
          ),
          if (_result != null) ...[
            const SizedBox(height: 18),
            _ResultCard(_result!),
            const SizedBox(height: 12),
            const SampleDataBanner(),
          ],
        ]),
      );
}

class _ResultCard extends StatelessWidget {
  const _ResultCard(this.r);

  final Prediction r;

  @override
  Widget build(BuildContext context) {
    final l = labelFor(r.label);
    final scores = r.scores.entries.toList()..sort((a, b) => b.value.compareTo(a.value));
    return SectionCard(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(r.isToxic ? Icons.warning_amber_rounded : Icons.check_circle, color: l.color, size: 30),
          const SizedBox(width: 10),
          Expanded(
            child: Text(r.isToxic ? 'Toxic: ${l.title}' : 'Looks fine',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: l.color)),
          ),
          Text('${(r.confidence * 100).round()}%', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
        ]),
        const SizedBox(height: 6),
        Text(r.isToxic && r.confidence >= 0.8
            ? 'On a protected Page this comment would be hidden.'
            : 'On a protected Page this comment would stay visible.',
            style: const TextStyle(color: AppColors.muted)),
        const SizedBox(height: 10),
        for (final s in scores) ScoreBar(label: labelFor(s.key).title, value: s.value, color: labelFor(s.key).color),
      ]),
    );
  }
}
