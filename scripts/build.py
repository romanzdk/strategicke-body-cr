import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LON_MIN, LON_MAX = 11.95, 19.00
LAT_MIN, LAT_MAX = 48.45, 51.15
COS_LAT = math.cos(math.radians(49.8))

SVG_W = 920
SVG_H = 540
PAD_X = 28
PAD_Y = 22

SPAN_X = (LON_MAX - LON_MIN) * COS_LAT
SPAN_Y = LAT_MAX - LAT_MIN
SCALE = min((SVG_W - 2 * PAD_X) / SPAN_X, (SVG_H - 2 * PAD_Y) / SPAN_Y)
OFFSET_X = (SVG_W - SPAN_X * SCALE) / 2
OFFSET_Y = (SVG_H - SPAN_Y * SCALE) / 2


def proj(lon: float, lat: float) -> tuple[float, float]:
    x = OFFSET_X + (lon - LON_MIN) * COS_LAT * SCALE
    y = OFFSET_Y + (LAT_MAX - lat) * SCALE
    return (round(x, 1), round(y, 1))


def perp_dist(pt, start, end):
    x, y = pt
    x1, y1 = start
    x2, y2 = end
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(x - x1, y - y1)
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))


def rdp(points, eps):
    if len(points) < 3:
        return points
    dmax = 0.0
    idx = 0
    for i in range(1, len(points) - 1):
        d = perp_dist(points[i], points[0], points[-1])
        if d > dmax:
            dmax = d
            idx = i
    if dmax > eps:
        left = rdp(points[: idx + 1], eps)
        right = rdp(points[idx:], eps)
        return left[:-1] + right
    return [points[0], points[-1]]


def ring_to_path(ring, eps=1.5):
    pts = [proj(lon, lat) for lon, lat in ring]
    simp = rdp(pts, eps)
    if len(simp) < 3:
        return ""
    cmds = [f"M{simp[0][0]},{simp[0][1]}"] + [f"L{x},{y}" for x, y in simp[1:]]
    cmds.append("Z")
    return "".join(cmds)


KRAJ_SHELTERS = {
    "Hlavní město Praha": {"short": "Praha", "total": 672, "public": 478, "cap": 129416, "tier": 4, "extra": "+ ~332 tis. metro a ~15 tis. Strahovský tunel", "note": "Zdaleka největší kapacita v ČR. Kromě 672 stálých krytů tvoří páteř Ochranný systém metra (OSM) a Strahovský tunel."},
    "Ústecký kraj": {"short": "Ústecký", "total": 143, "public": 69, "cap": 25981, "tier": 3, "extra": "", "note": "Druhý nejvyšší počet stálých krytů v ČR – pozůstatek husté civilní obrany průmyslových oblastí a sídlišť."},
    "Plzeňský kraj": {"short": "Plzeňský", "total": 97, "public": 52, "cap": 23445, "tier": 3, "extra": "", "note": "Dobře zmapovaná městská síť v Plzni (veřejná vrstva na gis.plzen.eu)."},
    "Středočeský kraj": {"short": "Středočeský", "total": 119, "public": 54, "cap": 21756, "tier": 3, "extra": "", "note": "Kryty rozptýlené v okresních městech a průmyslových podnicích kolem Prahy."},
    "Moravskoslezský kraj": {"short": "Moravskoslezský", "total": 100, "public": 17, "cap": 19820, "tier": 3, "extra": "", "note": "Většina kapacity spadá pod průmyslové podniky a sídliště; jen 17 krytů je čistě veřejných."},
    "Zlínský kraj": {"short": "Zlínský", "total": 42, "public": 15, "cap": 17145, "tier": 2, "extra": "", "note": "Menší počet větších podnikových a městských krytů (Zlín, Vsetín, Uherské Hradiště)."},
    "Olomoucký kraj": {"short": "Olomoucký", "total": 60, "public": 33, "cap": 16296, "tier": 2, "extra": "", "note": "Střední pokrytí soustředěné do Olomouce, Přerova a Prostějova."},
    "Karlovarský kraj": {"short": "Karlovarský", "total": 67, "public": 36, "cap": 14908, "tier": 2, "extra": "", "note": "V poměru k počtu obyvatel jedno z vyšších pokrytí mimo Prahu (~5 % populace)."},
    "Jihomoravský kraj": {"short": "Jihomoravský", "total": 105, "public": 58, "cap": 14776, "tier": 2, "extra": "", "note": "Soustředěno hlavně v Brně (štola Denis, kryt 10-Z, Stránská skála), na venkově velmi řídké."},
    "Pardubický kraj": {"short": "Pardubický", "total": 63, "public": 25, "cap": 11278, "tier": 2, "extra": "", "note": "Hlavně Pardubice a historické podnikové kryty."},
    "Kraj Vysočina": {"short": "Vysočina", "total": 49, "public": 1, "cap": 8560, "tier": 1, "extra": "", "note": "Téměř všechny kryty jsou podnikové nebo školní – pouze 1 evidovaný kryt pro širokou veřejnost."},
    "Jihočeský kraj": {"short": "Jihočeský", "total": 18, "public": 3, "cap": 5645, "tier": 1, "extra": "", "note": "Velmi nízká kapacita stálých úkrytů (jen 3 pro veřejnost)."},
    "Královéhradecký kraj": {"short": "Královéhradecký", "total": 19, "public": 8, "cap": 4180, "tier": 1, "extra": "", "note": "Jedna z nejnižších kapacit stálých krytů v ČR."},
    "Liberecký kraj": {"short": "Liberecký", "total": 3, "public": 1, "cap": 370, "tier": 0, "extra": "", "note": "Nejméně v ČR – pouhé 3 evidované stálé kryty (1 veřejný, 370 míst). Většina původních byla zrušena."},
}

