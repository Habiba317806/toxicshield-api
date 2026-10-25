import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:toxicshield_app/core/time_ago.dart';
import 'package:toxicshield_app/data/sample_repository.dart';
import 'package:toxicshield_app/main.dart';

Future<void> _openApp(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 2.75;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(const ProviderScope(child: ToxicShieldApp()));
  await tester.pumpAndSettle();
}

Future<void> _logIn(WidgetTester tester) async {
  await tester.tap(find.text('Get Started'));
  await tester.pumpAndSettle();
  await tester.tap(find.text('Continue with Facebook'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('welcome -> login -> connect -> dashboard', (tester) async {
    await _openApp(tester);
    expect(find.text('ToxicShield'), findsOneWidget);
    await _logIn(tester);
    expect(find.text('Connect Social Media'), findsOneWidget);
    expect(find.textContaining('Connected'), findsWidgets);

    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    expect(find.text('Hello, Progga! 👋'), findsOneWidget);
    expect(find.text('Total toxic comments detected'), findsOneWidget);
  });

  testWidgets('bottom navigation reaches every tab', (tester) async {
    await _openApp(tester);
    await _logIn(tester);
    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    for (final (tab, title) in [('Scan', 'Scan a comment'), ('Stats', 'Statistics'), ('Settings', 'Settings')]) {
      await tester.tap(find.descendant(of: find.byType(NavigationBar), matching: find.text(tab)));
      await tester.pumpAndSettle();
      expect(find.descendant(of: find.byType(AppBar), matching: find.text(title)), findsOneWidget);
    }
  });

  testWidgets('flagged comment can be unhidden from the list', (tester) async {
    await _openApp(tester);
    await _logIn(tester);
    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('See all'), 200, scrollable: find.byType(Scrollable).first);
    await tester.tap(find.text('See all'));
    await tester.pumpAndSettle();
    expect(find.text('Flagged Comments'), findsOneWidget);
    final before = find.text('Unhide').evaluate().length;
    await tester.tap(find.text('Unhide').first);
    await tester.pumpAndSettle();
    expect(find.text('Unhide').evaluate().length, before - 1);
    expect(find.text('Comment visible again on Facebook'), findsOneWidget);
  });

  testWidgets('scan shows a result', (tester) async {
    await _openApp(tester);
    await _logIn(tester);
    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    await tester.tap(find.descendant(of: find.byType(NavigationBar), matching: find.text('Scan')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'I will find you and hurt you');
    await tester.tap(find.text('Check comment'));
    await tester.pumpAndSettle();
    expect(find.text('Toxic: Death Threat'), findsOneWidget);
  });

  test('sample scan and stats are sensible', () async {
    final repo = SampleRepository(now: DateTime(2026, 10, 25, 12));
    expect((await repo.scan('Have a lovely day')).label, 'Non-Toxic');
    expect((await repo.scan('You fat whale')).label, 'body_shaming');
    final week = await repo.stats(7);
    expect(week.daily.length, 7);
    expect(week.totalToxic, week.daily.fold<int>(0, (a, d) => a + d.count));
  });

  test('timeAgo', () {
    final now = DateTime(2026, 10, 25, 12);
    expect(timeAgo(now.subtract(const Duration(seconds: 20)), now: now), 'just now');
    expect(timeAgo(now.subtract(const Duration(minutes: 5)), now: now), '5m ago');
    expect(timeAgo(now.subtract(const Duration(hours: 3)), now: now), '3h ago');
    expect(timeAgo(now.subtract(const Duration(days: 2)), now: now), '2d ago');
  });
}
