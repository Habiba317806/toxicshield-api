import '../models/models.dart';

/// Everything the screens need from the backend. Step 21 uses [SampleRepository];
/// step 24 adds an implementation that calls the ToxicShield API.
abstract class ToxicShieldRepository {
  Future<AppUser> me();
  Future<List<ConnectedPage>> pages();
  Future<ConnectedPage> updatePage(ConnectedPage page);
  Future<List<FlaggedComment>> comments();
  Future<FlaggedComment> setHidden(String commentId, bool hidden);
  Future<StatsSummary> stats(int days);
  Future<Prediction> scan(String text);
}
