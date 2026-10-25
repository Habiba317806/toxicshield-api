import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/labels.dart';
import '../core/theme.dart';
import '../core/time_ago.dart';
import '../state/providers.dart';
import '../widgets/async_view.dart';
import '../widgets/common.dart';
import 'comments_screen.dart';

/// Design screen 6: one comment, why it was flagged, and the hide action.
class CommentDetailScreen extends ConsumerWidget {
  const CommentDetailScreen({super.key, required this.commentId});

  final String commentId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final comments = ref.watch(commentsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Comment Details')),
      body: asyncView(comments, (list) {
        final c = list.where((x) => x.id == commentId).firstOrNull;
        if (c == null) return const Center(child: Text('This comment is no longer available.'));
        final label = labelFor(c.label);
        final scores = c.scores.entries.toList()..sort((a, b) => b.value.compareTo(a.value));
        return ListView(padding: const EdgeInsets.all(16), children: [
          SectionCard(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                PlatformBadge(c.platform, size: 40),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('Facebook  •  ${c.pageName}', style: const TextStyle(fontWeight: FontWeight.w700)),
                    Text('@${c.author}  •  ${timeAgo(c.createdAt)}',
                        style: const TextStyle(color: AppColors.muted, fontSize: 13)),
                  ]),
                ),
                StatusChip(hidden: c.isHidden),
              ]),
              const SizedBox(height: 14),
              Text(c.message, style: const TextStyle(fontSize: 18, height: 1.35)),
              const SizedBox(height: 14),
              LabelChip(c.label, confidence: c.confidence),
            ]),
          ),
          const SizedBox(height: 14),
          SectionCard(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Why is this toxic?', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              Text(label.why, style: const TextStyle(color: AppColors.muted, fontSize: 14.5)),
              const SizedBox(height: 4),
              Text('The model is ${(c.confidence * 100).round()}% sure this is ${label.title}.',
                  style: const TextStyle(color: AppColors.muted, fontSize: 14.5)),
            ]),
          ),
          const SizedBox(height: 14),
          SectionCard(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Model scores', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              for (final s in scores) ScoreBar(label: labelFor(s.key).title, value: s.value, color: labelFor(s.key).color),
            ]),
          ),
          const SizedBox(height: 18),
          HideButton(comment: c, large: true),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            onPressed: () => ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Opening Facebook is connected in a later step.'))),
            icon: const Icon(Icons.open_in_new, size: 18),
            label: const Text('View on Facebook'),
          ),
          const SizedBox(height: 14),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: AppColors.violetSoft, borderRadius: BorderRadius.circular(12)),
            child: const Row(children: [
              Icon(Icons.info_outline, size: 18, color: AppColors.violet),
              SizedBox(width: 8),
              Expanded(
                child: Text('Hiding acts on Facebook itself, not just in this app. '
                    'The author and their friends still see their own comment.',
                    style: TextStyle(fontSize: 13)),
              ),
            ]),
          ),
        ]);
      }),
    );
  }
}
