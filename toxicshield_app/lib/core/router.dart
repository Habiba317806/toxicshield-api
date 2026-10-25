import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../features/comment_detail_screen.dart';
import '../features/comments_screen.dart';
import '../features/connect_screen.dart';
import '../features/dashboard_screen.dart';
import '../features/home_shell.dart';
import '../features/login_screen.dart';
import '../features/scan_screen.dart';
import '../features/settings_screen.dart';
import '../features/stats_screen.dart';
import '../features/welcome_screen.dart';
import '../state/providers.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final router = GoRouter(
    initialLocation: '/welcome',
    redirect: (context, state) {
      final loggedIn = ref.read(loggedInProvider);
      final public = state.matchedLocation == '/welcome' || state.matchedLocation == '/login';
      if (!loggedIn && !public) return '/welcome';
      if (loggedIn && public) return '/connect'; // after logging in: choose Pages first
      return null;
    },
    routes: [
      GoRoute(path: '/welcome', builder: (_, _) => const WelcomeScreen()),
      GoRoute(path: '/login', builder: (_, _) => const LoginScreen()),
      GoRoute(path: '/connect', builder: (_, _) => const ConnectScreen()),
      StatefulShellRoute.indexedStack(
        builder: (_, _, shell) => HomeShell(shell: shell),
        branches: [
          StatefulShellBranch(routes: [
            GoRoute(path: '/home', builder: (_, _) => const DashboardScreen(), routes: [
              GoRoute(path: 'comments', builder: (_, _) => const CommentsScreen(), routes: [
                GoRoute(path: ':id', builder: (_, s) => CommentDetailScreen(commentId: s.pathParameters['id']!)),
              ]),
            ]),
          ]),
          StatefulShellBranch(routes: [GoRoute(path: '/scan', builder: (_, _) => const ScanScreen())]),
          StatefulShellBranch(routes: [GoRoute(path: '/stats', builder: (_, _) => const StatsScreen())]),
          StatefulShellBranch(routes: [
            GoRoute(path: '/settings', builder: (_, _) => const SettingsScreen(), routes: [
              GoRoute(path: 'connect', builder: (_, _) => const ConnectScreen(fromSettings: true)),
            ]),
          ]),
        ],
      ),
    ],
  );
  // Re-check the redirect when the user logs in or out.
  ref.listen(loggedInProvider, (_, _) => router.refresh());
  ref.onDispose(router.dispose);
  return router;
});