UJEZDY = [
    {
        "id": "vu-hradiste",
        "cat": "ujezd",
        "name": "VÚ Hradiště (Doupovské hory)",
        "short": "VÚ Hradiště",
        "region": "Karlovarský kraj",
        "lat": 50.22,
        "lon": 13.15,
        "rx": 18,
        "ry": 13,
        "rot": -15,
        "dx": 0,
        "dy": -16,
        "anchor": "middle",
        "detail": "Největší vojenský újezd v ČR (~280 km²). Střelnice pro tanky, dělostřelectvo, těžkou techniku a spojenecká cvičení NATO.",
    },
    {
        "id": "vu-boletice",
        "cat": "ujezd",
        "name": "VÚ Boletice (Šumava)",
        "short": "VÚ Boletice",
        "region": "Jihočeský kraj",
        "lat": 48.83,
        "lon": 14.08,
        "rx": 15,
        "ry": 10,
        "rot": 15,
        "dx": 0,
        "dy": 21,
        "anchor": "middle",
        "detail": "Výcvikový prostor na jihu Čech (~165 km²) pro mechanizované jednotky a pěchotu.",
    },
    {
        "id": "vu-brezina",
        "cat": "ujezd",
        "name": "VÚ Březina (Drahanská vrchovina)",
        "short": "VÚ Březina",
        "region": "Jihomoravský kraj",
        "lat": 49.36,
        "lon": 16.95,
        "rx": 13,
        "ry": 10,
        "rot": 20,
        "dx": 15,
        "dy": 4,
        "anchor": "start",
        "detail": "Vojenský újezd u Vyškova (~150 km²), navázaný na Velitelství výcviku – Vojenskou akademii Vyškov.",
    },
    {
        "id": "vu-libava",
        "cat": "ujezd",
        "name": "VÚ Libavá (Oderské vrchy)",
        "short": "VÚ Libavá",
        "region": "Olomoucký kraj",
        "lat": 49.72,
        "lon": 17.55,
        "rx": 16,
        "ry": 11,
        "rot": -10,
        "dx": -18,
        "dy": 2,
        "anchor": "end",
        "detail": "Rozsáhlý moravský vojenský újezd (~235 km²) – hlavní výcvikový prostor 7. mechanizované brigády a tankového vojska.",
    },
]

