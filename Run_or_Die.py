# -*- coding: utf-8 -*-
"""
============================================================================
  RUN OR DIE  —  Space-Asteroiden-Spiel  (verbesserte Version)
============================================================================
  Steuere das Raumschiff mit den PFEILTASTEN (oder A / D) und weiche den
  fallenden Asteroiden aus. Jeder ausgewichene Asteroid bringt Punkte,
  jeden Treffer bezahlst du mit einem Leben. Wie lange überlebst du?

  NEU in dieser Version:
    * Punkte-Zähler (Zeit-Bonus + Bonus pro ausgewichenem Asteroid)
    * 3 Leben statt sofortigem Game Over
    * Start-Menü, Pause (P) und Game-Over-Bildschirm mit Neustart
    * Schwierigkeit steigt mit der Zeit (mehr & schnellere Asteroiden)
    * Unverwundbarkeit + Blinken nach einem Treffer
    * Parallax-Sternenhintergrund
    * Sitzungs-Rekord

  BENÖTIGT:  pip install ursina   (dann einfach F5 in Thonny drücken)

  BILDER (im selben Ordner):
    Sky.png, Asteroid.png, Spieler_links.png, Spieler_rechts.png
============================================================================
"""

import random

from ursina import *

# ---------------------------------------------------------------------------
#  EINSTELLUNGEN
# ---------------------------------------------------------------------------
START_LEBEN = 3
PUNKTE_PRO_SEKUNDE = 10
PUNKTE_PRO_ASTEROID = 25

# Spielzustände
MENU, SPIELEN, PAUSE, VORBEI = range(4)

app = Ursina()

# Fenster-Aufräumen (Exit-Button & FPS-Zähler ausblenden)
try:
    window.title = "RUN OR DIE — Space Game"
except Exception:
    pass
try:
    window.exit_button.visible = False
except Exception:
    pass
try:
    window.fps_counter.enabled = False
except Exception:
    pass

camera.orthographic = True
camera.fov = 12

# ---------------------------------------------------------------------------
#  HINTERGRUND
# ---------------------------------------------------------------------------
hintergrund = Entity(model="quad", texture="sky.png", scale=(24, 18), z=1)

# Parallax-Sterne (ziehen langsam nach unten, wirken so wie Bewegung)
STERNE_ANZAHL = 45
sterne = []
for _ in range(STERNE_ANZAHL):
    s = Entity(
        model="quad",
        color=color.rgba(255, 255, 255, random.randint(60, 200)),
        scale=random.uniform(0.04, 0.14),
        position=(random.uniform(-9, 9), random.uniform(-7, 7)),
        z=0.9,
    )
    s.geschwindigkeit = random.uniform(0.15, 0.5)
    sterne.append(s)

# ---------------------------------------------------------------------------
#  SPIELER
# ---------------------------------------------------------------------------
spieler = Entity(
    model="quad",
    texture="spieler_rechts.png",
    scale=(1.2, 1.2),
    y=-4.2,
    collider="box",
)

# ---------------------------------------------------------------------------
#  HUD (Bildschirm-Text)
# ---------------------------------------------------------------------------
hud_punkte = Text("Punkte: 0", position=(-0.86, 0.46), origin=(-0.5, 0.5), scale=1.6)
hud_leben = Text("Leben: 3", position=(-0.86, 0.38), origin=(-0.5, 0.5), scale=1.6)
hud_meldung = Text("", position=(0, 0.3), origin=(0, 0), scale=2.2, color=color.gold)
hud_hinweis = Text("", position=(0, -0.35), origin=(0, 0), scale=1.4, color=color.white)

# ---------------------------------------------------------------------------
#  SPIELZUSTAND
# ---------------------------------------------------------------------------
zustand = MENU
punkte = 0
leben = START_LEBEN
rekord = 0
zeit = 0.0
unverwundbar = 0.0
spawn_timer = 0.0
asteroiden = []


def meldung(zeile1, zeile2=""):
    """Setzt die zentrale Meldung (Titel / Game Over)."""
    hud_meldung.text = zeile1
    hud_hinweis.text = zeile2


def hud_aktualisieren():
    hud_punkte.text = f"Punkte: {punkte}"
    hud_leben.text = f"Leben: {max(0, leben)}"


def starte_spiel():
    """Setzt alles für eine neue Runde zurück."""
    global zustand, punkte, leben, zeit, unverwundbar, spawn_timer, rekord
    for a in asteroiden:
        destroy(a)
    asteroiden.clear()
    punkte = 0
    leben = START_LEBEN
    zeit = 0.0
    unverwundbar = 1.0          # kurze Gnadenfrist am Rundenanfang
    spawn_timer = 0.6
    spieler.position = (0, -4.2)
    spieler.visible = True
    zustand = SPIELEN
    application.time_scale = 1
    hud_meldung.text = ""
    hud_hinweis.text = ""
    hud_punkte.enabled = True
    hud_leben.enabled = True
    hud_aktualisieren()


def neuer_asteroid():
    """Erzeugt einen Asteroiden am oberen Bildschirmrand."""
    # Mit steigender Zeit: schneller und häufiger spawnen
    geschwindigkeit = min(7.0, 2.2 + zeit * 0.10)
    groesse = random.uniform(0.7, 1.6)
    a = Entity(
        model="quad",
        texture="Asteroid.png",
        scale=groesse,
        x=random.uniform(-7.5, 7.5),
        y=5.5,
        collider="sphere",
        rotation_z=random.uniform(0, 360),
    )
    a.geschwindigkeit = geschwindigkeit
    a.drehung = random.uniform(-90, 90)     # Grad pro Sekunde
    a.gezaehlt = False
    asteroiden.append(a)


