# Hardcore Nuzlocke Randomizer — Pokémon Black (German / Deutsch)

[Deutsch](#deutsch) · [English](#english)

## English

An unofficial, independent source-code patcher for the German Nintendo DS edition of Pokémon Black. It generates a modified ROM **locally**, from your own compatible, lawfully obtained game dump. No ROM, save file, game graphics, music or game data is distributed here. The original game is not included.

### Features

- New randomized starter choices and encounters per new save; no legendary or mythical starters.
- Up to four different randomized wild species per area, stable for that save. Special scripted encounters are separate.
- One capture unlocked per newly earned badge; no captures before the first badge.
- Fainted party Pokémon are released; team defeat ends the run.
- Healing items are blocked during battle; held berries are allowed.
- Experience is capped at the next Gym Leader's highest level (level 50 after eight badges).
- All Pokémon can learn all HMs.
- German in-game rule and status messages by default; optional English mod-authored messages on the clean German base. The post-game-over surprise is deliberately not documented here.

### Build

Requirements: Python 3, LLVM Clang with ARM Thumb target support, a host C++ compiler (clang++ by default), and the standalone BLZ compression module from [Project Holon / aletheia](https://github.com/Project-Holon/aletheia) (place its `tools/blz.py` in a local tools directory). On macOS, install the Xcode Command Line Tools if needed.

1. Supply your own unmodified **German** cartridge dump (game code IRBD, 256 MiB). The supported clean SHA-256 is `e29f811163e57651571bd071cedbdb5f06762eec6bf32b9b9dba43aead3626a5`.
2. Run:

   ```sh
   python3 patch.py original.nds nuzlocke.nds /path/to/aletheia/tools
   ```

   For English mod-authored messages, add `--messages en` to the same command. This is a message-language option only: the original German game, Pokémon names, menus and built-in Yes/No choices remain German. It is not support for an English cartridge dump.

3. Open the generated file in your compatible emulator or DS homebrew loader; start a new save to see the new randomization. Back up existing saves first.

The patcher rejects incompatible input and never overwrites the original or an existing output file. The clean German build and compression round-trip have been checked; a complete hardware playthrough of this release is not yet verified. English documentation and an optional English translation of the custom mod messages are supplied, but English-language cartridge ROMs are not supported by this version. The optional English message build passed structural and compression checks; gameplay rendering has not yet been verified.

## Deutsch

Ein inoffizieller, eigenständiger Quellcode-Patcher für Pokémon Schwarze Edition (Nintendo DS, Deutsch). Er erstellt die modifizierte ROM **lokal** aus deiner eigenen passenden, rechtmäßig bezogenen Spielkopie. Das Repository enthält weder ROM noch Spielstände, Spielgrafiken, Musik oder Spieldaten.

### Funktionen

- Pro neuem Spielstand zufällige Starter und Begegnungen; keine legendären oder mysteriösen Starter.
- Maximal vier verschiedene zufällige wilde Arten je Gebiet, die pro Spielstand stabil bleiben. Besondere geskriptete Begegnungen sind davon getrennt.
- Pro neuem Orden wird ein Fang freigeschaltet; davor sind Fänge gesperrt.
- Besiegte Team-Pokémon werden freigelassen; eine vollständige Niederlage beendet den Durchlauf.
- Keine Heilitems im Kampf; getragene Beeren bleiben erlaubt.
- Levelgrenze entsprechend dem höchsten Level des nächsten Arenaleiters (nach acht Orden: Level 50).
- Alle Pokémon können sämtliche VMs erlernen.
- Standardmäßig deutsche Regel- und Statusmeldungen; optional englische Mod-Texte für die unveränderte deutsche Ausgangsversion. Die Überraschung nach Game Over bleibt absichtlich undokumentiert.

### Installation

Benötigt werden Python 3, LLVM Clang mit ARM/Thumb-Unterstützung, ein C++-Compiler (standardmäßig clang++) und das eigenständige BLZ-Kompressionsmodul `tools/blz.py` aus [Project Holon / aletheia](https://github.com/Project-Holon/aletheia). Bei macOS gegebenenfalls die Xcode Command Line Tools installieren.

1. Stelle deine eigene unveränderte **deutsche** Spielkopie bereit (Game-Code IRBD, 256 MiB). Unterstützte SHA-256: `e29f811163e57651571bd071cedbdb5f06762eec6bf32b9b9dba43aead3626a5`.
2. Führe diesen Befehl aus:

   ```sh
   python3 patch.py original.nds nuzlocke.nds /pfad/zu/aletheia/tools
   ```

   Für englische Mod-Texte ergänze den Befehl um `--messages en`. Diese Option ändert nur die neu geschriebenen Nachrichten; das deutsche Grundspiel, Pokémon-Namen, Menüs und eingebauten Ja/Nein-Auswahltexte bleiben deutsch. Englische Original-ROMs werden noch nicht unterstützt.

3. Öffne das Ergebnis in deinem kompatiblen Emulator oder DS-Homebrew-Loader. Beginne für eine neue Zufallsauswahl einen neuen Spielstand. Sichere vorhandene Spielstände zuerst.

Der Patcher lehnt unpassende Dateien ab und überschreibt weder Original noch vorhandene Ausgabedatei. Die Erstellung aus der unveränderten deutschen Version und die Kompression wurden geprüft; ein vollständiger Durchlauf auf Originalhardware steht für diese Fassung noch aus. Die Anleitung ist zweisprachig; die Spielversion selbst bleibt deutsch, mit optional englischen Mod-Nachrichten. Die englische Nachrichten-Fassung wurde auf Layout und Kompression geprüft, aber noch nicht im Spiel getestet.

---

Pokémon and associated trademarks belong to their respective rights holders. This is an unofficial fan project, not affiliated with or endorsed by Nintendo, Game Freak, Creatures or The Pokémon Company. Use only a game copy you are legally entitled to use. Do not share generated ROMs or copyrighted game assets. This is not a legal authorization or warranty.
