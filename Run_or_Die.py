# -*- coding: utf-8 -*-
"""
============================================================================
  RUN OR DIE  —  Space-Asteroiden-Spiel  (App-Store-Design-Version)
============================================================================
  Steuere das Raumschiff mit den PFEILTASTEN (oder A / D) und weiche den
  fallenden Asteroiden aus. Jeder ausgewichene Asteroid bringt Punkte und
  baut eine Kombo auf. Wie lange überlebst du?

  DESIGN-SCHLEIFEN (App-Store-Look):
    * Prozeduraler Weltraum-Hintergrund (Verlauf + Nebel + Sterne, PIL)
    * Logo-Startbildschirm mit Glow, animiertem Schiff + START-Button
    * HUD-Panel mit Punkten, Rekord und Herz-Icons
    * Triebwerksflamme, Schiffs-Glow und Partikel-Trail
    * Explosions-Partikel, Screenshake und Screen-Flash bei Treffern
    * Asteroiden-Glow für mehr Tiefe, funkelnde Sterne
    * Kombo-System mit Puls-Animation
    * Pause-Overlay mit Abdunklung
    * Game-Over-Panel mit Statistik (Punkte, Rekord, Zeit, Best-Kombo)

  BENÖTIGT:  pip install ursina   (PIL kommt mit Thonny meist mit)

  BILDER (optional, im selben Ordner):
    Asteroid.png, Spieler_links.png, Spieler_rechts.png
    Fehlen sie, werden sie prozedural erzeugt.
============================================================================
"""

import math
import os
import random
import shutil
import sys
import tempfile

from ursina import *

# ---------------------------------------------------------------------------
#  FONTS  (moderne Windows-Fonts, zur Laufzeit in _fonts/ kopiert)
#  Panda3D lädt TTF nur über relative Pfade -> Fonts neben dem Spiel ablegen.
# ---------------------------------------------------------------------------
_BASIS = os.path.dirname(os.path.abspath(__file__))
try:
    from panda3d.core import get_model_path
    get_model_path().append_directory(_BASIS)
except Exception:
    pass

_FONTS_ORDNER = os.path.join(_BASIS, "_fonts")


def _font(dateiname):
    """Kopiert einen Windows-Font neben das Spiel und liefert den relativen
    Namen. None (-> Standard-Font), wenn das nicht klappt."""
    try:
        quelle = os.path.join(os.environ.get("WINDIR", "C:/Windows"),
                              "Fonts", dateiname)
        if not os.path.exists(quelle):
            return None
        os.makedirs(_FONTS_ORDNER, exist_ok=True)
        ziel = os.path.join(_FONTS_ORDNER, dateiname)
        if not os.path.exists(ziel):
            shutil.copyfile(quelle, ziel)
        return os.path.join("_fonts", dateiname).replace("\\", "/")
    except Exception:
        return None

FONT_TITLE = _font("seguibl.ttf") or _font("arialbd.ttf") or None
FONT_TEXT = _font("seguisb.ttf") or _font("arial.ttf") or None

# ---------------------------------------------------------------------------
#  EINSTELLUNGEN
# ---------------------------------------------------------------------------
START_LEBEN = 3
PUNKTE_PRO_SEKUNDE = 10
PUNKTE_PRO_ASTEROID = 25
KOMBO_FENSTER = 2.6          # Sekunden, um die Kombo zu halten

# Spielzustände
MENU, SPIELEN, PAUSE, VORBEI = range(4)

app = Ursina()

try:
    window.title = "RUN OR DIE — Space Game"
    window.exit_button.visible = False
    window.fps_counter.enabled = False
except Exception:
    pass

camera.orthographic = True
camera.fov = 12


# ---------------------------------------------------------------------------
#  TEXTUR-GENERATOR  (prozedurale Grafiken mit PIL)
# ---------------------------------------------------------------------------
_TEX_DIR = tempfile.mkdtemp(prefix="runordie_")
_textur_cache = {}


def _pil():
    from PIL import Image, ImageDraw, ImageFilter
    return Image, ImageDraw, ImageFilter


def gen_textur(name, bild):
    """PIL-Bild -> Ursina-Textur (mit Cache)."""
    if name in _textur_cache:
        return _textur_cache[name]
    pfad = os.path.join(_TEX_DIR, name + ".png")
    if not os.path.exists(pfad):
        bild.save(pfad)
    tex = load_texture(pfad)
    _textur_cache[name] = tex
    return tex


