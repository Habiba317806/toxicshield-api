import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/theme.dart';
import '../widgets/common.dart';

/// Design screen 1: splash / welcome.
class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
        backgroundColor: AppColors.navy,
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(24, 24, 24, 16),
            child: Column(children: [
              const Spacer(flex: 2),
              const ShieldLogo(size: 128),
              const SizedBox(height: 20),
              const Text('ToxicShield',
                  style: TextStyle(color: Colors.white, fontSize: 38, fontWeight: FontWeight.w800)),
              const SizedBox(height: 12),
              const Text('Safer Comments. Healthier Social Media.',
                  textAlign: TextAlign.center, style: TextStyle(color: Colors.white, fontSize: 18)),
              const SizedBox(height: 20),
              const Text('Detect  •  Identify  •  Take Action',
                  style: TextStyle(color: AppColors.onNavyMuted, fontSize: 15)),
              const Spacer(flex: 3),
              FilledButton(onPressed: () => context.go('/login'), child: const Text('Get Started')),
              const SizedBox(height: 8),
              TextButton(
                onPressed: () => context.go('/login'),
                child: const Text.rich(TextSpan(
                  text: 'Already have an account? ',
                  style: TextStyle(color: AppColors.onNavyMuted),
                  children: [TextSpan(text: 'Log in', style: TextStyle(color: Color(0xFFB9B0FF), fontWeight: FontWeight.w600))],
                )),
              ),
            ]),
          ),
        ),
      );
}
