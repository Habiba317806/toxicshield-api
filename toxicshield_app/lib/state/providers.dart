import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/repository.dart';
import '../data/sample_repository.dart';
import '../models/models.dart';

/// Swap this for the real API repository in step 24.
final repositoryProvider = Provider<ToxicShieldRepository>((ref) => SampleRepository());

/// Whether the user has logged in (sample login for now).
final loggedInProvider = NotifierProvider<LoggedInNotifier, bool>(LoggedInNotifier.new);

class LoggedInNotifier extends Notifier<bool> {
  @override
  bool build() => false;

  void logIn() => state = true;
  void logOut() => state = false;
}

final meProvider = FutureProvider<AppUser>((ref) => ref.watch(repositoryProvider).me());

final pagesProvider = AsyncNotifierProvider<PagesNotifier, List<ConnectedPage>>(PagesNotifier.new);

class PagesNotifier extends AsyncNotifier<List<ConnectedPage>> {
  @override
  Future<List<ConnectedPage>> build() => ref.watch(repositoryProvider).pages();

  Future<void> save(ConnectedPage page) async {
    final current = state.value ?? const [];
    state = AsyncData([for (final p in current) p.id == page.id ? page : p]); // instant UI update
    await ref.read(repositoryProvider).updatePage(page);
  }
}

final commentsProvider = AsyncNotifierProvider<CommentsNotifier, List<FlaggedComment>>(CommentsNotifier.new);

class CommentsNotifier extends AsyncNotifier<List<FlaggedComment>> {
  @override
  Future<List<FlaggedComment>> build() => ref.watch(repositoryProvider).comments();

  Future<void> refresh() async => state = AsyncData(await ref.read(repositoryProvider).comments());

  Future<void> setHidden(String id, bool hidden) async {
    final updated = await ref.read(repositoryProvider).setHidden(id, hidden);
    state = AsyncData([for (final c in state.value ?? const <FlaggedComment>[]) c.id == id ? updated : c]);
  }
}

final statsProvider = FutureProvider.family<StatsSummary, int>(
  (ref, days) => ref.watch(repositoryProvider).stats(days),
);