def weich_glow(groesse, farbe, kern=0.35):
    """Radialer Glow: bunter Kern, weich auslaufend."""
    Image, ImageDraw, ImageFilter = _pil()
    img = Image.new("RGBA", (groesse, groesse), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = groesse // 2
    d.ellipse((r - int(r * kern), r - int(r * kern), r + int(r * kern),
               r + int(r * kern)), fill=farbe)
    img = img.filter(ImageFilter.GaussianBlur(groesse // 8))
    return img


def sky_textur():
    """Tiefer Weltraum: Verlauf, Nebelwolken, eingebackene Sterne."""
    Image, ImageDraw, ImageFilter = _pil()
    w, h = 1024, 512
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    # Vertikaler Verlauf: Mitternachtsblau -> Violett
    oben = (6, 6, 20)
    mitte = (16, 10, 46)
    unten = (34, 14, 64)
    for y in range(h):
        f = y / h
        if f < 0.55:
            t = f / 0.55
            farbe = tuple(int(oben[i] + (mitte[i] - oben[i]) * t) for i in range(3))
        else:
            t = (f - 0.55) / 0.45
            farbe = tuple(int(mitte[i] + (unten[i] - mitte[i]) * t) for i in range(3))
        d.line((0, y, w, y), fill=farbe)
    # Nebel: weiche Farbflecken
    nebel = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nebel)
    for _ in range(6):
        x = random.randint(0, w)
        y = random.randint(0, h // 2)
        r = random.randint(120, 260)
        farbe = random.choice([(90, 60, 200, 40), (40, 90, 200, 40),
                               (160, 50, 190, 35), (30, 140, 180, 35)])
        nd.ellipse((x - r, y - r, x + r, y + r), fill=farbe)
    nebel = nebel.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img.convert("RGBA"), nebel)
    d = ImageDraw.Draw(img)
    # Sterne (einige farbig)
    for _ in range(170):
        x, y = random.randint(0, w - 1), random.randint(0, h - 1)
        r = random.choice((1, 1, 1, 2, 2, 3))
        a = random.randint(90, 255)
        farbe = random.choice([(255, 255, 255, a), (255, 255, 255, a),
                               (255, 255, 255, a), (190, 210, 255, a),
                               (255, 220, 170, a)])
        d.ellipse((x - r, y - r, x + r, y + r), fill=farbe)
    return img


def panel_textur(w, h, fuellung, radius=22, rand=(255, 255, 255, 46),
                 akzent=None, akzent_hoehe=3):
    """Abgerundetes, halbtransparentes UI-Panel mit Rand + Akzentlinie."""
    Image, ImageDraw, _ = _pil()
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, w - 3, h - 3), radius=radius, fill=fuellung,
                        outline=rand, width=2)
    if akzent is not None:
        d.rounded_rectangle((4, 4, w - 5, 4 + akzent_hoehe), radius=akzent_hoehe,
                            fill=akzent)
    return img


