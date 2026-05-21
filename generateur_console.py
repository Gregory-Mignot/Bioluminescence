#!/usr/bin/env python3
"""
Générateur de chocs — mode console
Utilise AudioPlayer pour la sortie audio.
"""

import numpy as np
import time
import os
from audio_player import AudioPlayer


# ──────────────────────────────────────────────
# UTILITAIRES
# ──────────────────────────────────────────────

def ask(prompt, default, cast):
    """Demande une valeur avec défaut. Retourne cast(valeur) ou default."""
    rep = input(f"  {prompt} [{default}] : ").strip()
    try:
        return cast(rep) if rep else default
    except ValueError:
        print(f"  Valeur invalide, utilisation du défaut : {default}")
        return default


def pct_to_vol(pct):
    """Convertit un pourcentage 0-100 en amplitude 0.0-1.0."""
    return max(0.0, min(1.0, pct / 100.0))


# ──────────────────────────────────────────────
# GÉNÉRATEUR
# ──────────────────────────────────────────────

class Generateur:

    def __init__(self):
        self.player = AudioPlayer()
        print(f"  {self.player}\n")

    # ── Mode 1 : continu ───────────────────────────────────────────

    def mode_continu(self):
        print("\n── Mode continu ──────────────────────────────")
        freq  = ask("Fréquence (Hz)",  440.0, float)
        duree = ask("Durée (s)",         5.0, float)
        vol   = ask("Volume (%)",         30,   int)

        print(f"\n  Lecture {freq} Hz — {duree}s — {vol}%...")
        print("  Ctrl+C pour interrompre.\n")
        try:
            self.player.jouer_sinus(freq_hz=freq, duree_s=duree,
                                    volume=pct_to_vol(vol))
        except KeyboardInterrupt:
            self.player.stop()
            print("\n  Interrompu.")
        print("  Terminé.")

    # ── Mode 2 : impulsions continues ─────────────────────────────

    def mode_impulsions_continues(self):
        print("\n── Mode impulsions continues ─────────────────")
        vol        = ask("Volume (%)",                    30,   int)
        duree_ms   = ask("Durée impulsion (ms)",          20,   int)
        freq_hz    = ask("Fréquence porteuse (Hz)",      200,   int)
        n          = ask("Nombre d'impulsions",           10,   int)
        intervalle = ask("Intervalle entre impulsions (s)", 5.0, float)

        print(f"\n  {n} × {duree_ms}ms à {vol}% — {freq_hz} Hz — intervalle {intervalle}s")
        print("  Ctrl+C pour interrompre.\n")

        try:
            for i in range(n):
                self.player.jouer_impulsion(duree_ms=duree_ms,
                                            volume=pct_to_vol(vol),
                                            freq_hz=freq_hz)
                print(f"  [{time.strftime('%H:%M:%S')}] "
                      f"Impulsion {i+1}/{n}")
                if i < n - 1:
                    time.sleep(intervalle)
        except KeyboardInterrupt:
            self.player.stop()
            print("\n  Interrompu.")
        print("  Terminé.")

    # ── Mode 3 : impulsions à intervalle variable ──────────────────

    def mode_impulsions_variables(self):
        print("\n── Mode impulsions variables ─────────────────")
        vol        = ask("Volume (%)",                       30,   int)
        duree_ms   = ask("Durée impulsion (ms)",             20,   int)
        freq_hz    = ask("Fréquence porteuse (Hz)",         200,   int)
        n          = ask("Nombre d'impulsions",              10,   int)
        intervalle = ask("Intervalle de départ (s)",          5.0, float)
        delta      = ask("Delta par impulsion (s, négatif OK)", 0.0, float)

        print(f"\n  {n} × {duree_ms}ms à {vol}% — {freq_hz} Hz")
        print(f"  Intervalle : {intervalle}s → {intervalle + delta*(n-1):.2f}s "
              f"(delta {delta:+.2f}s/impulsion)")
        print("  Ctrl+C pour interrompre.\n")

        try:
            t_inter = intervalle
            for i in range(n):
                self.player.jouer_impulsion(duree_ms=duree_ms,
                                            volume=pct_to_vol(vol),
                                            freq_hz=freq_hz)
                print(f"  [{time.strftime('%H:%M:%S')}] "
                      f"Impulsion {i+1}/{n} — prochain dans {max(0,t_inter):.2f}s")
                if i < n - 1:
                    time.sleep(max(0.0, t_inter))
                    t_inter += delta
        except KeyboardInterrupt:
            self.player.stop()
            print("\n  Interrompu.")
        print("  Terminé.")

    def _reconfigurer(self):
        self.player.wizard()
        if os.path.exists('config.ini'):
            self.player._charger_config()
            print(f"  Config rechargée : {self.player}")

    

    def menu(self):
        modes = {
            '1': ("Continu",               self.mode_continu),
            '2': ("Impulsions continues",  self.mode_impulsions_continues),
            '3': ("Impulsions variables",  self.mode_impulsions_variables),
            '4': ("Configuration audio",  self._reconfigurer),
            '5': ("Off",                   None),
        }

        while True:
            print("\n══════════════════════════════════════════════")
            print("  GÉNÉRATEUR DE CHOCS — bioluminescence")
            print("══════════════════════════════════════════════")
            for k, (label, _) in modes.items():
                print(f"  {k}. {label}")
            print("──────────────────────────────────────────────")

            choix = input("  Mode : ").strip()

            if choix not in modes:
                print("  Choix invalide.")
                continue

            label, fn = modes[choix]
            if fn is None:
                print("  Au revoir.")
                break
            fn()


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

if __name__ == '__main__':
    g = Generateur()
    g.menu()
