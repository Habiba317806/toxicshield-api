import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/theme.dart';
import '../state/providers.dart';
import '../widgets/common.dart';

/// Design screen 2: login. ToxicShield logs in with Facebook (no separate password to remember).
class LoginScreen extends ConsumerWidget {
  const LoginScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) => Scaffold(
        backgroundColor: Colors.white,
        body: SafeArea(
          child: ListView(padding: const EdgeInsets.fromLTRB(24, 40, 24, 24), children: [
            const Center(child: ShieldLogo(size: 92)),
            const SizedBox(height: 12),
            const Text('ToxicShield',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 32, fontWeight: FontWeight.w800, color: AppColors.navy)),
            const SizedBox(height: 8),
            const Text('Sign in to keep your social media\nsafe and toxic-free.',
                textAlign: TextAlign.center, style: TextStyle(fontSize: 16, color: AppColors.muted)),
            const SizedBox(height: 40),
            FilledButton.icon(
              style: FilledButton.styleFrom(backgroundColor: const Color(0xFF1877F2)),
              icon: const Icon(Icons.facebook),
              label: const Text('Continue with Facebook'),
              // Sample login; the real Facebook login comes in step 23. The router then opens /connect.
              onPressed: () => ref.read(loggedInProvider.notifier).logIn(),
            ),
            const SizedBox(height: 12),
            const Text(
              'You log in with your Facebook account and choose which Pages ToxicShield may protect. '
              'We never see your Facebook password.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 13, color: AppColors.muted),
            ),
            const SizedBox(height: 32),
            const Row(children: [
              Expanded(child: Divider()),
              Padding(padding: EdgeInsets.symmetric(horizontal: 12), child: Text('Coming soon', style: TextStyle(color: AppColors.muted))),
              Expanded(child: Divider()),
            ]),
            const SizedBox(height: 16),
            const Row(children: [
              Expanded(child: _ComingSoonButton(icon: Icons.g_mobiledata, label: 'Google')),
              SizedBox(width: 12),
              Expanded(child: _ComingSoonButton(icon: Icons.apple, label: 'Apple')),
            ]),
          ]),
        ),
      );
}

class _ComingSoonButton extends StatelessWidget {
  const _ComingSoonButton({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) => OutlinedButton.icon(
        onPressed: null,
        icon: Icon(icon),
        label: Text(label),
        style: OutlinedButton.styleFrom(side: const BorderSide(color: AppColors.line)),
      );
}
