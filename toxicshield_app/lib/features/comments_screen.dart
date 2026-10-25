import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/labels.dart';
import '../core/theme.dart';
import '../core/time_ago.dart';
import '../models/models.dart';
import '../state/providers.dart';
import '../widgets/async_view.dart';
import '../widgets/common.dart';

/// Design screen 5: list of flagged comments with category filters.
class CommentsScreen extends ConsumerStatefulWidget {
  const CommentsScreen({super.key});

  @override
  ConsumerState<CommentsScreen> createState() => _CommentsScreenState();
}

class _CommentsScreenState extends ConsumerState<CommentsScreen> {
  String? _filter; // null = all categories

  @override
  Widget build(BuildContext context) {
    final comments = ref.watch(commentsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Flagged Comments')),
      body: Column(children: [
        SizedBox(
          height: 56,
          child: ListView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            children: [
              _filterChip('All', null),
              for (final l in kToxicLabels) _filterChip(l.title, l.id),
            ],
          ),
        ),
        Expanded(
          child: asyncView(comments, (list) {
            final shown = _filter == null ? list : list.where((c) => c.label == _filter).toList();
            if (shown.isEmpty) {
              return const Center(child: Text('No flagged comments here 🎉', style: TextStyle(color: AppColors.muted)));
            }
            return RefreshIndicator(
              onRefresh: () => ref.read(commentsProvider.notifier).refresh(),
              child: ListView.separated(
                padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
                itemCount: shown.length,
                separatorBuilder: (_, _) => const SizedBox(height: 10),
                itemBuilder: (_, i) => CommentCard(comment: shown[i]),
              ),
            );
          }, onRetry: () => ref.invalidate(commentsProvider)),
        ),
      ]),
    );
  }

  Widget _filterChip(String text, String? id) => Padding(
        padding: const EdgeInsets.only(right: 8),
        child: ChoiceChip(
          label: Text(text),
          selected: _filter == id,
          selectedColor: AppColors.violetSoft,
          onSelected: (_) => setState(() => _filter = id),
        ),
      );
}

/// One flagged comment: author, text, category, status, and the Hide/Unhide button.
class CommentCard extends ConsumerWidget {
  const CommentCard({super.key, required this.comment, this.compact = false});

  final FlaggedComment comment;
  final bool compact;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final c = comment;
    return SectionCard(
      onTap: () => context.go('/home/comments/${c.id}'),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          PlatformBadge(c.platform, size: 34),
          const SizedBox(width: 10),
          Expanded(
            child: Text.rich(TextSpan(children: [
              TextSpan(text: '@${c.author}', style: const TextStyle(fontWeight: FontWeight.w700)),
              TextSpan(text: '   ${timeAgo(c.createdAt)}', style: const TextStyle(color: AppColors.muted, fontSize: 12.5)),
            ])),
          ),
          StatusChip(hidden: c.isHidden),
        ]),
        const SizedBox(height: 10),
        Text(c.message, maxLines: compact ? 2 : 4, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 15)),
        const SizedBox(height: 12),
        // Wraps onto two lines on narrow phones instead of overflowing.
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: 8,
          runSpacing: 8,
          children: [
            LabelChip(c.label, confidence: compact ? null : c.confidence),
            if (!compact) HideButton(comment: c),
          ],
        ),
      ]),
    );
  }
}

/// "Hide on Facebook" / "Unhide" with a short confirmation message.
class HideButton extends ConsumerStatefulWidget {
  const HideButton({super.key, required this.comment, this.large = false});

  final FlaggedComment comment;
  final bool large;

  @override
  ConsumerState<HideButton> createState() => _HideButtonState();
}

class _HideButtonState extends ConsumerState<HideButton> {
  bool _busy = false;

  Future<void> _toggle() async {
    final hide = !widget.comment.isHidden;
    setState(() => _busy = true);
    try {
      await ref.read(commentsProvider.notifier).setHidden(widget.comment.id, hide);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(hide ? 'Comment hidden on Facebook' : 'Comment visible again on Facebook')));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final hidden = widget.comment.isHidden;
    final label = hidden ? 'Unhide' : 'Hide on Facebook';
    final icon = _busy
        ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
        : Icon(hidden ? Icons.visibility_outlined : Icons.visibility_off_outlined, size: 18);
    if (widget.large) {
      return hidden
          ? OutlinedButton.icon(onPressed: _busy ? null : _toggle, icon: icon, label: Text(label))
          : FilledButton.icon(
              style: FilledButton.styleFrom(backgroundColor: AppColors.danger),
              onPressed: _busy ? null : _toggle,
              icon: icon,
              label: Text(label));
    }
    return OutlinedButton.icon(
      style: OutlinedButton.styleFrom(minimumSize: const Size(0, 36), padding: const EdgeInsets.symmetric(horizontal: 12)),
      onPressed: _busy ? null : _toggle,
      icon: icon,
      label: Text(label, style: const TextStyle(fontSize: 13)),
    );
  }
}