PIPELINES = [
    {
        "id": "pipe-ikl",
        "cat": "grid",
        "name": "Ropovod IKL (západní větev z Německa / TAL)",
        "short": "Ropovod IKL",
        "region": "Plzeňský / Středočeský / Ústecký",
        "color_cls": "pipe-ikl",
        "coords": [
            (12.50, 49.66),
            (12.98, 49.76),
            (13.45, 49.87),
            (13.78, 50.14),
            (14.312, 50.252),
            (13.95, 50.42),
            (13.606, 50.568),
        ],
        "label_pt": (12.76, 49.59),
        "detail": "Západní ropovod (Ingolstadt – Kralupy – Litvínov) napojený na alpský ropovod TAL z italského Terstu. Po rozšíření TAL+ pokrývá 100 % spotřeby ropy ČR.",
    },
    {
        "id": "pipe-druzba",
        "cat": "grid",
        "name": "Ropovod Družba (východní větev)",
        "short": "Ropovod Družba",
        "region": "Jihomoravský / Vysočina / Středočeský",
        "color_cls": "pipe-druzba",
        "coords": [
            (17.13, 48.84),
            (16.75, 48.96),
            (16.45, 49.12),
            (15.98, 49.36),
            (15.58, 49.61),
            (15.42, 49.88),
            (15.10, 50.06),
            (14.312, 50.252),
        ],
        "label_pt": (16.82, 48.88),
        "detail": "Historická východní větev vstupující u Hodonína přes Vysočinu a Polabí do Centrálního tankoviště ropy v Nelahozevsi.",
    },
]

