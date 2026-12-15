import 'package:flutter/material.dart';

import '../core/format.dart';
import '../data/feed.dart';

/// Kısa puan rozeti: "MC 93", "★ 4,3", "12.345 öneri".
class RatingBadge extends StatelessWidget {
  const RatingBadge(this.rating, {super.key});

  final Rating rating;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme.labelMedium;
    final score = rating.scorePercent;
    if (rating.source == RatingSource.metacritic && score != null) {
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
        decoration: BoxDecoration(color: metacriticColor(score), borderRadius: BorderRadius.circular(5)),
        child: Text('MC $score', style: text?.copyWith(color: Colors.white, fontWeight: FontWeight.w700)),
      );
    }
    if (rating.source == RatingSource.gogUsers && score != null) {
      return Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.star_rounded, size: 16, color: Color(0xFFFFC107)),
          const SizedBox(width: 2),
          Text(formatStars(score), style: text?.copyWith(fontWeight: FontWeight.w700)),
        ],
      );
    }
    final count = rating.reviewCount;
    if (count == null) return const SizedBox.shrink();
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.thumb_up_alt_outlined, size: 14),
        const SizedBox(width: 3),
        Text(formatCount(count), style: text),
      ],
    );
  }
}

Color metacriticColor(int score) => score >= 75
    ? const Color(0xFF2E9E44)
    : score >= 50
        ? const Color(0xFFD9A400)
        : const Color(0xFFD23C3C);

/// 0–100 → "4,3"
String formatStars(int scorePercent) => (scorePercent / 20).toStringAsFixed(1).replaceAll('.', ',');

/// Detay sayfasındaki puan bölümü.
class RatingSection extends StatelessWidget {
  const RatingSection({super.key, required this.rating});

  final Rating? rating;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final muted = Theme.of(context).colorScheme.onSurfaceVariant;
    final r = rating;
    if (r == null) {
      return Text('Puan bulunamadı.', style: text.bodyMedium?.copyWith(color: muted));
    }
    final score = r.scorePercent;
    final count = r.reviewCount;
    final rows = <Widget>[];
    if (r.source == RatingSource.metacritic && score != null) {
      rows.add(_ScoreRow(
        leading: Container(
          width: 52,
          height: 52,
          alignment: Alignment.center,
          decoration: BoxDecoration(color: metacriticColor(score), borderRadius: BorderRadius.circular(10)),
          child: Text('$score', style: text.titleLarge?.copyWith(color: Colors.white, fontWeight: FontWeight.w800)),
        ),
        title: 'Metacritic puanı',
        subtitle: 'Eleştirmen ortalaması (100 üzerinden)',
      ));
    }
    if (r.source == RatingSource.gogUsers && score != null) {
      rows.add(_ScoreRow(
        leading: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(formatStars(score), style: text.headlineSmall?.copyWith(fontWeight: FontWeight.w800)),
            _Stars(value: score / 20),
          ],
        ),
        title: 'GOG kullanıcı puanı',
        subtitle: count == null ? '5 üzerinden' : '5 üzerinden · ${formatCount(count)} değerlendirme',
      ));
    }
    if (r.source != RatingSource.gogUsers && count != null) {
      rows.add(_ScoreRow(
        leading: const Icon(Icons.thumb_up_alt_outlined, size: 32),
        title: '${formatCount(count)} kullanıcı önerisi',
        subtitle: 'Steam kullanıcılarının olumlu değerlendirmeleri',
      ));
    }
    if (rows.isEmpty) return Text('Puan bulunamadı.', style: text.bodyMedium?.copyWith(color: muted));
    return Column(children: rows);
  }
}

class _ScoreRow extends StatelessWidget {
  const _ScoreRow({required this.leading, required this.title, required this.subtitle});

  final Widget leading;
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          SizedBox(width: 64, child: Center(child: leading)),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: text.titleSmall),
                Text(subtitle, style: text.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Stars extends StatelessWidget {
  const _Stars({required this.value, this.size = 14});

  final double value;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (var i = 1; i <= 5; i++)
          Icon(
            value >= i
                ? Icons.star_rounded
                : value >= i - 0.5
                    ? Icons.star_half_rounded
                    : Icons.star_border_rounded,
            size: size,
            color: const Color(0xFFFFC107),
          ),
      ],
    );
  }
}

class ReviewCard extends StatefulWidget {
  const ReviewCard({super.key, required this.review});

  final Review review;

  @override
  State<ReviewCard> createState() => _ReviewCardState();
}

class _ReviewCardState extends State<ReviewCard> {
  bool _expanded = false;

  @override
  Widget build(BuildContext context) {
    final r = widget.review;
    final text = Theme.of(context).textTheme;
    final muted = Theme.of(context).colorScheme.onSurfaceVariant;
    final meta = [
      if (r.postedAt != null) formatDate(r.postedAt!),
      if (r.language.isNotEmpty) languageLabel(r.language),
    ].join(' · ');
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: () => setState(() => _expanded = !_expanded),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  if (r.stars != null) _Stars(value: r.stars!.toDouble()),
                  const Spacer(),
                  if (r.helpfulVotes > 0) ...[
                    Icon(Icons.thumb_up_alt_outlined, size: 14, color: muted),
                    const SizedBox(width: 4),
                    Text(formatCount(r.helpfulVotes), style: text.labelSmall?.copyWith(color: muted)),
                  ],
                ],
              ),
              if (r.title != null) ...[
                const SizedBox(height: 6),
                Text(r.title!, style: text.titleSmall),
              ],
              const SizedBox(height: 4),
              Text(
                r.text,
                maxLines: _expanded ? null : 4,
                overflow: _expanded ? TextOverflow.visible : TextOverflow.ellipsis,
                style: text.bodyMedium,
              ),
              if (meta.isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(meta, style: text.labelSmall?.copyWith(color: muted)),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

String languageLabel(String code) => switch (code.split('-').first) {
      'tr' => 'Türkçe',
      'en' => 'İngilizce',
      'de' => 'Almanca',
      'fr' => 'Fransızca',
      'ru' => 'Rusça',
      'pl' => 'Lehçe',
      _ => code,
    };
