/// Choix du wallet (Waafi, Saba, CAC Bank, D-Money) avec les logos du site
/// (`transactions/_platforms.html`).
library;

import 'package:flutter/material.dart';

import '../theme.dart';

const walletNames = {'waafi': 'Waafi', 'saba': 'Saba', 'cac': 'CAC Bank', 'dmoney': 'D-Money'};

class WalletPicker extends StatelessWidget {
  const WalletPicker({super.key, required this.value, required this.onChanged});
  final String value;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) => GridView.count(
        crossAxisCount: 4,
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        mainAxisSpacing: 8,
        crossAxisSpacing: 8,
        childAspectRatio: .82,
        children: [
          for (final e in walletNames.entries)
            Semantics(
              selected: value == e.key,
              button: true,
              label: e.value,
              child: InkWell(
                onTap: () => onChanged(e.key),
                borderRadius: BorderRadius.circular(Djib.rS),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 150),
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: value == e.key ? Djib.s3 : Djib.s1,
                    borderRadius: BorderRadius.circular(Djib.rS),
                    border: Border.all(color: value == e.key ? Djib.primary : Djib.border, width: value == e.key ? 2 : 1),
                  ),
                  child: Column(children: [
                    Expanded(
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: Image.asset('assets/images/wallet_${e.key}.webp', fit: BoxFit.contain),
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(e.value,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600)),
                  ]),
                ),
              ),
            ),
        ],
      );
}
