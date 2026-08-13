# 🚀 Run or Die — Space-Asteroiden-Spiel

Ein kleines Space-Arcade-Spiel in **Python** mit der Engine [Ursina](https://www.ursinaengine.org/):
Du steuerst ein Raumschiff am unteren Bildschirmrand und weichst fallenden Asteroiden aus.
Wie lange überlebst du?

![Asteroiden-Spiel](Asteroid.png)

## 🎮 Features

- **Punkte-System**: Zeit-Bonus (10 Punkte/Sek.) + 25 Punkte pro ausgewichenem Asteroid
- **3 Leben** mit Unverwundbarkeits-Phase (Blinken) nach einem Treffer
- **Start-Menü**, **Pause** (P) und **Game-Over-Bildschirm** mit Neustart
- **Schwierigkeit steigt mit der Zeit** (mehr und schnellere Asteroiden)
- **Parallax-Sternenhintergrund**
- Sitzungs-Rekord

## 🕹️ Steuerung

| Taste | Aktion |
|---|---|
| ← / → oder A / D | Raumschiff bewegen |
| Leertaste / Enter | Start / Neustart |
| P | Pause |
| ESC | Beenden |

## 📦 Installation & Start

```bash
pip install ursina
python Run_or_Die.py
```

Oder: Datei in [Thonny](https://thonny.org/) öffnen und auf **F5** (Ausführen) drücken.

## 🖼️ Bilder

Die Sprites müssen im selben Ordner wie das Skript liegen:
`Sky.png`, `Asteroid.png`, `Spieler_links.png`, `Spieler_rechts.png`

## ✅ Selbsttest

```bash
python Run_or_Die.py --selftest
```

Öffnet das Spiel für ~3 Sekunden und beendet es automatisch – zum schnellen Prüfen, ob alles funktioniert.
