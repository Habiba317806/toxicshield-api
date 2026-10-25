import 'dart:math';

import '../core/labels.dart';
import '../models/models.dart';
import 'repository.dart';

/// Realistic example data so every screen can be reviewed before the real API is connected.
class SampleRepository implements ToxicShieldRepository {
  SampleRepository({DateTime? now}) : _now = now ?? DateTime.now() {
    _comments = _seed.map((s) => _comment(s)).toList();
  }

  final DateTime _now;
  late List<FlaggedComment> _comments;
  var _pages = const [ConnectedPage(id: 'p1', name: 'Toxic Shield', dryRun: false)];

  static const _delay = Duration(milliseconds: 250); // feels like a network call

  // (author, minutes ago, label, confidence, hidden, text)
  static const _seed = <(String, int, String, double, bool, String)>[
    ('user123', 120, 'Death Threat', 0.99, true, 'You are such a disgrace to your family, just die already.'),
    ('real_talker', 180, 'body_shaming', 0.95, true, 'Such a disgusting body, get some self-respect.'),
    ('user456', 300, 'Religious Attack', 0.94, true, 'This religion is wrong and should be stopped.'),
    ('night_owl', 420, 'Vulgar Language', 0.99, true, 'Shut up you stupid idiot, nobody asked you.'),
    ('anon_77', 600, 'Ethnicity Discrimination', 0.97, true, 'People like them are all criminals, send them back.'),
    ('k.rahman', 900, 'Vulgar Language', 0.86, true, 'What a worthless piece of trash this post is.'),
    ('guest_9', 1500, 'Death Threat', 0.91, true, 'Watch your back, you will not live long.'),
    ('fitfan', 2000, 'body_shaming', 0.83, false, 'Lose some weight before you post photos again.'),
    ('quiet_reader', 2600, 'Vulgar Language', 0.81, false, 'This is total nonsense, you clown.'),
    ('reader_22', 3200, 'Religious Attack', 0.88, true, 'Their god is fake and their holy book is a lie.'),
  ];

  FlaggedComment _comment((String, int, String, double, bool, String) s) {
    final (author, minutes, label, conf, hidden, text) = s;
    return FlaggedComment(
      id: 'c${author.hashCode.abs()}',
      pageName: 'Toxic Shield',
      author: author,
      message: text,
      label: label,
      confidence: conf,
      scores: _scoresFor(label, conf),
      createdAt: _now.subtract(Duration(minutes: minutes)),
      isHidden: hidden,
    );
  }

  /// Spreads the remaining probability over the other categories.
  static Map<String, double> _scoresFor(String label, double conf) {
    final others = kLabels.where((l) => l.id != label).toList();
    final rest = 1 - conf;
    final weights = [0.4, 0.25, 0.15, 0.12, 0.08];
    return {
      label: conf,
      for (var i = 0; i < others.length; i++) others[i].id: rest * weights[i],
    };
  }

  @override
  Future<AppUser> me() async {
    await Future.delayed(_delay);
    return const AppUser(id: 1, name: 'Progga');
  }

  @override
  Future<List<ConnectedPage>> pages() async {
    await Future.delayed(_delay);
    return _pages;
  }

  @override
  Future<ConnectedPage> updatePage(ConnectedPage page) async {
    await Future.delayed(_delay);
    _pages = [for (final p in _pages) p.id == page.id ? page : p];
    return page;
  }

  @override
  Future<List<FlaggedComment>> comments() async {
    await Future.delayed(_delay);
    return List.of(_comments);
  }

  @override
  Future<FlaggedComment> setHidden(String commentId, bool hidden) async {
    await Future.delayed(_delay);
    final i = _comments.indexWhere((c) => c.id == commentId);
    _comments[i] = _comments[i].copyWith(isHidden: hidden);
    return _comments[i];
  }

  @override
  Future<StatsSummary> stats(int days) async {
    await Future.delayed(_delay);
    final rnd = Random(days); // stable numbers for each period
    final daily = [
      for (var i = days - 1; i >= 0; i--)
        DailyCount(DateTime(_now.year, _now.month, _now.day).subtract(Duration(days: i)),
            days == 7 ? const [1, 5, 2, 4, 6, 3, 2][6 - i] : 1 + rnd.nextInt(7)),
    ];
    final total = daily.fold<int>(0, (a, d) => a + d.count);
    return StatsSummary(
      totalToxic: total,
      previousPeriodToxic: (total * 1.72).round(),
      byLabel: {
        'body_shaming': (total * 0.30).round(),
        'Religious Attack': (total * 0.20).round(),
        'Ethnicity Discrimination': (total * 0.15).round(),
        'Death Threat': (total * 0.10).round(),
        'Vulgar Language': (total * 0.10).round(),
        'Non-Toxic': (total * 0.15).round(),
      },
      daily: daily,
    );
  }

  /// A rough keyword check, only so the Scan screen can be tried before the real model is connected.
  @override
  Future<Prediction> scan(String text) async {
    await Future.delayed(const Duration(milliseconds: 500));
    final t = text.toLowerCase();
    String label = 'Non-Toxic';
    const rules = {
      'Death Threat': ['kill', 'die', 'hurt you', 'shoot', 'dead'],
      'body_shaming': ['fat', 'weight', 'ugly', 'skinny', 'whale'],
      'Religious Attack': ['religion', 'god', 'holy', 'prophet'],
      'Ethnicity Discrimination': ['race', 'immigrant', 'skin color', 'go back'],
      'Vulgar Language': ['idiot', 'stupid', 'shut up', 'trash', 'moron'],
    };
    for (final entry in rules.entries) {
      if (entry.value.any(t.contains)) {
        label = entry.key;
        break;
      }
    }
    final conf = label == 'Non-Toxic' ? 0.97 : 0.92;
    return Prediction(label: label, confidence: conf, scores: _scoresFor(label, conf));
  }
}
