import sounddevice as sd
import numpy as np
import configparser
import os
from difflib import SequenceMatcher

CONFIG_FILE = 'config.ini'


def similarite(a, b):
    """Retourne un score de similarité 0-1 entre deux chaînes."""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


class AudioPlayer:
    """
    Gestion de la sortie audio pour le générateur de chocs.
    Charge la config depuis config.ini si disponible,
    sinon lance le wizard de configuration.
    """

    def __init__(self):
        self.device = None
        self.fs     = None
        self._charger_ou_configurer()

    # ── Config ─────────────────────────────────────────────────────

    def _charger_ou_configurer(self):
        if os.path.exists(CONFIG_FILE):
            self._charger_config()
        else:
            print("Aucune configuration trouvée — lancement du wizard...")
            self.wizard()

    def _charger_config(self):
        cfg = configparser.ConfigParser()
        cfg.read(CONFIG_FILE)
        self.device = cfg.getint('audio', 'device')
        self.fs     = cfg.getint('audio', 'fs')
        nom = sd.query_devices(self.device)['name']
        print(f"Config chargée : device [{self.device}] {nom} — {self.fs} Hz")

    def _sauver_config(self):
        cfg = configparser.ConfigParser()
        cfg['audio'] = {
            'device': str(self.device),
            'fs':     str(self.fs),
        }
        with open(CONFIG_FILE, 'w') as f:
            cfg.write(f)
        print(f"  Config sauvegardée dans {CONFIG_FILE}")

    # ── Wizard ─────────────────────────────────────────────────────

    def wizard(self):
        """
        Wizard exhaustif :
        1. Identifie le device actif Windows et tous les devices au nom proche
        2. Pour chaque candidat, teste chaque FS acceptée
        3. Joue un sinus 1s + impulsions courtes à plusieurs fréquences
        4. L'utilisateur répond o/n à chaque test
        5. Sauvegarde le device/FS ayant eu le plus de 'o'
        """
        print("\n── Wizard de configuration audio ─────────────────────────")

        devs = sd.query_devices()
        default_out = sd.default.device[1]
        nom_actif   = devs[default_out]['name']

        print(f"\nDevice actif Windows : [{default_out}] {nom_actif}")

        # Trouve tous les devices de sortie au nom proche
        candidats = []
        for i, d in enumerate(devs):
            if d['max_output_channels'] == 0:
                continue
            score = similarite(nom_actif, d['name'])
            if score > 0.5 or i == default_out:
                candidats.append((i, d['name'], score))

        candidats.sort(key=lambda x: -x[2])

        print(f"\n{len(candidats)} device(s) candidat(s) (nom proche de '{nom_actif}') :")
        print("-" * 60)
        for i, nom, score in candidats:
            actif = " <-- ACTIF" if i == default_out else ""
            print(f"  [{i:2d}] {nom}  (similarité {score:.0%}){actif}")
        print("-" * 60)

        # Tests
        scores = {}  # (device, fs) -> nb de 'o'
        FS_LIST    = [48000, 44100]
        FREQ_LIST  = [440, 1000, 2000]  # Hz pour les tests impulsion
        IMP_MS     = 50                  # durée impulsion test

        for dev_idx, nom, _ in candidats:
            print(f"\n{'='*60}")
            print(f"  Test device [{dev_idx}] {nom}")
            print(f"{'='*60}")

            for fs in FS_LIST:
                try:
                    sd.check_output_settings(device=dev_idx,
                                              samplerate=fs, channels=1)
                except Exception:
                    print(f"  [{dev_idx}] {fs} Hz : non supporté — ignoré")
                    continue

                key = (dev_idx, fs)
                scores[key] = 0
                print(f"\n  -- {fs} Hz --")

                # Test 1 : sinus 1s
                input(f"  [Entrée] Sinus 1s à 440 Hz...")
                try:
                    sig = self._gen_sinus(440, 1.0, 0.5, fs)
                    sd.play(sig, samplerate=fs, device=dev_idx)
                    sd.wait()
                    rep = input("  Entendu sur le bon HP ? (o/n) : ").strip().lower()
                    if rep in ('o', 'oui', 'y', 'yes'):
                        scores[key] += 2  # bonus x2 pour le sinus (référence)
                except Exception as e:
                    print(f"  Erreur : {e}")
                    continue

                # Test 2 : impulsions à plusieurs fréquences
                for freq in FREQ_LIST:
                    input(f"  [Entrée] 5 impulsions {IMP_MS}ms à {freq} Hz "
                          f"— pose la main sur le HP...")
                    try:
                        imp = self._gen_impulsion(IMP_MS, 0.8, freq, fs)
                        for _ in range(5):
                            sd.play(imp, samplerate=fs, device=dev_idx)
                            sd.wait()
                            sd.sleep(400)
                        rep = input("  Impulsion sentie/entendue ? (o/n) : ").strip().lower()
                        if rep in ('o', 'oui', 'y', 'yes'):
                            scores[key] += 1
                    except Exception as e:
                        print(f"  Erreur : {e}")

        if not scores:
            print("\nAucun device fonctionnel trouvé.")
            return

        # Résultats
        print(f"\n{'='*60}")
        print("  Résultats :")
        print(f"{'='*60}")
        for (dev_idx, fs), score in sorted(scores.items(),
                                            key=lambda x: -x[1]):
            nom = devs[dev_idx]['name']
            print(f"  [{dev_idx}] {nom} — {fs} Hz : {score} point(s)")

        meilleur = max(scores, key=scores.get)
        dev_best, fs_best = meilleur
        nom_best = devs[dev_best]['name']

        print(f"\n  → Meilleur : [{dev_best}] {nom_best} — {fs_best} Hz "
              f"({scores[meilleur]} point(s))")

        ok = input("  Sauvegarder cette configuration ? (o/n) [o] : ").strip().lower()
        if ok in ('', 'o', 'oui', 'y', 'yes'):
            self.device = dev_best
            self.fs     = fs_best
            self._sauver_config()
        else:
            # Choix manuel
            choix_dev = input("  Device à utiliser manuellement : ").strip()
            choix_fs  = input("  FS (48000/44100) : ").strip()
            self.device = int(choix_dev) if choix_dev else dev_best
            self.fs     = int(choix_fs)  if choix_fs  else fs_best
            self._sauver_config()

    # ── Générateurs internes ───────────────────────────────────────

    @staticmethod
    def _gen_sinus(freq_hz, duree_s, volume, fs):
        t = np.linspace(0, duree_s, int(fs * duree_s))
        return (volume * np.sin(2 * np.pi * freq_hz * t)).astype(np.float32)

    @staticmethod
    def _gen_impulsion(duree_ms, volume, freq_hz, fs):
        n   = int(fs * duree_ms / 1000)
        t   = np.linspace(0, duree_ms / 1000, n)
        env = np.hanning(n)
        return (volume * env * np.sin(2 * np.pi * freq_hz * t)).astype(np.float32)

    # ── API publique ───────────────────────────────────────────────

    def _sinus(self, freq_hz, duree_s, volume):
        return self._gen_sinus(freq_hz, duree_s, volume, self.fs)

    def _impulsion(self, duree_ms, volume, freq_hz=1000):
        return self._gen_impulsion(duree_ms, volume, freq_hz, self.fs)

    def jouer(self, signal):
        sd.play(signal, samplerate=self.fs, device=self.device, blocking=True)

    def jouer_sinus(self, freq_hz=440.0, duree_s=1.0, volume=0.3):
        self.jouer(self._sinus(freq_hz, duree_s, volume))

    def jouer_impulsion(self, duree_ms=50, volume=0.3, freq_hz=1000):
        self.jouer(self._impulsion(duree_ms, volume, freq_hz))

    def stop(self):
        sd.stop()

    def __repr__(self):
        nom = sd.query_devices(self.device)['name'] if self.device is not None else '?'
        return f"AudioPlayer(device={self.device} — {nom}, fs={self.fs} Hz)"


if __name__ == '__main__':
    player = AudioPlayer()
    print(player)