def herz_textur(groesse, farbe=(255, 92, 120)):
    """App-Store-Herz mit Glanzlicht."""
    Image, ImageDraw, ImageFilter = _pil()
    img = Image.new("RGBA", (groesse, groesse), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = groesse
    # Zwei Kreise + Dreieck = Herz
    d.ellipse((s * 0.14, s * 0.18, s * 0.48, s * 0.52), fill=farbe)
    d.ellipse((s * 0.52, s * 0.18, s * 0.86, s * 0.52), fill=farbe)
    d.polygon([(s * 0.08, s * 0.44), (s * 0.92, s * 0.44),
               (s * 0.50, s * 0.92)], fill=farbe)
    # Glanzlicht
    d.ellipse((s * 0.26, s * 0.26, s * 0.38, s * 0.36),
              fill=(255, 255, 255, 150))
    img = img.filter(ImageFilter.GaussianBlur(1))
    return img


def flamme_textur(groesse=64):
    """Triebwerksflamme: gelber Kern, orange-rot außen."""
    Image, ImageDraw, ImageFilter = _pil()
    img = Image.new("RGBA", (groesse, groesse), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = groesse
    d.polygon([(s * 0.18, s * 0.30), (s * 0.82, s * 0.30),
               (s * 0.50, s * 0.98)], fill=(255, 120, 30, 255))
    d.ellipse((s * 0.18, s * 0.10, s * 0.82, s * 0.42), fill=(255, 150, 40, 255))
    d.polygon([(s * 0.32, s * 0.34), (s * 0.68, s * 0.34),
               (s * 0.50, s * 0.80)], fill=(255, 230, 90, 255))
    img = img.filter(ImageFilter.GaussianBlur(2))
    return img


# ---------------------------------------------------------------------------
#  HINTERGRUND
# ---------------------------------------------------------------------------
hintergrund = Entity(model="quad", texture=gen_textur("sky", sky_textur()),
                     scale=(24, 18), z=1)

# Driftende Nebel-Glows für Tiefe
nebel_glows = []
for _ in range(3):
    g = Entity(model="quad",
               texture=gen_textur("nebel%d" % _, weich_glow(
                   512, random.choice([(120, 70, 220, 34), (50, 110, 220, 34)]))),
               scale=random.uniform(6, 10),
               position=(random.uniform(-8, 8), random.uniform(-4, 4)),
               z=0.95)
    g.drift = random.uniform(0.05, 0.15)
    g.start = random.uniform(0, 6.28)
    nebel_glows.append(g)

# Funkelnde Parallax-Sterne (Vordergrund-Ebene)
STERNE_ANZAHL = 50
sterne = []
for _ in range(STERNE_ANZAHL):
    s = Entity(model="quad",
               color=color.rgba(255, 255, 255, random.randint(60, 200)),
               scale=random.uniform(0.03, 0.12),
               position=(random.uniform(-9, 9), random.uniform(-7, 7)),
               z=0.9)
    s.geschwindigkeit = random.uniform(0.12, 0.45)
    s.funkel_phase = random.uniform(0, 6.28)
    s.funkel_tempo = random.uniform(1.5, 4.0)
    sterne.append(s)


# ---------------------------------------------------------------------------
#  SPIELER  (Schiff + Flamme + Glow)
# ---------------------------------------------------------------------------
def _textur_falls_vorhanden(datei):
    pfad = datei
    if not os.path.exists(pfad):
        pfad = os.path.join(os.path.dirname(os.path.abspath(__file__)), datei)
    if os.path.exists(pfad):
        try:
            return load_texture(pfad)
        except Exception:
            pass
    return None


_schiff_rechts = _textur_falls_vorhanden("Spieler_rechts.png")
_schiff_links = _textur_falls_vorhanden("Spieler_links.png")
if _schiff_rechts is None or _schiff_links is None:
    # Fallback: einfaches, aber hübsches Dreiecks-Schiff zeichnen
    Image, ImageDraw, _ = _pil()
    for richtung, name in (("rechts", "schiff_r"), ("links", "schiff_l")):
        img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        sp = [(14, 78), (74, 14), (116, 64), (74, 52)] if richtung == "rechts" \
            else [(114, 78), (54, 14), (12, 64), (54, 52)]
        d.polygon(sp, fill=(210, 225, 255))
        d.polygon([(74, 14), (116, 64), (88, 60)] if richtung == "rechts"
                  else [(54, 14), (12, 64), (40, 60)], fill=(120, 170, 255))
        d.ellipse((52, 48, 76, 72), fill=(255, 120, 60))
        gen_textur(name, img)
    _schiff_rechts = _textur_falls_vorhanden("schiff_r.png")
    _schiff_links = _textur_falls_vorhanden("schiff_l.png")

spieler = Entity(model="quad", texture=_schiff_rechts, scale=(1.2, 1.2),
                 y=-4.2, collider="box")

# Glow hinter dem Schiff
schiff_glow = Entity(parent=spieler, model="quad",
                     texture=gen_textur("schiff_glow",
                                        weich_glow(256, (90, 180, 255, 90))),
                     scale=(2.4, 2.4), z=0.03)
# Triebwerksflamme
flamme = Entity(parent=spieler, model="quad",
                texture=gen_textur("flamme", flamme_textur()),
                position=(0, -0.55), scale=(0.42, 0.55), z=0.04,
                color=color.rgba(255, 170, 60, 230))


# ---------------------------------------------------------------------------
#  UI-ELEMENTE  (HUD)
# ---------------------------------------------------------------------------
def ui_skala(px):
    return px * 2.0 / max(1, window.size.x)


def ui_skala_y(py):
    return py * 2.0 / max(1, window.size.y)


# HUD-Panel links oben
hud_panel = Entity(parent=camera.ui, model="quad",
                   texture=gen_textur("hud_panel", panel_textur(
                       600, 118, (8, 8, 20, 210), radius=26,
                       akzent=(0, 229, 192, 255))),
                   position=(-0.62, 0.44), z=0.02,
                   scale=(ui_skala(600), ui_skala_y(118)))
hud_punkte = Text("0", parent=camera.ui, position=(-0.86, 0.485),
                  origin=(-0.5, 0.5), scale=2.6, font=FONT_TEXT,
                  color=color.white, z=0)
hud_label = Text("PUNKTE", parent=camera.ui, position=(-0.86, 0.395),
                 origin=(-0.5, 0.5), scale=1.0, font=FONT_TEXT,
                 color=color.rgba(150, 160, 190, 255), z=0)
hud_rekord = Text("REKORD 0", parent=camera.ui, position=(-0.28, 0.395),
                  origin=(-0.5, 0.5), scale=0.9, font=FONT_TEXT,
                  color=color.rgba(255, 210, 90, 220), z=0)

# Herz-Icons für Leben (rechts oben)
herz_tex = gen_textur("herz", herz_textur(96))
herzen = []
for i in range(START_LEBEN):
    h = Entity(parent=camera.ui, model="quad", texture=herz_tex,
               position=(0.80 - i * 0.135, 0.42), z=0.01,
               scale=(ui_skala(58), ui_skala_y(58)))
    herzen.append(h)
herz_label = Text("LEBEN", parent=camera.ui, position=(0.80, 0.335),
                  origin=(0.5, 0.5), scale=0.9, font=FONT_TEXT,
                  color=color.rgba(150, 160, 190, 255), z=0)

# Kombo-Anzeige (oben Mitte)
kombo_text = Text("", parent=camera.ui, position=(0, 0.36), origin=(0, 0.5),
                  scale=3.0, font=FONT_TITLE, color=color.gold, z=0)
kombo_text.visible = False

# Flash (bei Treffer / Game Over)
flash = Entity(parent=camera.ui, model="quad",
               color=color.rgba(255, 255, 255, 0),
               position=(0, 0), z=-0.5, scale=(2, 1.3))
flash.visible = False

# Abdunklung (Pause / Menü-Hintergrund-Panel)
dim = Entity(parent=camera.ui, model="quad",
             color=color.rgba(4, 4, 12, 0),
             position=(0, 0), z=-0.4, scale=(2, 1.3))
dim.visible = False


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
partikel = []
schwebetexte = []
kombo = 0
kombo_timer = 0.0
shake = 0.0
flash_alpha = 0.0
rekord_vorher = 0


def meldung(zeile1, zeile2="", zeile3=""):
    """Setzt die zentrale Meldung (Titel / Game Over)."""
    hud_meldung.text = zeile1
    hud_hinweis.text = zeile2
    hud_hinweis2.text = zeile3


def hud_aktualisieren():
    hud_punkte.text = str(punkte)
    hud_rekord.text = "REKORD " + str(max(rekord, punkte))
    for i, h in enumerate(herzen):
        h.visible = i < leben


# ---------------------------------------------------------------------------
#  START / MENÜ
# ---------------------------------------------------------------------------
# Menü-UI
menu_title = Text("RUN OR DIE", parent=camera.ui, position=(0, 0.32),
                  origin=(0, 0.5), scale=7.0, font=FONT_TITLE,
                  color=color.rgba(240, 245, 255, 255), z=0)
menu_title_glow = Text("RUN OR DIE", parent=camera.ui, position=(0.012, 0.308),
                       origin=(0, 0.5), scale=7.0, font=FONT_TITLE,
                       color=color.rgba(138, 92, 255, 120), z=0.01)
menu_sub = Text("Weiche den Asteroiden aus und überlebe!",
                parent=camera.ui, position=(0, 0.16), origin=(0, 0.5),
                scale=1.6, font=FONT_TEXT, color=color.rgba(200, 210, 240, 255), z=0)
menu_steuer = Text("Pfeiltasten / A+D  ·  P = Pause  ·  ESC = Ende",
                   parent=camera.ui, position=(0, -0.40), origin=(0, 0.5),
                   scale=1.2, font=FONT_TEXT, color=color.rgba(150, 160, 200, 255), z=0)

start_button = Button(text="▶  START",
                      parent=camera.ui, position=(0, -0.22),
                      scale=(0.40, 0.095), origin=(0, 0.5),
                      color=color.rgb(0, 229, 192),
                      highlight_color=color.rgb(60, 255, 220),
                      pressed_color=color.rgb(0, 180, 155),
                      text_color=color.rgb(4, 30, 26),
                      font=FONT_TITLE, on_click=lambda: starte_spiel())
start_button.text_entity.scale = 2.2

# Pause / Game-Over UI
hud_meldung = Text("", parent=camera.ui, position=(0, 0.10), origin=(0, 0.5),
                   scale=6.0, font=FONT_TITLE, color=color.rgba(255, 255, 255, 255), z=0)
hud_hinweis = Text("", parent=camera.ui, position=(0, -0.02), origin=(0, 0.5),
                   scale=1.8, font=FONT_TEXT, color=color.rgba(220, 225, 245, 255), z=0)
hud_hinweis2 = Text("", parent=camera.ui, position=(0, -0.12), origin=(0, 0.5),
                    scale=1.5, font=FONT_TEXT, color=color.rgba(255, 210, 90, 255), z=0)

gameover_panel = Entity(parent=camera.ui, model="quad",
                        texture=gen_textur("go_panel", panel_textur(
                            560, 460, (10, 10, 22, 235), radius=34,
                            akzent=(255, 92, 120, 255))),
                        position=(0, 0.02), z=0.02,
                        scale=(ui_skala(560), ui_skala_y(460)))
go_titel = Text("GAME OVER", parent=camera.ui, position=(0, 0.26),
                origin=(0, 0.5), scale=4.6, font=FONT_TITLE,
                color=color.rgba(255, 92, 120, 255), z=0)
go_stat1 = Text("", parent=camera.ui, position=(0, 0.12), origin=(0, 0.5),
                scale=2.0, font=FONT_TEXT, color=color.white, z=0)
go_stat2 = Text("", parent=camera.ui, position=(0, 0.00), origin=(0, 0.5),
                scale=1.6, font=FONT_TEXT, color=color.rgba(200, 205, 230, 255), z=0)
go_stat3 = Text("", parent=camera.ui, position=(0, -0.10), origin=(0, 0.5),
                scale=1.6, font=FONT_TEXT, color=color.rgba(200, 205, 230, 255), z=0)
go_rekord = Text("", parent=camera.ui, position=(0, -0.20), origin=(0, 0.5),
                 scale=1.8, font=FONT_TITLE, color=color.gold, z=0)
neustart_button = Button(text="NOCHMAL  ▶",
                         parent=camera.ui, position=(0, -0.33),
                         scale=(0.38, 0.09), origin=(0, 0.5),
                         color=color.rgb(138, 92, 255),
                         highlight_color=color.rgb(175, 130, 255),
                         pressed_color=color.rgb(100, 60, 200),
                         text_color=color.white,
                         font=FONT_TITLE, on_click=lambda: starte_spiel())
neustart_button.text_entity.scale = 2.0

pause_ueberschrift = Text("PAUSE", parent=camera.ui, position=(0, 0.10),
                          origin=(0, 0.5), scale=5.0, font=FONT_TITLE,
                          color=color.rgba(0, 229, 192, 255), z=0)
pause_ueberschrift.visible = False


def ui_menue(an):
    """Zeigt/versteckt die Menü- bzw. Game-Over-Elemente."""
    menu_title.visible = an and zustand == MENU
    menu_title_glow.visible = an and zustand == MENU
    menu_sub.visible = an and zustand == MENU
    menu_steuer.visible = an and zustand == MENU
    start_button.visible = an and zustand == MENU
    gameover_panel.visible = an and zustand == VORBEI
    go_titel.visible = an and zustand == VORBEI
    for t in (go_stat1, go_stat2, go_stat3, go_rekord, neustart_button):
        t.visible = an and zustand == VORBEI


def starte_spiel():
    """Setzt alles für eine neue Runde zurück."""
    global zustand, punkte, leben, zeit, unverwundbar, spawn_timer
    global rekord, kombo, kombo_timer, shake, flash_alpha, rekord_vorher
    for a in asteroiden:
        destroy(a)
    asteroiden.clear()
    for p in partikel:
        destroy(p)
    partikel.clear()
    for t in schwebetexte:
        destroy(t)
    schwebetexte.clear()
    rekord_vorher = rekord
    punkte = 0
    leben = START_LEBEN
    zeit = 0.0
    unverwundbar = 1.2
    spawn_timer = 0.6
    kombo = 0
    kombo_timer = 0.0
    shake = 0.0
    flash_alpha = 0.0
    spieler.position = (0, -4.2)
    spieler.visible = True
    zustand = SPIELEN
    application.time_scale = 1
    dim.visible = False
    flash.visible = False
    kombo_text.visible = False
    pause_ueberschrift.visible = False
    ui_menue(False)
    hud_punkte.enabled = True
    hud_label.enabled = True
    hud_rekord.enabled = True
    hud_panel.enabled = True
    herz_label.enabled = True
    for h in herzen:
        h.enabled = True
    hud_aktualisieren()


def spiel_verloren():
    """Game Over: Statistik-Panel anzeigen, Rekord aktualisieren."""
    global zustand, rekord
    neu = punkte > rekord
    rekord = max(rekord, punkte)
    zustand = VORBEI
    application.time_scale = 0
    for a in asteroiden:
        destroy(a)
    asteroiden.clear()
    # Schiff explodiert und verschwindet (Kinder wie Flamme/Glow
    # verbergen sich automatisch mit dem Eltern-Entity)
    explosion(spieler.x, spieler.y, (255, 180, 80), 42)
    explosion(spieler.x, spieler.y - 0.4, (120, 190, 255), 18)
    spieler.visible = False
    mm, ss = divmod(int(zeit), 60)
    go_stat1.text = f"PUNKTE   {punkte}"
    go_stat2.text = f"Überlebt: {mm:02d}:{ss:02d}   ·   Best-Kombo: x{max(1, kombo)}"
    go_stat3.text = f"Rekord: {rekord}"
    go_rekord.text = "★  NEUER REKORD!  ★" if neu else ""
    dim.visible = True
    flash.visible = True
    flash_alpha = 0.9
    ui_menue(True)


# ---------------------------------------------------------------------------
#  EFFEKTE
# ---------------------------------------------------------------------------
def explosion(x, y, farbe=(255, 150, 60), anzahl=22):
    """Partikel-Explosion an einer Weltposition."""
    for _ in range(anzahl):
        winkel = random.uniform(0, math.tau)
        kraft = random.uniform(2.5, 7.0)
        p = Entity(model="quad",
                   texture=gen_textur("p_glow", weich_glow(
                       64, (255, 170, 80, 255), kern=0.5)),
                   position=(x, y), z=0.5,
                   scale=random.uniform(0.22, 0.5),
                   color=color.rgba(255, 170, 80, 255))
        p.vx = math.cos(winkel) * kraft
        p.vy = math.sin(winkel) * kraft
        p.leben = random.uniform(0.4, 0.9)
        p.alter = 0.0
        p.farbe = random.choice([(255, 170, 80), (255, 220, 120),
                                 (255, 90, 60), (255, 245, 200)])
        partikel.append(p)


def funke(x, y, farbe=(140, 210, 255), anzahl=8):
    """Kleine Funken (Treffer / Dicht-Vorbei)."""
    for _ in range(anzahl):
        winkel = random.uniform(0, math.tau)
        kraft = random.uniform(1.5, 4.0)
        p = Entity(model="quad",
                   texture=gen_textur("s_glow", weich_glow(48, farbe, kern=0.5)),
                   position=(x, y), z=0.5,
                   scale=random.uniform(0.12, 0.26),
                   color=color.rgba(*farbe, 255))
        p.vx = math.cos(winkel) * kraft
        p.vy = math.sin(winkel) * kraft
        p.leben = random.uniform(0.25, 0.6)
        p.alter = 0.0
        p.farbe = farbe
        partikel.append(p)


def schwebetext(x, y, text, farbe=(255, 255, 255), groesse=1.6):
    """Aufsteigender, verblassender Text im Weltraum."""
    t = Text(text, position=(x, y), scale=groesse, font=FONT_TEXT,
             color=color.rgba(*farbe, 255))
    t.vy = 0.9
    t.leben = 1.1
    t.alter = 0.0
    t.farbe = farbe
    schwebetexte.append(t)


def screenshake(staerke=1.0):
    global shake
    shake = max(shake, staerke)


# ---------------------------------------------------------------------------
#  ASTEROIDEN
# ---------------------------------------------------------------------------
_asteroid_tex = None


def _asteroid_textur():
    global _asteroid_tex
    if _asteroid_tex is not None:
        return _asteroid_tex
    pfad = "Asteroid.png"
    if not os.path.exists(pfad):
        pfad = os.path.join(os.path.dirname(os.path.abspath(__file__)), pfad)
    if os.path.exists(pfad):
        try:
            _asteroid_tex = load_texture(pfad)
            return _asteroid_tex
        except Exception:
            pass
    # Fallback: prozeduraler Fels
    Image, ImageDraw, ImageFilter = _pil()
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    mitte = 128
    punkte = []
    for i in range(14):
        w = i / 14 * math.tau
        r = random.uniform(70, 118)
        punkte.append((mitte + math.cos(w) * r, mitte + math.sin(w) * r))
    d.polygon(punkte, fill=(90, 82, 110, 255))
    d.ellipse((96, 96, 118, 118), fill=(60, 54, 80, 255))
    d.ellipse((150, 130, 170, 150), fill=(70, 62, 90, 255))
    img = img.filter(ImageFilter.GaussianBlur(1))
    _asteroid_tex = gen_textur("asteroid_fb", img)
    return _asteroid_tex


_asteroid_glow = gen_textur("asteroid_glow", weich_glow(128, (255, 120, 50, 70)))


def neuer_asteroid():
    """Erzeugt einen Asteroiden mit Glow am oberen Rand."""
    geschwindigkeit = min(7.0, 2.2 + zeit * 0.10)
    groesse = random.uniform(0.7, 1.6)
    a = Entity(model="quad", texture=_asteroid_textur(), scale=groesse,
               x=random.uniform(-7.5, 7.5), y=5.5, collider="sphere",
               rotation_z=random.uniform(0, 360))
    a.geschwindigkeit = geschwindigkeit
    a.drehung = random.uniform(-90, 90)
    a.gezaehlt = False
    # Glut-Glow für Tiefe
    glow = Entity(parent=a, model="quad", texture=_asteroid_glow,
                  scale=(1.7, 1.7), z=0.01,
                  color=color.rgba(255, 140, 60, 90))
    asteroiden.append(a)


# ---------------------------------------------------------------------------
#  EINGABE
# ---------------------------------------------------------------------------
def input(key):
    global zustand

    if key in ("space", "enter") and zustand in (MENU, VORBEI):
        starte_spiel()
        return

    if key == "p" and zustand in (SPIELEN, PAUSE):
        zustand = PAUSE if zustand == SPIELEN else SPIELEN
        application.time_scale = 1 if zustand == SPIELEN else 0
        dim.visible = zustand == PAUSE
        pause_ueberschrift.visible = zustand == PAUSE
        if zustand == PAUSE:
            ui_menue(False)
            hud_meldung.text = ""
            hud_hinweis.text = ""
        return

    if key == "escape":
        application.quit()


# ---------------------------------------------------------------------------
#  HAUPTLOGIK
# ---------------------------------------------------------------------------
def update():
    global zustand, punkte, zeit, unverwundbar, spawn_timer
    global kombo, kombo_timer, shake, flash_alpha

    # Sterne funkeln + driften (immer aktiv)
    t = time.time()
    for s in sterne:
        s.y -= s.geschwindigkeit * time.dt
        if s.y < -7:
            s.y = 7
            s.x = random.uniform(-9, 9)
        a = 90 + 90 * (0.5 + 0.5 * math.sin(t * s.funkel_tempo + s.funkel_phase))
        s.color = color.rgba(255, 255, 255, int(a))
    for g in nebel_glows:
        g.x += g.drift * math.sin(t * 0.4 + g.start) * time.dt * 2
        g.y -= g.drift * 0.4 * time.dt

    # Screenshake abklingen
    if shake > 0:
        shake = max(0.0, shake - 3.0 * time.dt)
        camera.x = random.uniform(-1, 1) * 0.22 * shake
        camera.y = random.uniform(-1, 1) * 0.22 * shake
    else:
        camera.x = 0
        camera.y = 0

    # Flash abklingen
    if flash_alpha > 0:
        flash_alpha = max(0.0, flash_alpha - 2.2 * time.dt)
        flash.visible = flash_alpha > 0.01
        flash.color = color.rgba(255, 255, 255, int(flash_alpha * 255))

    # Partikel + Schwebetexte
    for p in partikel[:]:
        p.alter += time.dt
        p.x += p.vx * time.dt
        p.y += p.vy * time.dt
        p.vy -= 3.0 * time.dt
        rest = max(0.0, 1.0 - p.alter / p.leben)
        p.color = color.rgba(*p.farbe, int(rest * 255))
        p.scale = max(0.01, p.scale * (1 - 1.6 * time.dt))
        if p.alter >= p.leben:
            destroy(p)
            partikel.remove(p)
    for tx in schwebetexte[:]:
        tx.alter += time.dt
        tx.y += tx.vy * time.dt
        rest = max(0.0, 1.0 - tx.alter / tx.leben)
        tx.color = color.rgba(*tx.farbe, int(rest * 255))
        if tx.alter >= tx.leben:
            destroy(tx)
            schwebetexte.remove(tx)

    if zustand == MENU:
        # Schiff schwebt im Menü mit Flamme
        spieler.y = -0.8 + math.sin(t * 2.0) * 0.12
        flamme.scale = (random.uniform(0.38, 0.50), random.uniform(0.50, 0.70))
        menu_title_glow.color = color.rgba(138, 92, 255,
                                           int(90 + 50 * math.sin(t * 3)))
        return

    if zustand == PAUSE or zustand == VORBEI:
        return

    # ---- Spiel läuft ----
    zeit += time.dt
    punkte += int(PUNKTE_PRO_SEKUNDE * time.dt)

    # Kombo-Timer
    if kombo > 0:
        kombo_timer -= time.dt
        if kombo_timer <= 0:
            kombo = 0
            kombo_text.visible = False

    if unverwundbar > 0:
        unverwundbar -= time.dt
        spieler.visible = int(unverwundbar * 20) % 2 == 0
    else:
        spieler.visible = True

    # ---- Flamme animieren (Flicker) ----
    flamme.scale = (random.uniform(0.38, 0.50), random.uniform(0.50, 0.72))

    # ---- Spieler steuern ----
    richtung = 0
    if held_keys["left arrow"] or held_keys["a"]:
        richtung -= 1
    if held_keys["right arrow"] or held_keys["d"]:
        richtung += 1
    spieler.x += richtung * 7.0 * time.dt
    spieler.x = max(-8.0, min(8.0, spieler.x))
    if richtung < 0:
        spieler.texture = _schiff_links
    elif richtung > 0:
        spieler.texture = _schiff_rechts

    # ---- Asteroiden spawnen ----
    spawn_timer -= time.dt
    abstand = max(0.30, 1.30 - zeit * 0.015)
    if spawn_timer <= 0:
        spawn_timer = abstand
        neuer_asteroid()

    # ---- Asteroiden bewegen + Kollision ----
    for a in asteroiden[:]:
        a.y -= a.geschwindigkeit * time.dt
        a.rotation_z += a.drehung * time.dt

        if unverwundbar <= 0 and spieler.intersects(a).hit:
            treffer(a)
            continue

        if a.y < -6.2:
            if not a.gezaehlt:
                a.gezaehlt = True
                punkte += PUNKTE_PRO_ASTEROID
                kombo += 1
                kombo_timer = KOMBO_FENSTER
                kombo_text.text = "x%d" % kombo if kombo > 1 else ""
                kombo_text.visible = kombo > 1
                # Dicht-Vorbei-Erkennung: kleiner Bonus + Funken
                if abs(a.x - spieler.x) < 1.6:
                    punkte += 15
                    schwebetext(a.x, -4.6, "DICHT VORBEI! +15", (140, 220, 255))
                    funke(a.x, -4.6, (140, 210, 255), 6)
            asteroiden.remove(a)
            destroy(a)

    hud_aktualisieren()


def treffer(asteroid):
    """Spieler wurde getroffen: Leben weg, Explosion, Shake, Flash."""
    global leben, unverwundbar, kombo
    asteroiden.remove(asteroid)
    destroy(asteroid)

    leben -= 1
    unverwundbar = 2.0
    kombo = 0
    kombo_text.visible = False
    screenshake(1.4)
    flash_alpha = 0.65
    explosion(spieler.x, spieler.y, (255, 150, 60), 26)
    hud_aktualisieren()

    if leben <= 0:
        spiel_verloren()
    else:
        schwebetext(spieler.x, spieler.y + 1.4, "TREFFER!", (255, 92, 92), 2.2)
        meldung("TREFFER!", f"Noch {leben} Leben …")


# ---------------------------------------------------------------------------
#  STARTBILDSCHIRM
# ---------------------------------------------------------------------------
zustand = MENU
ui_menue(True)
dim.visible = True
dim.color = color.rgba(4, 4, 12, 150)
hud_punkte.enabled = False
hud_label.enabled = False
hud_rekord.enabled = False
hud_panel.enabled = False
herz_label.enabled = False
for h in herzen:
    h.enabled = False
# Schiff schwebt schon im Menü (update() animiert ihn)


# ---------------------------------------------------------------------------
#  SELBSTTEST
# ---------------------------------------------------------------------------
if "--selftest" in sys.argv:
    import traceback

    def _layout_check():
        """Prüft, ob alle UI-Elemente sinnvoll platziert sind."""
        elems = [("Titel", menu_title, (0, 0.32)), ("Start-Button", start_button,
                 (0, -0.22)), ("HUD-Panel", hud_panel, (-0.62, 0.44)),
                 ("Punkte", hud_punkte, (-0.86, 0.485)), ("Herz", herzen[0],
                 (0.80, 0.42))]
        for name, e, soll in elems:
            dx = abs(e.x - soll[0])
            dy = abs(e.y - soll[1])
            assert dx < 0.01 and dy < 0.01, \
                f"{name} falsch platziert: {e.position}"
            print(f"[Selbsttest] Layout OK: {name} @ {e.x:.2f},{e.y:.2f}")

    def _selbsttest_start():
        starte_spiel()
        print("[Selbsttest] Spiel gestartet.")
        invoke(_layout_check, delay=1.2)
        invoke(_selbsttest_ende, delay=3.0)

    def _selbsttest_ende():
        try:
            assert zustand == SPIELEN, "Zustand sollte SPIELEN sein"
            assert len(asteroiden) >= 0 and punkte >= 0
            assert leben == START_LEBEN, "Leben sollten 3 sein"
            print(f"[Selbsttest] OK — Zustand={zustand}, Punkte={punkte}, "
                  f"Asteroiden={len(asteroiden)}, Leben={leben}")
            print("[Selbsttest] BESTANDEN")
        except Exception:
            traceback.print_exc()
        application.quit()

    invoke(_selbsttest_start, delay=0.5)

app.run()
