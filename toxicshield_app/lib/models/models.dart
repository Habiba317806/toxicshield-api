/// Plain data classes shared by the screens. Field names follow the ToxicShield API.
library;

class AppUser {
  const AppUser({required this.id, required this.name, this.pictureUrl});

  final int id;
  final String name;
  final String? pictureUrl;
}

/// A connected Facebook Page and its moderation settings.
class ConnectedPage {
  const ConnectedPage({
    required this.id,
    required this.name,
    this.dryRun = true,
    this.threshold = 0.80,
    this.hideLabels = const [],
    this.action = 'hide',
  });

  final String id;
  final String name;
  final bool dryRun; // safe mode: only log, never hide
  final double threshold; // 0.5 - 0.95
  final List<String> hideLabels; // empty = every toxic category
  final String action; // hide | delete

  ConnectedPage copyWith({bool? dryRun, double? threshold, List<String>? hideLabels, String? action}) =>
      ConnectedPage(
        id: id,
        name: name,
        dryRun: dryRun ?? this.dryRun,
        threshold: threshold ?? this.threshold,
        hideLabels: hideLabels ?? this.hideLabels,
        action: action ?? this.action,
      );
}

class FlaggedComment {
  const FlaggedComment({
    required this.id,
    required this.pageName,
    required this.author,
    required this.message,
    required this.label,
    required this.confidence,
    required this.scores,
    required this.createdAt,
    required this.isHidden,
    this.platform = 'facebook',
  });

  final String id;
  final String platform;
  final String pageName;
  final String author;
  final String message;
  final String label;
  final double confidence;
  final Map<String, double> scores;
  final DateTime createdAt;
  final bool isHidden;

  FlaggedComment copyWith({bool? isHidden}) => FlaggedComment(
        id: id,
        platform: platform,
        pageName: pageName,
        author: author,
        message: message,
        label: label,
        confidence: confidence,
        scores: scores,
        createdAt: createdAt,
        isHidden: isHidden ?? this.isHidden,
      );
}

class DailyCount {
  const DailyCount(this.day, this.count);

  final DateTime day;
  final int count;
}

class StatsSummary {
  const StatsSummary({
    required this.totalToxic,
    required this.previousPeriodToxic,
    required this.byLabel,
    required this.daily,
  });

  final int totalToxic;
  final int previousPeriodToxic;
  final Map<String, int> byLabel; // toxic categories and Non-Toxic
  final List<DailyCount> daily;

  /// Change vs the previous period in percent (negative = fewer toxic comments).
  double get changePercent =>
      previousPeriodToxic == 0 ? 0 : (totalToxic - previousPeriodToxic) / previousPeriodToxic * 100;
}

class Prediction {
  const Prediction({required this.label, required this.confidence, required this.scores});

  final String label;
  final double confidence;
  final Map<String, double> scores;

  bool get isToxic => label != 'Non-Toxic';
}
