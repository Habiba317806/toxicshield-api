import 'package:flutter/material.dart';

/// The six categories the ToxicShield model predicts (same names as the API).
class ToxicLabel {
  const ToxicLabel(this.id, this.title, this.color, this.why);

  final String id; // exactly as the API returns it
  final String title; // shown in the app
  final Color color;
  final String why; // "Why this is toxic?" text

  bool get isToxic => id != 'Non-Toxic';
}

const kLabels = <ToxicLabel>[
  ToxicLabel('Death Threat', 'Death Threat', Color(0xFFD64545),
      'This comment contains a direct threat of harm or death towards a person.'),
  ToxicLabel('Vulgar Language', 'Vulgar Language', Color(0xFFE08A1E),
      'This comment uses insults or profanity aimed at someone.'),
  ToxicLabel('Religious Attack', 'Religious Attack', Color(0xFF8E5BD9),
      'This comment attacks or insults people because of their religion.'),
  ToxicLabel('Ethnicity Discrimination', 'Ethnicity', Color(0xFF2F80ED),
      'This comment attacks or stereotypes people because of their race or ethnicity.'),
  ToxicLabel('body_shaming', 'Body Shaming', Color(0xFFD6458E),
      "This comment mocks someone's body, weight or appearance."),
  ToxicLabel('Non-Toxic', 'Non-Toxic', Color(0xFF2BA36B),
      'This comment looks like a normal, respectful comment.'),
];

ToxicLabel labelFor(String id) =>
    kLabels.firstWhere((l) => l.id == id, orElse: () => kLabels.last);

List<ToxicLabel> get kToxicLabels => kLabels.where((l) => l.isToxic).toList();
