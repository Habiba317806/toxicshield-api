import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../state/providers.dart';
import '../widgets/async_view.dart';
import '../widgets/common.dart';

/// Design screen 3: connect social media accounts.
class ConnectScreen extends ConsumerWidget {
  const ConnectScreen({super.key, this.fromSettings = false});

  final bool fromSettings;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final pages = ref.watch(pagesProvider);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Connect Social Media'),
        automaticallyImplyLeading: fromSettings,
      ),
      body: asyncView(pages, (list) => ListView(padding: const EdgeInsets.all(16), children: [
            const Text('Link your accounts to scan for toxic comments and keep your online space safe.',
                style: TextStyle(color: AppColors.muted, fontSize: 15)),
            const SizedBox(height: 16),
            _PlatformTile(
              platform: 'facebook',
              name: 'Facebook',
              status: list.isEmpty ? 'Not connected' : 'Connected  •  ${list.map((p) => p.name).join(', ')}',
              connected: list.isNotEmpty,
              onTap: () => ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
                  content: Text('Choosing Pages opens the Facebook login (connected in a later step).'))),
            ),
            const _PlatformTile(platform: 'instagram', name: 'Instagram', status: 'Coming soon'),
            const _PlatformTile(platform: 'youtube', name: 'YouTube', status: 'Coming soon'),
            const _PlatformTile(platform: 'x', name: 'X (Twitter)', status: 'Coming soon'),
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(color: AppColors.violetSoft, borderRadius: BorderRadius.circular(14)),
              child: const Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.verified_user_outlined, color: AppColors.violet),
                SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Your data is safe. We only access the Pages you allow, through Facebook\'s secure login, '
                    'and you can disconnect at any time.',
                    style: TextStyle(fontSize: 13.5),
                  ),
                ),
              ]),
            ),
            if (!fromSettings) ...[
              const SizedBox(height: 20),
              FilledButton(onPressed: () => context.go('/home'), child: const Text('Continue')),
            ],
          ]), onRetry: () => ref.invalidate(pagesProvider)),
    );
  }
}

class _PlatformTile extends StatelessWidget {
  const _PlatformTile({required this.platform, required this.name, required this.status, this.connected = false, this.onTap});

  final String platform;
  final String name;
  final String status;
  final bool connected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final available = onTap != null;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: SectionCard(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(children: [
          PlatformBadge(platform, size: 44),
          const SizedBox(width: 14),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
              const SizedBox(height: 2),
              Row(children: [
                if (connected) const Icon(Icons.check_circle, size: 15, color: AppColors.success),
                if (connected) const SizedBox(width: 4),
                Expanded(
                  child: Text(status,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(color: connected ? AppColors.success : AppColors.muted, fontSize: 13)),
                ),
              ]),
            ]),
          ),
          if (available)
            connected
                ? OutlinedButton(
                    onPressed: onTap,
                    style: OutlinedButton.styleFrom(minimumSize: const Size(84, 38)),
                    child: const Text('Manage'))
                : FilledButton(
                    onPressed: onTap,
                    style: FilledButton.styleFrom(minimumSize: const Size(84, 38)),
                    child: const Text('Connect')),
        ]),
      ),
    );
  }
}