POINTS = [
    # --- KRYTY / BUNKRY ---
    {
        "id": "kryt-praha",
        "cat": "shelter",
        "name": "Praha – Metro (OSM) a 672 stálých krytů",
        "short": "Praha (Metro/kryty)",
        "region": "Hlavní město Praha",
        "lat": 50.0755,
        "lon": 14.4378,
        "dx": 9,
        "dy": 14,
        "anchor": "start",
        "detail": "Největší kapacita v ČR: 672 stálých krytů (~129 tis. míst) + Ochranný systém metra (~332 tis.) + Strahovský tunel (~15 tis.). Veřejná mapa na bezpecnost.praha.eu.",
        "major": True,
    },
    {
        "id": "kryt-brno",
        "cat": "shelter",
        "name": "Brno – kryt 10-Z, Denis a městské kryty",
        "short": "Brno (kryty)",
        "region": "Jihomoravský kraj",
        "lat": 49.1951,
        "lon": 16.6068,
        "dx": 10,
        "dy": 14,
        "anchor": "start",
        "detail": "Štolový úkryt Denis, historický kryt 10-Z pod Špilberkem, kryty pod Stránskou skálou. Celý Jihomoravský kraj má 105 stálých krytů (14 776 míst).",
        "major": True,
    },
    {
        "id": "kryt-ostrava",
        "cat": "shelter",
        "name": "Ostrava – průmyslové a sídlištní kryty",
        "short": "Ostrava (kryty)",
        "region": "Moravskoslezský kraj",
        "lat": 49.8209,
        "lon": 18.2625,
        "dx": -10,
        "dy": 14,
        "anchor": "end",
        "detail": "Moravskoslezský kraj má 100 krytů (19 820 míst), ale jen 17 čistě veřejných – většina je v průmyslových areálech a na sídlištích (Poruba, Vítkovice).",
        "major": True,
    },
    {
        "id": "kryt-plzen",
        "cat": "shelter",
        "name": "Plzeň – síť STOÚ (Bezpečná Plzeň)",
        "short": "Plzeň (kryty)",
        "region": "Plzeňský kraj",
        "lat": 49.7384,
        "lon": 13.3736,
        "dx": -10,
        "dy": 13,
        "anchor": "end",
        "detail": "Plzeňský kraj má 97 krytů (23 445 míst). Město Plzeň publikuje veřejnou mapovou vrstvu krytů na gis.plzen.eu.",
        "major": True,
    },
    {
        "id": "kryt-usti",
        "cat": "shelter",
        "name": "Ústí nad Labem – 143 krytů v kraji",
        "short": "Ústí n. L.",
        "region": "Ústecký kraj",
        "lat": 50.6607,
        "lon": 14.0323,
        "dx": 9,
        "dy": -5,
        "anchor": "start",
        "detail": "Ústecký kraj má po Praze druhý nejvyšší počet stálých krytů v ČR (143 krytů, 25 981 míst).",
        "major": False,
    },
    {
        "id": "kryt-hk",
        "cat": "shelter",
        "name": "Hradec Králové – městské kryty",
        "short": "Hradec Králové",
        "region": "Královéhradecký kraj",
        "lat": 50.2104,
        "lon": 15.8252,
        "dx": 9,
        "dy": -6,
        "anchor": "start",
        "detail": "Královéhradecký kraj má jen 19 evidovaných stálých krytů (4 180 míst).",
        "major": False,
    },
    {
        "id": "kryt-cb",
        "cat": "shelter",
        "name": "České Budějovice – městské kryty",
        "short": "Č. Budějovice",
        "region": "Jihočeský kraj",
        "lat": 48.9745,
        "lon": 14.4743,
        "dx": 10,
        "dy": 12,
        "anchor": "start",
        "detail": "Jihočeský kraj má jen 18 stálých krytů (pouze 3 veřejné, celkem 5 645 míst).",
        "major": False,
    },
    {
        "id": "kryt-kraliky",
        "cat": "shelter",
        "name": "Pohraniční opevnění (Králicko / Náchodsko)",
        "short": "Bunkry 1938 (hist.)",
        "region": "Pardubický / Královéhradecký",
        "lat": 50.083,
        "lon": 16.76,
        "dx": -9,
        "dy": -8,
        "anchor": "end",
        "detail": "Betonové bunkry a dělostřelecké tvrze z 30. let (Bouda, Hůrka, Dobrošov, Hanička). Jde o historická muzea, nikoli aktivní moderní kryty CO.",
        "major": False,
    },

    # --- VOJENSKÉ ZÁKLADNY AČR ---
    {
        "id": "mil-caslav",
        "cat": "military",
        "name": "Čáslav – 21. základna taktického letectva",
        "short": "Čáslav (stíhačky)",
        "region": "Středočeský kraj",
        "lat": 49.9396,
        "lon": 15.3818,
        "dx": -9,
        "dy": 14,
        "anchor": "end",
        "detail": "Klíčová letecká základna AČR – stíhačky JAS-39 Gripen, bitevníky L-159 ALCA, připravovaná základna pro F-35.",
        "major": True,
    },
    {
        "id": "mil-namest",
        "cat": "military",
        "name": "Náměšť nad Oslavou – 22. základna vrtulníkového letectva",
        "short": "Náměšť (vrtulníky)",
        "region": "Kraj Vysočina",
        "lat": 49.1659,
        "lon": 16.1249,
        "dx": -10,
        "dy": -7,
        "anchor": "end",
        "detail": "Hlavní vrtulníková základna AČR – bitevní vrtulníky AH-1Z Viper, víceúčelové UH-1Y Venom a Mi-171Š.",
        "major": True,
    },
    {
        "id": "mil-kbely",
        "cat": "military",
        "name": "Praha-Kbely & Generální štáb / MO",
        "short": "Kbely / GŠ AČR",
        "region": "Hlavní město Praha",
        "lat": 50.1214,
        "lon": 14.5436,
        "dx": 8,
        "dy": -16,
        "anchor": "start",
        "detail": "24. základna dopravního letectva (CASA, vládní letka) a centrální velení AČR (Generální štáb, Ministerstvo obrany).",
        "major": True,
    },
    {
        "id": "mil-strakonice",
        "cat": "military",
        "name": "Strakonice – 25. protiletadlový raketový pluk",
        "short": "Strakonice (PVO)",
        "region": "Jihočeský kraj",
        "lat": 49.2614,
        "lon": 13.9024,
        "dx": -10,
        "dy": 4,
        "anchor": "end",
        "detail": "Jediný protiletadlový raketový pluk AČR (systémy SPYDER, RBS-70NG) zajišťující protivzdušnou obranu státu.",
        "major": True,
    },
    {
        "id": "mil-zatec",
        "cat": "military",
        "name": "Žatec – 4. brigáda rychlého nasazení",
        "short": "Žatec (4. brn)",
        "region": "Ústecký kraj",
        "lat": 50.3272,
        "lon": 13.5458,
        "dx": 10,
        "dy": 12,
        "anchor": "start",
        "detail": "Velitelství 4. brigády rychlého nasazení a 41. mechanizovaný prapor (kolová obrněná vozidla Pandur II).",
        "major": False,
    },
    {
        "id": "mil-praslavice",
        "cat": "military",
        "name": "Přáslavice / Hranice / Olomouc – 7. mech. brigáda",
        "short": "Olomoucko (tanky)",
        "region": "Olomoucký kraj",
        "lat": 49.585,
        "lon": 17.39,
        "dx": 10,
        "dy": -10,
        "anchor": "start",
        "detail": "Velitelství pozemních sil (Olomouc), 73. tankový prapor (Leopard 2) v Přáslavicích, velitelství 7. mechanizované brigády v Hranicích.",
        "major": True,
    },
    {
        "id": "mil-prostejov",
        "cat": "military",
        "name": "Prostějov – 601. skupina speciálních sil",
        "short": "Prostějov (speciál.)",
        "region": "Olomoucký kraj",
        "lat": 49.4719,
        "lon": 17.1118,
        "dx": -10,
        "dy": -6,
        "anchor": "end",
        "detail": "Elitní 601. skupina speciálních sil generála Moravce.",
        "major": False,
    },
    {
        "id": "mil-pardubice",
        "cat": "military",
        "name": "Pardubice & Chrudim – letiště, logistika, výsadkáři",
        "short": "Pardubice / Chrudim",
        "region": "Pardubický kraj",
        "lat": 50.013,
        "lon": 15.738,
        "dx": 10,
        "dy": 12,
        "anchor": "start",
        "detail": "Vojenské letiště Pardubice (výcvik pilotů, 14. pluk logistické podpory) a 43. výsadkový pluk v Chrudimi.",
        "major": False,
    },
    {
        "id": "mil-liberec",
        "cat": "military",
        "name": "Liberec – 31. pluk RCHBO",
        "short": "Liberec (RCHBO)",
        "region": "Liberecký kraj",
        "lat": 50.7663,
        "lon": 15.0543,
        "dx": 10,
        "dy": 4,
        "anchor": "start",
        "detail": "Specializovaný pluk radiační, chemické a biologické ochrany, významný i v rámci struktur NATO.",
        "major": False,
    },
    {
        "id": "mil-tabor",
        "cat": "military",
        "name": "Tábor & Bechyně – pozemní a ženijní síly",
        "short": "Tábor / Bechyně",
        "region": "Jihočeský kraj",
        "lat": 49.4144,
        "lon": 14.6578,
        "dx": 9,
        "dy": -5,
        "anchor": "start",
        "detail": "42. mechanizovaný prapor (Tábor) a 15. ženijní pluk (Bechyně).",
        "major": False,
    },
    {
        "id": "mil-jince",
        "cat": "military",
        "name": "Jince – 13. dělostřelecký pluk",
        "short": "Jince (dělostřel.)",
        "region": "Středočeský kraj",
        "lat": 49.786,
        "lon": 13.978,
        "dx": -10,
        "dy": -6,
        "anchor": "end",
        "detail": "Hlavní dělostřelecký útvar AČR (houfnice DANA / CAESAR).",
        "major": False,
    },
    {
        "id": "mil-opava",
        "cat": "military",
        "name": "Opava – 53. pluk průzkumu a elektronického boje",
        "short": "Opava (REB)",
        "region": "Moravskoslezský kraj",
        "lat": 49.9387,
        "lon": 17.9026,
        "dx": -10,
        "dy": 5,
        "anchor": "end",
        "detail": "Průzkum, elektronický boj a bezpilotní prostředky AČR.",
        "major": False,
    },

    # --- ELEKTRÁRNY A RAFINERIE ---
    {
        "id": "inf-temelin",
        "cat": "infra",
        "name": "JE Temelín (+ rozvodna Kočín 400 kV)",
        "short": "JE Temelín",
        "region": "Jihočeský kraj",
        "lat": 49.1801,
        "lon": 14.3761,
        "dx": 10,
        "dy": 4,
        "anchor": "start",
        "detail": "Největší elektrárna v ČR (~2 160 MW, 2 bloky) a sousední rozvodna ČEPS Kočín 400 kV pro vyvedení výkonu do sítě.",
        "major": True,
    },
    {
        "id": "inf-dukovany",
        "cat": "infra",
        "name": "JE Dukovany (+ rozvodna Slavětice 400 kV)",
        "short": "JE Dukovany",
        "region": "Kraj Vysočina",
        "lat": 49.085,
        "lon": 16.1488,
        "dx": -10,
        "dy": 14,
        "anchor": "end",
        "detail": "Jaderná elektrárna (~2 040 MW, 4 bloky) a sousední rozvodna ČEPS Slavětice 400 kV (+ přečerpávací elektrárna Dalešice).",
        "major": True,
    },
    {
        "id": "inf-litvinov",
        "cat": "infra",
        "name": "Rafinerie Litvínov & severočeské elektrárny",
        "short": "Litvínov / Prunéřov",
        "region": "Ústecký kraj",
        "lat": 50.568,
        "lon": 13.606,
        "dx": -10,
        "dy": -8,
        "anchor": "end",
        "detail": "Největší ropná rafinerie v ČR (Orlen Unipetrol) a koncentrace hlavních uhelných/plynových elektráren (Prunéřov, Tušimice, Počerady, Ledvice).",
        "major": True,
    },
    {
        "id": "inf-kralupy",
        "cat": "infra",
        "name": "Kralupy n. Vltavou & CTR Nelahozeves",
        "short": "Kralupy / CTR ropa",
        "region": "Středočeský kraj",
        "lat": 50.252,
        "lon": 14.312,
        "dx": 9,
        "dy": -8,
        "anchor": "start",
        "detail": "Druhá ropná rafinerie v ČR a Centrální tankoviště ropy Nelahozeves – hlavní uzel ropovodů IKL i Družba a strategických zásob ropy.",
        "major": True,
    },
    {
        "id": "inf-ruzyne",
        "cat": "infra",
        "name": "Letiště Václava Havla Praha",
        "short": "Letiště Praha",
        "region": "Hlavní město Praha",
        "lat": 50.1008,
        "lon": 14.26,
        "dx": -10,
        "dy": 12,
        "anchor": "end",
        "detail": "Hlavní mezinárodní letiště a klíčový dopravní uzel ČR.",
        "major": False,
    },
    {
        "id": "inf-dlouhe-strane",
        "cat": "infra",
        "name": "PVE Dlouhé stráně",
        "short": "Dlouhé stráně",
        "region": "Olomoucký kraj",
        "lat": 50.0715,
        "lon": 17.1536,
        "dx": 10,
        "dy": 4,
        "anchor": "start",
        "detail": "Největší přečerpávací vodní elektrárna v ČR (650 MW) – klíčová pro rychlou stabilizaci a black-start přenosové sítě.",
        "major": True,
    },
    {
        "id": "inf-orlik",
        "cat": "infra",
        "name": "Vodní dílo Orlík (Vltavská kaskáda)",
        "short": "VD Orlík",
        "region": "Jihočeský / Středočeský",
        "lat": 49.607,
        "lon": 14.182,
        "dx": -9,
        "dy": 14,
        "anchor": "end",
        "detail": "Největší přehrada Vltavské kaskády (364 MW) – regulace průtoku Vltavy na Prahu a záložní zdroj elektřiny.",
        "major": False,
    },
    {
        "id": "inf-detmarovice",
        "cat": "infra",
        "name": "Ostravsko – Dětmarovice",
        "short": "Dětmarovice",
        "region": "Moravskoslezský kraj",
        "lat": 49.898,
        "lon": 18.458,
        "dx": 8,
        "dy": -12,
        "anchor": "end",
        "detail": "Významná elektrárna a teplárna na severovýchodě Moravy u hranic s Polskem.",
        "major": False,
    },

    # --- ROZVODNY ČEPS 400 kV ---
    {
        "id": "ceps-cechystred",
        "cat": "grid",
        "name": "Rozvodna ČEPS Čechy-Střed (400 kV)",
        "short": "400kV Čechy-Střed",
        "region": "Středočeský kraj",
        "lat": 50.145,
        "lon": 14.77,
        "dx": 10,
        "dy": 6,
        "anchor": "start",
        "detail": "Největší a nejdůležitější uzlová rozvodna české přenosové soustavy 400 kV (napájení Prahy a páteřní propojení východ–západ).",
        "major": False,
    },
    {
        "id": "ceps-hradec",
        "cat": "grid",
        "name": "Rozvodna ČEPS Hradec u Kadaně (400 kV)",
        "short": "400kV Hradec",
        "region": "Ústecký kraj",
        "lat": 50.365,
        "lon": 13.31,
        "dx": -9,
        "dy": -6,
        "anchor": "end",
        "detail": "Klíčový severozápadní uzel 400 kV – vyvedení severočeských elektráren a přeshraniční propojení do Německa.",
        "major": False,
    },
    {
        "id": "ceps-prestice",
        "cat": "grid",
        "name": "Rozvodna ČEPS Přeštice (400 kV)",
        "short": "400kV Přeštice",
        "region": "Plzeňský kraj",
        "lat": 49.57,
        "lon": 13.33,
        "dx": -9,
        "dy": 11,
        "anchor": "end",
        "detail": "Hlavní západočeská rozvodna 400 kV s přeshraničním propojením do Bavorska (Etzenricht).",
        "major": False,
    },
    {
        "id": "ceps-prosenice",
        "cat": "grid",
        "name": "Rozvodna ČEPS Prosenice (400 kV)",
        "short": "400kV Prosenice",
        "region": "Olomoucký kraj",
        "lat": 49.49,
        "lon": 17.48,
        "dx": 9,
        "dy": 12,
        "anchor": "start",
        "detail": "Hlavní střednomoravský uzel 400 kV propojující Čechy, Moravu a Slezsko.",
        "major": False,
    },
    {
        "id": "ceps-nosovice",
        "cat": "grid",
        "name": "Rozvodna ČEPS Nošovice (400 kV)",
        "short": "400kV Nošovice",
        "region": "Moravskoslezský kraj",
        "lat": 49.66,
        "lon": 18.42,
        "dx": 6,
        "dy": 20,
        "anchor": "end",
        "detail": "Východní hraniční rozvodna 400 kV – přeshraniční vedení na Slovensko a do Polska.",
        "major": False,
    },
]