def spiel_verloren():
    """Game Over: Meldung anzeigen, Rekord aktualisieren."""
    global zustand, rekord
    rekord = max(rekord, punkte)
    zustand = VORBEI
    application.time_scale = 0
    for a in asteroiden:
        destroy(a)
    asteroiden.clear()
    meldung(
        "GAME OVER",
        f"Punkte: {punkte}   ·   Rekord: {rekord}   —   LEERTASTE = Neustart",
    )


# ---------------------------------------------------------------------------
#  EINGABE
# ---------------------------------------------------------------------------
def input(key):
    global zustand

    # In Menü / Game Over: Leertaste (oder Enter) startet neu
    if key in ("space", "enter") and zustand in (MENU, VORBEI):
        starte_spiel()
        return

    # Pause mit P
    if key == "p" and zustand in (SPIELEN, PAUSE):
        zustand = PAUSE if zustand == SPIELEN else SPIELEN
        application.time_scale = 1 if zustand == SPIELEN else 0
        if zustand == PAUSE:
            meldung("PAUSE", "P drücken zum Weiterspielen")
        else:
            hud_meldung.text = ""
            hud_hinweis.text = ""
        return

    if key == "escape":
        application.quit()


# ---------------------------------------------------------------------------
#  HAUPTLOGIK (wird jeden Frame aufgerufen)
# ---------------------------------------------------------------------------
def update():
    global zustand, punkte, zeit, unverwundbar, spawn_timer

    if zustand == MENU:
        # Sternenhimmel läuft schon im Menü -> schöner Blickfang
        for s in sterne:
            s.y -= s.geschwindigkeit * time.dt
            if s.y < -7:
                s.y = 7
                s.x = random.uniform(-9, 9)
        return

    if zustand == PAUSE or zustand == VORBEI:
        return

    # ---- Spiel läuft ----
    zeit += time.dt
    punkte += int(PUNKTE_PRO_SEKUNDE * time.dt)
    if unverwundbar > 0:
        unverwundbar -= time.dt
        # Blinken während der Unverwundbarkeit
        spieler.visible = int(unverwundbar * 20) % 2 == 0
    else:
        spieler.visible = True

    # ---- Spieler steuern ----
    richtung = 0
    if held_keys["left arrow"] or held_keys["a"]:
        richtung -= 1
    if held_keys["right arrow"] or held_keys["d"]:
        richtung += 1
    spieler.x += richtung * 7.0 * time.dt
    spieler.x = max(-8.0, min(8.0, spieler.x))     # am Rand stoppen
    if richtung < 0:
        spieler.texture = "spieler_links.png"
    elif richtung > 0:
        spieler.texture = "spieler_rechts.png"

    # ---- Sterne (Parallax) ----
    for s in sterne:
        s.y -= s.geschwindigkeit * time.dt
        if s.y < -7:
            s.y = 7
            s.x = random.uniform(-9, 9)

    # ---- Asteroiden spawnen (Schwierigkeit steigt) ----
    spawn_timer -= time.dt
    abstand = max(0.30, 1.30 - zeit * 0.015)
    if spawn_timer <= 0:
        spawn_timer = abstand
        neuer_asteroid()

    # ---- Asteroiden bewegen + Kollision ----
    for a in asteroiden[:]:
        a.y -= a.geschwindigkeit * time.dt
        a.rotation_z += a.drehung * time.dt

        # Treffer?
        if unverwundbar <= 0 and spieler.intersects(a).hit:
            treffer(a)
            continue

        # Asteroid sicher unten vorbei -> Bonus + aufräumen
        if a.y < -6.2:
            if not a.gezaehlt:
                a.gezaehlt = True
                punkte += PUNKTE_PRO_ASTEROID
            asteroiden.remove(a)
            destroy(a)

    hud_aktualisieren()


def treffer(asteroid):
    """Spieler wurde getroffen: Leben weg, kurz unverwundbar."""
    global leben, unverwundbar
    asteroiden.remove(asteroid)
    destroy(asteroid)

    leben -= 1
    unverwundbar = 2.0
    hud_aktualisieren()

    if leben <= 0:
        spiel_verloren()
    else:
        meldung("TREFFER!", f"Noch {leben} Leben …")


# ---------------------------------------------------------------------------
#  STARTBILDSCHIRM
# ---------------------------------------------------------------------------
meldung(
    "RUN OR DIE",
    "Pfeiltasten / A+D bewegen · P = Pause · LEERTASTE = Start",
)
hud_punkte.enabled = False
hud_leben.enabled = False


# ---------------------------------------------------------------------------
#  SELBSTTEST  (automatischer Kurztest: Fenster öffnet sich ~3 s und schließt
#  sich von selbst. Aufruf:  python Run_or_Die.py --selftest)
# ---------------------------------------------------------------------------
import sys

if "--selftest" in sys.argv:
    def _selbsttest_start():
        starte_spiel()
        print("[Selbsttest] Spiel gestartet.")
        invoke(_selbsttest_ende, delay=3.0)

    def _selbsttest_ende():
        print(f"[Selbsttest] OK — Zustand={zustand}, Punkte={punkte}, "
              f"Asteroiden={len(asteroiden)}")
        application.quit()

    invoke(_selbsttest_start, delay=0.5)

app.run()