def main():
    raw = json.loads((ROOT / "kraje.json").read_text(encoding="utf-8"))
    kraje = []
    for feat in raw["features"]:
        name = feat.get("name") or feat.get("properties", {}).get("name", "")
        geom = feat["geometry"]
        d_parts = []
        if geom["type"] == "Polygon":
            for ring in geom["coordinates"]:
                p = ring_to_path(ring, eps=1.5)
                if p:
                    d_parts.append(p)
        elif geom["type"] == "MultiPolygon":
            for poly in geom["coordinates"]:
                for ring in poly:
                    p = ring_to_path(ring, eps=1.5)
                    if p:
                        d_parts.append(p)
        if d_parts:
            info = KRAJ_SHELTERS[name]
            kraje.append({"name": name, "d": " ".join(d_parts), **info})

    pts = []
    for p in POINTS:
        x, y = proj(p["lon"], p["lat"])
        pts.append({**p, "x": x, "y": y})

    ujezdy = []
    for u in UJEZDY:
        x, y = proj(u["lon"], u["lat"])
        ujezdy.append({**u, "x": x, "y": y})

    pipes = []
    for pipe in PIPELINES:
        xy = [proj(lon, lat) for lon, lat in pipe["coords"]]
        lx, ly = proj(pipe["label_pt"][0], pipe["label_pt"][1])
        pipes.append({
            "id": pipe["id"],
            "cat": pipe["cat"],
            "name": pipe["name"],
            "short": pipe["short"],
            "region": pipe["region"],
            "color_cls": pipe["color_cls"],
            "points": " ".join(f"{x},{y}" for x, y in xy),
            "lx": lx,
            "ly": ly,
            "detail": pipe["detail"],
        })

    payload = {
        "svg": {"w": SVG_W, "h": SVG_H},
        "kraje": kraje,
        "points": pts,
        "ujezdy": ujezdy,
        "pipes": pipes,
    }

    out = ROOT / "data.js"
    out.write_text(
        "window.MAP_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(f"Generated {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
