#!/usr/bin/env python3
"""
Build groups.csv — the canonical 188-row religious-groups dataset.

Schema (38 columns):
    Group, Longevity_Years, Status,
    Econ, Land, Auth, Lead, Pop, R/M, Ext,            # Core Identity (7)
    S1, S2, S3, RF, S5, S6, S7,                       # Sociological (7)
    D, P, H, Ret, Elas, BD,                           # Survival Dynamics (6)
    SC, CC, SM, RA, EN,                               # Stark/Iannaccone/Sosis (5)
    PS, AC, PT,                                       # Group-Context (3)
    EnD, Disp, Lang, Endow,                           # Persistence Mechanics (4)
    Rupture_Score, Persistence_Index, Actual_Growth   # Derived (3)

Data structure:
  ROWS              — 23 base fields per group (identifier + 20 original features).
                      The column historically called S4 is now interpreted as RF.
  EXTRA_FEATURES    — {group_name: (SC, CC, SM, RA, EN, PS, AC, PT)}
  EXTRA_FEATURES_2  — {group_name: (EnD, Disp, Lang, Endow)}

main() validates that every row name appears in both EXTRA_FEATURES dicts and
vice versa, then writes the merged 38-column CSV. Run with:
    python3 build_dataset.py

Feature semantics, scoring anchors, and rubrics: see features.md.
"""

from __future__ import annotations

import csv
from pathlib import Path

OUT = Path(__file__).parent / "groups.csv"

# Each row: 23 explicit fields; 3 derived columns are computed below.
ROWS: list[tuple] = [
    # --- Second Temple / Antique Jewish ---
    ("Pharisees",                 220, "Extinct",  5, 3, 9, 4, 1, 5, 8,  8, 8, 8, 9, 6, 6, 9,  2, 6, 8, 8, 6, 2),
    ("Sadducees",                 220, "Extinct", 10,10, 8, 2,10, 2, 5, 10, 3, 6,10,10, 8, 8,  9,10, 5, 3, 2, 7),
    ("Sons of Prophets",          150, "Extinct",  2, 4, 9,10, 1, 9, 7,  4, 2, 7, 9, 4, 6, 5,  5, 5, 7, 6, 3, 4),
    ("Zadokite Priests",          800, "Extinct", 10,10,10, 2,10, 3, 5, 10, 5, 8,10, 9, 8, 8,  8, 9, 5, 6, 2, 4),
    ("Elephantine Jews",          250, "Extinct",  6,10, 6, 4, 5, 4, 6,  7, 6, 5, 8, 6, 9, 7,  9, 7, 6, 5, 5, 5),
    ("Essenes",                   250, "Extinct",  2, 8,10, 8, 3, 9, 9,  8, 1,10,10, 2, 9, 9,  2, 4, 9, 9, 1, 1),
    ("Philo-Hellenists",          300, "Extinct",  9, 2, 5, 2, 9, 1, 3,  5, 5, 3, 4, 5, 4, 5,  3, 4, 3, 4, 5, 6),
    ("Jewish Christians",         370, "Extinct",  2, 5, 9, 9, 1, 8,10,  4, 4, 8, 6, 2, 4, 4,  4, 3,10, 3, 4, 7),
    ("Karaites",                 1275, "Extant",   5, 2, 7, 2, 4, 2, 7,  7, 5, 7,10, 3, 9, 3,  2, 4, 7, 7, 4, 3),
    ("Khazars",                   400, "Extinct",  8, 9, 4, 4,10, 4, 6, 10, 7, 4, 6, 9,10, 7, 10,10, 6, 5, 6, 5),
    ("Sp. Kabbalists",            400, "Extinct",  6, 1, 8, 6, 7,10, 6,  3, 5, 5, 7, 2, 2, 6,  2, 2, 6, 7, 3, 3),
    ("Chassidei Ashk.",           100, "Extinct",  4, 1, 9, 7, 5,10, 6,  5, 4, 7,10, 2, 2, 8,  2, 2, 6, 8, 2, 2),
    ("Golden Age Phil.",          300, "Extinct",  9, 1, 3, 1,10, 1, 2,  2, 3, 2, 3, 3, 6, 4,  1, 6, 2, 2, 5, 9),
    ("Sabbateans",                250, "Extinct",  5, 2,10,10, 4,10, 9,  6, 4, 4, 7, 2, 3, 3,  3, 3, 9, 3, 3, 8),
    ("Jacob Frankists",           170, "Extinct",  7, 2,10,10, 3,10, 9,  7, 2, 3, 8, 2, 3, 2,  3, 4, 9, 2, 2, 9),

    # --- Anabaptist / Pietist (A3 corrections: RM lowered, Econ adjusted) ---
    ("Amish",                     330, "Extant",   5, 8, 9, 2, 1, 4, 6,  9,10,10,10, 1,10, 10, 1, 2, 6,10, 1, 0),
    ("Early Mormons",              60, "Extinct",  4,10,10, 8, 3, 9,10, 10, 9, 9,10, 8,10, 10, 8, 8,10, 8, 2, 2),
    ("Sikh Khalsa",               325, "Extant",   7, 9, 9, 4, 2, 9, 9,  9, 8, 8, 9, 8, 9, 9,  3, 8, 9, 8, 5, 2),
    # NOTE: dropped duplicate "Copts" (was a noisier near-duplicate of "Coptic Orthodox Church"
    # with contradictory Land=3 vs Land=10). Kept the more specific "Coptic Orthodox Church"
    # entry further below.
    ("Jains",                    2600, "Extant",  10, 1,10, 2,10,10, 1,  8, 4, 9,10, 7,10, 1,  1, 6, 1, 9, 4, 1),
    ("Arian Christians",          400, "Extinct",  7, 5, 4, 6, 8, 3, 7,  5, 6, 4, 5, 6, 5, 5,  8, 5, 7, 5, 7, 6),
    ("Paulicians",                350, "Extinct",  3, 9, 8, 9, 2, 9,10,  6, 3, 8, 8, 2, 4, 4,  5, 3,10, 4, 2, 8),
    ("Gnosticism (late period)",  250, "Extinct",  8, 1, 2, 1,10,10, 4,  1, 2, 3, 3, 1, 2, 2,  2, 1, 4, 3,10, 9),
    ("Albigensians (Cathars)",    150, "Extinct",  4, 6, 7, 8, 5, 9,10,  3, 1, 8, 9, 4, 4, 7,  6, 4,10, 2, 1, 7),
    ("Shakers",                   280, "Extant",   1, 8, 9, 4, 1, 9, 5,  7, 1, 8, 8, 2, 9, 8,  1, 3, 5, 1, 2, 0),
    ("Huguenots",                 490, "Extant",   6, 2, 5, 4, 7, 4, 9,  7, 6, 5, 4, 6, 4, 6,  3, 7, 8, 5, 8, 5),
    ("Monophysitism (pre-Chalcedon)",1600,"Extinct",4,7, 9, 6, 3,10, 9,  8, 7,10,10, 4, 5, 9,  6, 5, 9, 8, 3, 2),
    ("Donatism",                  400, "Extinct",  3, 8, 9, 7, 2, 9,10,  7, 5,10, 9, 3, 8, 6,  4, 4,10, 7, 2, 4),
    ("Nestorian Church",         1600, "Extant",   7, 9, 8, 5, 6, 4, 7,  9, 8, 8, 7, 6, 7, 8,  5, 6, 6, 7, 6, 3),
    ("Bogomils",                  500, "Extinct",  2, 5, 7, 9, 4, 9,10,  5, 3, 8, 8, 2, 3, 5,  7, 2,10, 4, 2, 7),
    # Land 10->5: mithraea were everywhere in the Roman empire; portable initiation cult
    ("Mithraism",                 500, "Extinct",  8, 5, 5, 4, 7, 9, 3,  6, 5, 6, 7, 7, 6, 4,  9, 8, 3, 4, 8, 6),
    ("Mazdakism",                  60, "Extinct",  1, 4, 8,10, 2, 7,10,  4, 2, 6, 6, 3, 2, 3,  8, 2, 9, 3, 1, 9),
    ("Takiya (Isma'ili)",        1275, "Extant",   5, 3,10, 6, 5, 9, 8,  8, 7, 8, 9, 6, 7, 9,  3, 6, 7, 8, 4, 2),
    ("Baha'i Faith",              180, "Extant",   6, 2, 8, 3, 7, 3, 7,  8, 8, 6, 5, 5, 4, 6,  2, 5, 7, 8, 9, 3),
    ("Waldensians",               855, "Extant",   3, 7, 7, 5, 2, 8, 9,  6, 5, 7, 8, 4, 4, 7,  5, 4, 9, 6, 3, 5),
    ("Lollardy",                  170, "Extinct",  4, 2, 6, 7, 1, 6, 8,  5, 4, 6, 7, 3, 2, 5,  6, 3, 8, 5, 4, 6),
    ("Hussites",                  605, "Extant",   5, 8, 8, 7, 3, 5, 9,  9, 6, 7, 8, 8, 9, 8,  7, 9, 8, 7, 5, 4),

    # --- Reformation (Early forms, interpreted as formative period) ---
    ("Lutheranism (Early)",       130, "Extant",   6, 6, 7, 6, 8, 4, 6,  9, 8, 7, 6, 8, 8, 7,  3, 8, 5, 7, 7, 4),
    ("Calvinism (Early)",         165, "Extant",   8, 5, 9, 5, 7, 3, 7,  9, 7, 9, 7, 7, 7, 9,  2, 7, 6, 8, 6, 3),
    ("Anabaptists (Swiss)",       175, "Extant",   2, 7, 8, 5, 1, 6, 9,  6, 6, 8, 9, 2, 7, 8,  1, 3, 8, 9, 2, 1),
    ("Society of Friends (Quakers)",374,"Extant",  6, 3, 5, 3, 4, 7, 5,  7, 5, 3, 5, 5, 5, 6,  1, 4, 4, 6, 8, 5),
    ("Methodism (Early)",          90, "Extant",   5, 4, 6, 7, 2, 6, 4,  8, 9, 5, 7, 5, 6, 7,  2, 5, 3, 9, 7, 2),
    ("Salvation Army",            161, "Extant",   1, 3, 7, 5, 1, 6, 3,  9, 7, 6, 6, 3, 4, 8,  1, 2, 3, 8, 8, 1),
    ("Seventh-day Adventists",    163, "Extant",   7, 4, 9, 4, 3, 5, 5,  9, 9, 9, 8, 5, 6, 8,  2, 6, 4, 9, 6, 2),
    ("Jehovah's Witnesses",       156, "Extant",   5, 3,10, 3, 2, 6, 8,  8, 8,10,10, 3, 7, 9,  1, 5, 8,10, 3, 1),
    ("Christian Science",         147, "Extant",   8, 2,10, 2, 9, 7, 4,  7, 4, 9, 5, 5, 3, 5,  3, 5, 4, 5, 7, 6),
    ("Unity School of Christianity",137,"Extant",  7, 1, 4, 1, 8, 5, 2,  5, 5, 3, 3, 3, 2, 4,  1, 3, 2, 6, 9, 5),
    ("Hare Krishnas (ISKCON)",     60, "Extant",   3, 6, 9, 7, 2,10, 7,  6, 6, 8, 9, 3, 6, 7,  4, 4, 7, 7, 4, 4),

    # --- Closed Ethno-religions ---
    ("Druze",                    1009, "Extant",   8, 9,10, 5, 5, 9,10,  9, 6, 9, 9, 8,10, 10, 5, 8,10, 9, 1, 1),
    # Land 10->9: Latakia mountains are central but Alawite diaspora exists
    ("Alawites",                 1166, "Extant",   6, 9, 9, 7, 4,10,10,  8, 7, 8, 8, 8, 9, 8,  7, 7,10, 8, 2, 3),
    # Land 10->9: Lalish/Sinjar central but post-2014 forced diaspora is significant
    ("Yazidis",                   900, "Extant",   5, 9, 8, 4, 3, 9,10,  7, 6, 8, 9, 4, 8, 5,  6, 5,10, 8, 1, 2),
    ("Zoroastrianism (Post-Sassanian)",1375,"Extant",9,9,7, 3, 9, 5, 8,  8, 4, 8, 7, 6, 7, 6,  8, 7, 7, 6, 3, 5),
    ("Mandaeism",                1900, "Extant",   6,10, 8, 5, 4,10, 9,  7, 3, 8,10, 3, 8, 4,  5, 4, 9, 7, 1, 4),
    ("Manichaeism (later sects)",1100, "Extinct",  4, 5, 7, 8, 5, 9,10,  5, 2, 7, 7, 4, 6, 4,  8, 3,10, 4, 3, 8),

    # --- East Asian / Indian ---
    ("Shinto (Pre-Meiji)",       2500, "Extinct",  9,10, 6, 2, 8, 4, 1,  8, 7, 5, 5, 9, 7, 5,  1, 8, 2, 7, 9, 3),
    ("Taoism (Celestial Masters)",1880,"Extant",   7, 9, 7, 5, 6, 8, 3,  7, 6, 6, 6, 7, 7, 6,  4, 7, 3, 6, 8, 4),
    ("Neo-Confucianism",          900, "Extant",  10, 1, 3, 1,10, 2, 1,  9, 5, 4, 4,10, 4, 4,  1, 9, 1, 5, 9, 6),
    ("Pure Land Buddhism",       1600, "Extant",   6, 4, 7, 3, 1, 6, 2,  8, 9, 5, 6, 6, 5, 7,  2, 6, 2, 9, 7, 2),
    ("Zen Buddhism (Early)",      400, "Extant",   5, 6, 6, 4, 7, 7, 3,  7, 5, 3, 5, 5, 5, 6,  3, 5, 3, 6, 8, 4),
    # Land 10->8: Sri Lankan national Buddhism is strong but Theravada is portable in principle
    ("Theravada (Sri Lanka)",    2275, "Extant",   8, 8, 9, 3, 5, 5, 4, 10, 7, 8, 8, 8, 8, 8,  4, 7, 4, 8, 5, 3),
    ("Digambara Jainism",        1900, "Extant",  10, 9,10, 2, 8,10, 2,  9, 3,10,10, 7,10, 7,  1, 7, 2, 9, 2, 1),
    ("Ajivika",                  1900, "Extinct",  1, 4, 7, 6, 2, 6, 8,  3, 1, 7, 7, 2, 5, 2,  5, 2, 8, 2, 3, 9),
    ("Sufi Orders (Early Qadiri)",860,"Extant",    5, 5, 8, 7, 4,10, 5,  7, 6, 5, 8, 5, 8, 5,  3, 5, 5, 7, 5, 4),
    ("Ibadi Islam",              1325, "Extant",   7, 9, 8, 5, 7, 4, 7,  9, 7, 8, 7, 8,10, 8,  6, 8, 6, 8, 4, 3),
    ("Mutazilism",                300, "Extinct",  9, 1, 4, 1,10, 1, 4,  6, 4, 4, 3, 8, 4, 8,  2, 7, 3, 4, 9, 8),
    # Land 10->8: tied to Saudi state but Salafi-Wahhabi doctrine is globally exported
    ("Wahhabism",                 286, "Extant",   9, 8,10, 4, 8, 5, 8, 10, 9,10, 9,10,10, 10, 9,10, 8, 9, 1, 2),
    ("Ahmadiyya",                 137, "Extant",   6, 4, 9, 6, 5, 7,10,  8, 8, 8, 8, 5, 7, 5,  3, 6, 9, 8, 5, 3),
    ("Rastafari",                  96, "Extant",   1, 5, 8,10, 2,10, 7,  4, 6, 4, 8, 3, 5, 3,  4, 3, 7, 6, 3, 5),

    # --- Eastern / Oriental Christianity (Econ corrected for member wealth) ---
    # Land 10->9: Egypt-centered, but Coptic diaspora has grown significantly
    ("Coptic Orthodox Church",   1575, "Extant",   3, 9, 9, 2, 5, 9, 8,  9, 7, 9,10, 4, 9, 4,  5, 6, 8, 9, 3, 2),
    ("Ethiopian Orthodox Tewahedo",1696,"Extant",  3,10, 9, 3, 6, 8, 6,  9, 8, 9, 9, 7, 9, 7,  5, 7, 5, 9, 4, 1),
    ("Russian Old Believers",     360, "Extant",   5, 8,10, 4, 3, 8, 9,  8, 7,10,10, 3, 9, 3,  3, 5, 9, 9, 1, 2),
    # Land 10->7: national Orthodoxies are territorial but diaspora and pan-Orthodox identity travels
    ("Eastern Orthodox Church",   972, "Extant",   5, 7, 9, 3, 7, 6, 4, 10, 5, 8, 8, 8, 9, 8,  3, 8, 3, 7, 6, 4),
    # Land 10->5: Catholicism is global; only the Vatican itself is land-bound. Sacramental
    # life requires consecrated space + clergy, but those travel anywhere.
    ("Roman Catholic Church",    2000, "Extant",   6, 5,10, 3, 5, 5, 1, 10, 6, 9, 7,10,10, 10, 1,10, 3, 6, 9, 5),

    # --- Anglophone Protestant ---
    ("Baptists (Early)",          190, "Extant",   5, 3, 7, 5, 2, 5, 6,  7, 9, 6, 6, 5, 7, 5,  2, 5, 5, 9, 8, 3),
    ("Presbyterians (Scottish)",  466, "Extant",   8, 7, 8, 4, 6, 4, 5,  9, 7, 8, 7, 7, 8, 7,  3, 7, 4, 8, 7, 4),
    ("Congregationalism",         445, "Extant",   7, 5, 6, 3, 5, 4, 4,  8, 6, 6, 5, 6, 7, 6,  2, 6, 3, 7, 8, 5),
    ("Episcopalianism",           237, "Extant",   9, 8, 7, 2, 8, 3, 3,  9, 5, 5, 6, 8, 9, 7,  4, 8, 2, 6, 9, 6),
    ("Restoration Movement (Disciples)",225,"Extant",6,5, 4, 6, 3, 5, 3, 7, 8, 4, 5, 4, 5, 6,  1, 4, 3, 8, 9, 3),
    ("Church of God (Anderson, IN)",145,"Extant",  5, 4, 7, 5, 4, 6, 4,  6, 7, 6, 6, 4, 4, 7,  2, 4, 3, 7, 7, 4),
    ("Pentecostalism (Early Azusa)",120,"Extant",  4, 2, 8, 9, 1,10, 5,  6, 9, 6, 9, 3, 5, 7,  2, 3, 5, 9, 6, 2),
    ("Assembly of God",           112, "Extant",   6, 4, 8, 5, 3, 7, 4,  8, 9, 7, 8, 5, 6, 8,  3, 5, 4, 9, 7, 3),
    ("Church of the Nazarene",    118, "Extant",   5, 5, 8, 4, 2, 7, 3,  7, 8, 7, 7, 4, 5, 8,  2, 4, 3, 8, 6, 3),

    # --- Modern Esoteric / Asian-derived ---
    ("Theosophy",                 151, "Extant",   8, 1, 4, 2,10, 8, 2,  5, 3, 3, 3, 2, 2, 4,  1, 5, 2, 4,10, 7),
    # Land 10->8: Tibet was the heartland but the post-1959 diaspora is the largest
    # active center now (Dharamsala, global monasteries)
    ("Esoteric Buddhism (Tibet)",1300, "Extant",   6, 8,10, 7, 5,10, 7,  9, 6, 8, 9, 2,10, 8,  6, 7, 7, 7, 3, 4),
    ("Nichiren Buddhism (Soka Gakkai)",96,"Extant",7, 5, 9, 6, 2, 8, 6,  8, 8, 8, 8, 7, 7, 7,  3, 5, 5, 8, 7, 3),
    # Land 9->6: founded in Iceland but Heathenry/Asatru is now a global Heathen movement
    ("Paganism (Icelandic Asatru)",54,"Extant",    4, 6, 5, 3, 6, 6, 4,  4, 5, 3, 4, 7, 4, 5,  1, 5, 3, 5, 9, 5),
    ("Unitarian Universalism",     65, "Extant",   8, 1, 2, 1, 9, 3, 1,  6, 4, 1, 2, 5, 3, 3,  1, 4, 1, 5,10, 8),
    ("Sufi Order International",  103, "Extant",   7, 2, 6, 5, 7, 8, 2,  5, 5, 3, 5, 3, 3, 6,  1, 4, 2, 6, 9, 5),
    ("Transcendental Meditation",  68, "Extant",   9, 1, 3, 2,10, 7, 1,  4, 3, 3, 3, 4, 1, 3,  1, 5, 1, 4,10, 9),
    # Land 10->9: peyote ritual is tied to indigenous lands but practitioners are mobile
    ("Native American Church",    108, "Extant",   2, 9, 7, 6, 3, 9, 8,  5, 5, 5, 8, 4, 9, 6,  4, 3, 8, 7, 4, 4),
    ("Wicca (Gardnerian)",         72, "Extant",   5, 6, 4, 8, 7,10, 5,  3, 4, 2, 6, 2, 4, 5,  2, 3, 5, 5, 9, 6),
    ("Dukhobors",                 286, "Extant",   3, 9, 7, 5, 2, 7, 9,  6, 6, 5, 9, 3, 9, 7,  4, 4, 9, 8, 2, 3),
    ("Mennonites (Conservative)", 500, "Extant",   5, 8, 9, 3, 1, 5, 5,  8,10, 9,10, 2, 9, 9,  1, 3, 5,10, 1, 0),
    # Land 10->9: communal colonies are land-rooted but colonies can be (and are) relocated
    ("Hutterites",                498, "Extant",   1, 9,10, 2, 1, 4, 7,  9,10,10,10, 1,10, 10, 1, 2, 7,10, 1, 0),
    ("Community of Christ (RLDS)",166, "Extant",   7, 6, 5, 4, 5, 4, 3,  7, 6, 3, 5, 5, 7, 5,  2, 6, 3, 7, 8, 4),
    # NOTE: dropped "Reorganized Church of Jesus Christ" — literal synonym for
    # "Community of Christ" (the church was renamed in 2001). Kept Community of Christ.

    # --- Modern New Religions (Scientology corrected: Lead 8→6, S2 5→3, Ret 6→4, Elas 7→3) ---
    ("Scientology",                73, "Extant",  10, 5, 9, 6, 9, 7, 7,  9, 3, 8, 6, 7, 8, 7,  3, 7, 6, 4, 3, 5),
    ("Atheist/Secular Humanism (Historical)",325,"Extant",10,1,1,1,10,1,5,5,4,2, 1, 1, 2, 10, 1, 9, 5, 2,10, 9),
    ("Episcopal Church (USA)",    237, "Extant",   9, 8, 6, 2, 7, 4, 2,  9, 4, 3, 5, 8, 6, 9,  4, 9, 2, 4, 9, 7),
    ("Anglican Church of Canada", 133, "Extant",   8, 7, 6, 2, 6, 4, 2,  8, 4, 3, 5, 7, 6, 8,  4, 8, 2, 4, 8, 6),
    ("Unification Church (Moonies)",72,"Extant",   7, 8,10, 9, 4, 9, 8,  7, 5, 8, 8, 5, 7, 5,  5, 4, 8, 6, 4, 5),
    # Land 10->7: Najaf/Karbala/Qom are central but Shia diasporic (Lebanon, Iraq, Pakistan, Gulf, etc.)
    ("Shia Islam (Twelver)",     1375, "Extant",   8, 7,10, 5, 8, 7, 7, 10, 8, 9, 9, 9,10, 9,  5, 8, 6, 9, 4, 3),
    ("Kharijite Islam",           250, "Extinct",  3, 7, 8, 6, 2, 5, 9,  6, 5,10, 8, 7, 9, 4,  5, 4, 9, 7, 3, 5),
    ("Moorish Science Temple of America",113,"Extant",4,4,8,7,3,8,6, 5, 6, 6, 7, 3, 5, 6,  3, 4, 6, 7, 5, 4),
    ("Nation of Islam",            96, "Extant",   3, 5, 9, 8, 2, 7, 8,  6, 7, 8, 8, 4, 7, 5,  3, 5, 8, 8, 4, 3),
    ("Black Hebrew Israelites (Original)",140,"Extinct",2,6,9,7,1,9, 9, 5, 6, 8, 9, 2, 6, 3,  4, 3, 9, 7, 3, 5),
    ("Church of Satan (LaVeyan)",  60, "Extant",   7, 1, 4, 3,10, 6, 3,  3, 3, 3, 2, 3, 2, 4,  1, 5, 2, 3,10, 9),
    ("Ordo Templi Orientis (OTO)",131,"Extant",    8, 2, 5, 6, 9, 9, 2,  4, 3, 4, 4, 2, 3, 4,  1, 5, 2, 4,10, 7),
    ("Theosophical Society Adyar",144,"Extant",    7, 3, 6, 3, 8, 8, 2,  5, 4, 4, 4, 3, 5, 4,  1, 4, 2, 5, 9, 6),
    ("Raja Yoga (Self-Realization Fellowship)",106,"Extant",8,2,7,5,9,9,1,5,5,5,5,3,6,4, 1, 5, 1, 6, 9, 5),
    ("Vedanta Societies",         132, "Extant",   9, 3, 6, 3,10, 6, 1,  6, 4, 4, 4, 4, 5, 5,  1, 6, 1, 5,10, 6),
    # Land 8->7: Sea Org owns specific properties (ships, Gold Base) but Scientology global
    ("Church of Scientology (Sea Org)",58,"Extant",10,7,10, 9, 9, 7, 9, 10, 5, 9, 8,10, 9, 8,  5, 8, 8, 7, 2, 4),
    ("Unitarianism (Historical)", 458, "Extant",   9, 4, 3, 2,10, 2, 3,  7, 5, 2, 3, 7, 5, 4,  2, 7, 2, 5, 9, 7),
    ("Universalism (Historical)", 233, "Extant",   8, 5, 4, 3, 9, 3, 3,  6, 6, 2, 4, 6, 5, 5,  2, 6, 2, 6, 9, 6),

    # --- Holiness / Pentecostal / Methodist family (US Protestant cluster) ---
    ("Congregational Holiness Church",105,"Extant",4,3, 8, 6, 2, 7, 4,  6, 8, 7, 7, 3, 4, 7,  2, 3, 4, 8, 6, 3),
    ("Apostolic Faith Mission (South Africa)",118,"Extant",5,5,9,7,3,9,5,7,9,8,9,5,4,8,  3, 5, 5, 9, 5, 2),
    ("Church of God of Prophecy", 123, "Extant",   4, 6, 9, 6, 2, 8, 5,  7, 8, 8, 9, 4, 4, 8,  3, 4, 5, 9, 4, 3),
    ("Church of God (Cleveland, TN)",140,"Extant", 5, 6, 9, 5, 3, 8, 4,  8, 9, 8, 8, 4, 7, 8,  3, 5, 4, 9, 6, 3),
    ("Holiness Movement (Late 19th C)",180,"Extant",4,4, 8, 7, 2, 8, 5,  6, 8, 7, 8, 4, 5, 7,  2, 4, 5, 8, 5, 3),
    ("African Methodist Episcopal Church",210,"Extant",6,7,7,5,3,5,4, 8, 8, 5, 6, 7, 8, 7,  3, 7, 4, 8, 7, 4),
    ("African Methodist Episcopal Zion Church",205,"Extant",5,7,7,5,3,5,4,7,8,5,6,6,7,7,    3, 6, 4, 8, 7, 4),
    ("Christian Reformed Church", 169, "Extant",   8, 7, 8, 4, 6, 4, 3,  9, 7, 8, 7, 7, 8, 8,  2, 7, 3, 8, 7, 4),
    ("Free Methodist Church",     166, "Extant",   6, 5, 7, 5, 3, 6, 4,  7, 8, 6, 7, 5, 6, 7,  2, 5, 4, 8, 7, 3),
    ("Primitive Methodism",       121, "Extant",   4, 6, 7, 6, 2, 7, 5,  6, 7, 6, 8, 4, 6, 7,  3, 4, 5, 7, 5, 4),
    ("Wesleyan Church",           183, "Extant",   7, 5, 8, 4, 3, 6, 3,  8, 8, 7, 7, 5, 6, 8,  2, 5, 3, 8, 7, 3),
    ("Disciples of Christ",       194, "Extant",   6, 4, 5, 4, 4, 4, 3,  7, 7, 4, 5, 6, 5, 6,  2, 5, 3, 7, 8, 4),
    ("Church of Christ (Non-Instrumental)",120,"Extant",5,7,8,3,2,5,4, 8, 8, 8, 7, 5, 4, 8,  2, 5, 4, 8, 6, 3),
    ("Christadelphians",          182, "Extant",   7, 5, 8, 2, 4, 4, 6,  6, 5, 8, 7, 4, 3, 7,  2, 4, 6, 7, 5, 5),
    ("Plymouth Brethren",         199, "Extant",   5, 4, 6, 3, 2, 5, 5,  7, 6, 7, 6, 4, 3, 7,  2, 4, 5, 7, 6, 4),
    ("Exclusive Brethren",        178, "Extant",   3, 7, 9, 4, 1, 7, 8,  8, 7,10, 9, 4, 2, 9,  4, 4, 8, 9, 1, 2),

    # =========================================================================
    # NEW ROWS (45) - balancing across underrepresented traditions
    # =========================================================================

    # --- Russian sects (5) ---
    ("Khlysty",                   350, "Extant",   2, 4, 8,10, 1,10,10,  4, 4, 7,10, 1, 6, 5,  1, 1,10, 4, 2, 6),
    ("Skoptsy",                   170, "Extinct",  3, 2,10,10, 2,10,10,  3, 1,10,10, 1, 5, 8,  1, 1,10, 2, 1, 8),
    ("Molokans",                  470, "Extant",   3, 5, 6, 4, 1, 4, 9,  5, 8, 6, 4, 2, 7, 7,  2, 2, 8, 7, 3, 4),
    ("Subbotniki",                250, "Extant",   3, 5, 8, 3, 2, 4,10,  4, 6, 7, 8, 1, 6, 6,  1, 1, 9, 5, 3, 5),
    ("Tolstoyans",                140, "Extant",   4, 3, 2, 5, 4, 3, 8,  2, 3, 4, 4, 2, 3, 3,  1, 2, 7, 2, 5, 8),

    # --- African Indigenous / Diasporic (6) ---
    # Land 10->8: Yorubaland is the heartland but Ifa is now widespread via diaspora
    # (Santeria, Candomble, Lukumi all descend from it)
    ("Yoruba Traditional (Ifa)", 1500, "Extant",   4, 8, 7, 3, 3, 9, 4,  6, 8, 5, 8, 4, 6, 6,  2, 4, 4, 5, 8, 4),
    ("Vodun (West African)",      600, "Extant",   2, 8, 6, 6, 2,10, 8,  4, 8, 5, 9, 4, 5, 5,  1, 3, 8, 6, 9, 3),
    ("Candomble",                 190, "Extant",   3, 4, 6, 5, 2,10, 7,  5, 7, 5, 9, 3, 4, 5,  1, 3, 7, 5, 9, 4),
    ("Santeria (Lukumi)",         190, "Extant",   4, 3, 6, 5, 3,10, 6,  4, 7, 5, 9, 3, 3, 5,  1, 3, 6, 5, 9, 4),
    ("Zion Christian Church (SA)",102, "Extant",   3, 8, 8, 7, 1, 8, 3,  8, 9, 6, 9, 5, 7, 7,  1, 5, 3, 8, 5, 3),
    ("Kimbanguism",               105, "Extant",   3, 8, 9, 8, 2, 8, 5,  7, 8, 7, 8, 4, 6, 7,  2, 4, 4, 7, 4, 3),

    # --- East Asian / Japanese New Religions (7) ---
    ("Tendai Buddhism",          1220, "Extant",   7,10, 7, 3, 7, 8, 2,  9, 4, 5, 7, 6, 7, 6,  3, 6, 2, 5, 7, 5),
    ("Shingon Buddhism",         1220, "Extant",   7,10, 8, 3, 6,10, 2,  8, 4, 7, 8, 5, 7, 7,  3, 6, 2, 5, 6, 4),
    ("Jodo Shinshu",              800, "Extant",   6, 7, 7, 4, 2, 5, 2, 10, 6, 6, 5, 6, 7, 7,  2, 6, 2, 6, 8, 4),
    ("Tenrikyo",                  188, "Extant",   5, 8, 9, 8, 3, 8, 4,  9, 5, 7, 8, 3, 8, 8,  2, 4, 3, 6, 5, 4),
    ("Oomoto",                    134, "Extant",   5, 7, 8, 8, 4, 9, 6,  6, 5, 6, 7, 3, 5, 5,  1, 3, 5, 5, 6, 5),
    ("Won Buddhism (Korea)",      110, "Extant",   6, 5, 7, 4, 4, 6, 2,  8, 6, 5, 6, 4, 5, 7,  2, 4, 2, 7, 7, 4),
    ("Cao Dai",                   100, "Extant",   5, 7, 8, 6, 3, 8, 8,  8, 7, 6, 8, 5, 7, 6,  1, 4, 5, 6, 5, 3),

    # --- South Asian (6) ---
    ("Lingayats (Veerashaiva)",   870, "Extant",   6, 8, 7, 4, 3, 7, 4,  8, 8, 7, 8, 7, 6, 7,  2, 7, 3, 8, 5, 3),
    ("Brahmo Samaj",              198, "Extant",   9, 2, 3, 4,10, 2, 3,  5, 4, 2, 2, 7, 2, 3,  2, 6, 3, 3, 8, 8),
    ("Arya Samaj",                151, "Extant",   7, 4, 8, 5, 4, 3, 4,  8, 7, 8, 7, 7, 4, 7,  2, 7, 4, 6, 5, 4),
    ("Swaminarayan (BAPS)",       225, "Extant",   8, 6,10, 4, 4, 8, 3, 10, 8, 9,10, 7, 7, 8,  1, 7, 3, 9, 4, 3),
    ("Radhasoami (Sant Mat)",     165, "Extant",   6, 4, 9, 6, 4, 9, 2,  7, 6, 7, 8, 4, 5, 6,  1, 4, 2, 6, 6, 4),
    # Land 10->9: Tibetan heartland but Bon practitioners exist in diaspora
    ("Tibetan Bon",              2500, "Extant",   4, 9, 8, 5, 4,10, 7,  6, 4, 7, 9, 2, 8, 6,  2, 3, 5, 6, 4, 5),

    # --- Islamic offshoots (5) ---
    # Land 10->9: Yemen highland heartland but Yemeni Zaydi diaspora exists
    ("Zaydi Shia",               1300, "Extant",   4, 9, 8, 5, 4, 4, 8,  7, 8, 6, 7, 8, 9, 7,  3, 8, 6, 8, 3, 3),
    ("Alevi",                     700, "Extant",   5, 8, 6, 4, 3, 9, 8,  7, 7, 4, 6, 5, 7, 7,  2, 6, 7, 7, 4, 4),
    ("Bektashi Sufi",             700, "Extant",   5, 7, 7, 5, 4,10, 7,  7, 5, 4, 7, 4, 6, 6,  2, 4, 6, 5, 6, 5),
    ("Naqshbandi Sufi",           700, "Extant",   5, 4, 8, 6, 5,10, 4,  8, 7, 6, 8, 6, 4, 7,  2, 6, 4, 6, 5, 3),
    ("Sanusi Order",              189, "Extant",   5, 9, 9, 6, 3, 8, 8,  8, 7, 7, 8, 8, 9, 7,  3, 8, 6, 6, 4, 4),

    # --- Ancient / Classical Mediterranean (7) ---
    ("Eleusinian Mysteries",     1900, "Extinct",  8,10, 9, 3, 8,10, 2,  8, 6, 8, 8, 6, 6, 4,  4, 7, 2, 8, 5, 4),
    # Land 8->5: Isis-cult spread Mediterranean-wide with iseums in Italy, Britain, Germany;
    # was a famously mobile mystery cult by Roman times
    ("Cult of Isis",             2500, "Extinct",  7, 5, 7, 3, 6,10, 3,  9, 6, 6, 8, 5, 5, 5,  4, 6, 3, 7, 8, 4),
    ("Pythagoreans",              900, "Extinct",  8, 4, 9, 9,10, 9, 6,  4, 2, 8, 8, 3, 4, 4,  2, 3, 5, 5, 3, 6),
    ("Stoicism",                  900, "Extinct",  8, 1, 4, 3,10, 1, 2,  5, 3, 4, 3, 5, 2, 4,  2, 6, 2, 4, 8, 7),
    ("Neoplatonism",              350, "Extinct",  8, 2, 6, 5,10, 9, 5,  4, 3, 6, 5, 2, 2, 4,  2, 3, 4, 4, 6, 7),
    ("Marcionism",                350, "Extinct",  5, 4, 9, 8, 4, 7,10,  6, 2,10, 7, 2, 4, 5,  1, 2,10, 4, 3, 7),
    ("Montanism",                 650, "Extinct",  3, 5, 9, 9, 2,10,10,  5, 4, 8, 9, 1, 5, 5,  1, 2,10, 4, 2, 5),

    # --- Other Christian (3) ---
    ("Jansenism",                 160, "Extinct",  8, 3, 7, 4,10, 4, 8,  6, 4, 9, 7, 5, 3, 5,  2, 5, 8, 5, 3, 7),
    ("Old Catholic Church",       156, "Extant",   8, 5, 6, 3, 9, 4, 4,  7, 4, 5, 6, 5, 4, 6,  2, 5, 3, 5, 7, 5),
    # Land 10->8: Mt. Athos central but Hesychast prayer of the heart is practiced worldwide
    ("Hesychasm",                 700, "Extant",   5, 8, 8, 5, 3,10, 3,  7, 2, 7,10, 4, 8, 7,  2, 5, 3, 8, 4, 3),

    # --- Modern Jewish movements (6) ---
    ("Reform Judaism",            216, "Extant",   9, 2, 3, 3, 9, 2, 3,  8, 3, 2, 3, 8, 3, 5,  2, 7, 3, 4, 9, 8),
    ("Conservative Judaism",      181, "Extant",   9, 3, 5, 3, 8, 3, 3,  8, 4, 4, 5, 7, 4, 5,  2, 6, 3, 5, 8, 7),
    ("Reconstructionist Judaism", 104, "Extant",   9, 2, 2, 3,10, 2, 2,  5, 3, 2, 3, 6, 2, 4,  2, 5, 2, 3, 9, 8),
    ("Hasidic Judaism",           286, "Extant",   4, 5,10, 8, 2,10, 8,  9,10, 9,10, 5, 9, 8,  4, 6, 7, 9, 2, 2),
    ("Samaritans",               2500, "Extant",   5,10, 9, 4, 4, 4, 7,  4, 3, 8, 9, 2, 7, 8,  3, 2, 4, 9, 1, 4),
    # Land 10->8: was Ethiopia-rooted for >1000 years; post-1980s mass migration to Israel
    # means the community is no longer fundamentally land-tied
    ("Beta Israel (Ethiopian Jews)",1500,"Extant", 3, 8, 8, 4, 2, 6, 8,  5, 8, 7, 9, 3, 7, 7,  4, 4, 7, 7, 2, 3),

    # --- Diasporic / portable ancient traditions (counter-examples to Land correlation) ---
    # Rabbinic Judaism = the canonical "portable persistence" tradition, ~70 CE-present
    ("Rabbinic Judaism",         1955, "Extant",   6, 2, 9, 3, 5, 4,10,  9, 6, 8, 8, 5, 8, 6,  2, 5, 8, 7, 3, 5),
    # Sephardic Judaism as a continuous tradition through the Mediterranean diaspora (post-1492)
    ("Sephardic Judaism",         534, "Extant",   6, 2, 8, 3, 5, 5, 9,  8, 6, 7, 7, 5, 7, 6,  2, 5, 7, 6, 4, 5),
    # Yemenite Jewish (Teimani) — ancient diasporic Jewish community, distinct rite
    ("Yemenite Jews (Teimanim)", 1500, "Extant",   3, 4, 9, 3, 4, 6, 9,  6, 8, 8, 9, 3, 7, 4,  3, 3, 8, 8, 2, 3),
    # Mitnagdim (Litvish) — anti-Hasidic Lithuanian rationalist Orthodox stream
    ("Lithuanian Judaism (Mitnagdim)",254,"Extant",5,3, 9, 3, 8, 2, 8,  8, 8, 9, 9, 4, 7, 7,  2, 4, 6, 8, 2, 4),
    # Modern Orthodox Judaism — engages modernity, diasporic + Israel-rooted
    ("Modern Orthodox Judaism",   175, "Extant",   8, 3, 8, 3, 8, 3, 5,  9, 8, 7, 8, 7, 6, 6,  3, 7, 3, 7, 4, 4),
    # Bukharan Jews — Central Asian Jewish diaspora, distinct tradition
    ("Bukharan Jews",            1000, "Extant",   4, 4, 8, 3, 3, 5, 8,  5, 7, 7, 8, 3, 7, 5,  2, 3, 6, 7, 3, 4),

    # Other notable portable / diasporic traditions worth adding for balance
    # Nizari Isma'ili (Aga Khanis) — globally dispersed Shia community
    ("Nizari Isma'ili",           955, "Extant",   8, 3,10, 6, 6, 8, 6,  9, 7, 8, 6, 6, 7, 7,  2, 6, 5, 8, 4, 2),
    # Dawoodi Bohra Isma'ili — South Asian / global diaspora, tight-knit
    ("Dawoodi Bohra",             430, "Extant",   8, 3,10, 5, 5, 8, 5,  9, 8, 9, 9, 6, 8, 8,  2, 6, 4, 9, 2, 2),

    # --- Additional diasporic / portable traditions (further Land-correlation balancing) ---
    # Parsis — Indian Zoroastrians, ~1300y of diasporic continuity, famously declining demographically
    ("Parsis (Indian Zoroastrians)",1300,"Extant",10, 2, 8, 3,10, 5, 4,  7, 2, 7, 7, 7, 6, 6,  2, 7, 3, 8, 2, 4),
    # Armenian Apostolic Church — ancient national church but >50% live in diaspora today
    ("Armenian Apostolic Church",1725, "Extant",   5, 7, 9, 2, 6, 6, 8,  9, 6, 9, 7, 6, 8, 7,  4, 6, 5, 8, 4, 4),
    # Chishti Sufi Order — S Asian Sufism, mass populist devotion, syncretic
    ("Chishti Sufi Order",        832, "Extant",   4, 4, 8, 6, 2,10, 3,  7, 6, 4, 7, 5, 4, 5,  2, 5, 3, 5, 8, 4),
    # Mevlevi Order (Whirling Dervishes) — Konya base but practiced globally; banned in Turkey 1925
    ("Mevlevi Order",             753, "Extant",   6, 5, 7, 5, 7,10, 6,  6, 3, 4, 8, 4, 4, 6,  3, 4, 4, 4, 7, 5),
    # Tijaniyya Sufi — West African mass Sufi order, founded 1781
    ("Tijaniyya Sufi",            245, "Extant",   4, 4, 9, 6, 2,10, 4,  8, 8, 7, 8, 6, 5, 7,  2, 6, 3, 7, 5, 3),
    # Yarsanism (Ahl-e Haqq) — Kurdish esoteric tradition, ~700y
    ("Yarsanism (Ahl-e Haqq)",    700, "Extant",   3, 8, 8, 5, 2,10, 8,  6, 7, 7, 8, 3, 7, 6,  2, 4, 7, 7, 2, 4),
    # Ukrainian Greek Catholic Church — Uniate, 1596-present, Soviet suppression
    ("Ukrainian Greek Catholic", 430, "Extant",    5, 7, 8, 2, 5, 6, 8,  8, 6, 7, 7, 7, 6, 7,  3, 6, 5, 7, 5, 4),
]

HEADERS = [
    "Group", "Longevity_Years", "Status",
    "Econ", "Land", "Auth", "Lead", "Pop", "R/M", "Ext",
    "S1", "S2", "S3", "RF", "S5", "S6", "S7",       # S4 -> RF (rename only)
    "D", "P", "H", "Ret", "Elas", "BD",
    "SC", "CC", "SM", "RA", "EN",                    # Stark/Iannaccone/Sosis
    "PS", "AC", "PT",                                # Group-Context
    "EnD", "Disp", "Lang", "Endow",                  # NEW: Persistence Mechanics
    "Rupture_Score", "Persistence_Index", "Actual_Growth",
]


# 8 new features per group, scored against the rubric in features.md.
# Tuple order: (SC, CC, SM, RA, EN, PS, AC, PT)
#
#   SC  Strictness_Cost
#   CC  Cultural_Continuity
#   SM  Stigma_Markers
#   RA  Ritual_Arousal
#   EN  External_Network_Openness
#   PS  Parent_Share (rough % of parent tradition; current for extant / peak for extinct)
#   AC  Armed_Capacity
#   PT  Parent_Tension (tension with parent tradition specifically; distinct from Ext)
#
# First-pass scoring. Anchors come from Stark (1996), Iannaccone (1994), Sosis &
# Bressler (2003), and Whitehouse (modes of religiosity). Refine as needed.
EXTRA_FEATURES: dict[str, tuple[int, int, int, int, int, int, int, int]] = {
    # Second Temple / Antique Jewish
    "Pharisees":                            (8,  9, 5, 4, 5, 4, 2, 5),
    "Sadducees":                            (6, 10, 6, 4, 5, 2, 4, 4),
    "Sons of Prophets":                     (7,  8, 6, 8, 4, 1, 2, 6),
    "Zadokite Priests":                     (8, 10, 8, 5, 6, 3, 5, 2),
    "Elephantine Jews":                     (6,  8, 5, 4, 6, 1, 4, 5),
    "Essenes":                              (10, 8, 8, 6, 1, 1, 3, 8),
    "Philo-Hellenists":                     (2,  4, 2, 3, 9, 2, 1, 6),
    "Jewish Christians":                    (7,  7, 5, 7, 4, 1, 1, 10),
    "Karaites":                             (8,  4, 5, 4, 4, 3, 2, 8),
    "Khazars":                              (5,  6, 5, 4, 7, 1, 8, 2),
    "Sp. Kabbalists":                       (6,  8, 4, 7, 5, 1, 1, 4),
    "Chassidei Ashk.":                      (8,  8, 5, 6, 3, 1, 1, 5),
    "Golden Age Phil.":                     (2,  6, 2, 2, 10, 1, 1, 4),
    "Sabbateans":                           (4,  4, 4, 9, 5, 2, 1, 10),
    "Jacob Frankists":                      (4,  2, 4, 9, 5, 1, 1, 10),

    # Anabaptist / Pietist / heterodox medieval
    "Amish":                                (10, 8,10, 2, 1, 1, 1, 2),
    "Early Mormons":                        (9,  4, 7, 5, 4, 1,10, 9),
    "Sikh Khalsa":                          (8,  5, 9, 6, 5, 3, 8, 6),
    "Jains":                                (9,  5, 6, 4, 6, 1, 1, 4),
    "Arian Christians":                     (5,  8, 4, 4, 7, 3, 4, 9),
    "Paulicians":                           (7,  4, 5, 6, 3, 1, 4,10),
    "Gnosticism (late period)":             (3,  3, 2, 4, 8, 1, 1,10),
    "Albigensians (Cathars)":               (8,  3, 6, 5, 4, 1, 3,10),
    "Shakers":                              (10, 6, 8, 8, 2, 1, 1, 4),
    "Huguenots":                            (5,  9, 4, 4, 6, 2, 6, 7),
    "Monophysitism (pre-Chalcedon)":        (6,  9, 4, 5, 6, 4, 4, 8),
    "Donatism":                             (8,  8, 5, 5, 4, 3, 4, 9),
    "Nestorian Church":                     (6,  8, 4, 4, 6, 2, 4, 8),
    "Bogomils":                             (7,  3, 4, 6, 3, 1, 2,10),
    "Mithraism":                            (6,  4, 4, 6, 8, 3, 5, 2),
    "Mazdakism":                            (9,  4, 5, 5, 4, 1, 6,10),
    "Takiya (Isma'ili)":                    (7,  4, 4, 5, 5, 1, 5, 9),
    "Baha'i Faith":                         (5,  4, 2, 3, 9, 1, 1,10),
    "Waldensians":                          (7,  8, 5, 4, 5, 1, 2, 9),
    "Lollardy":                             (6,  8, 4, 4, 6, 1, 2, 9),
    "Hussites":                             (6,  8, 4, 5, 5, 2, 7, 9),

    # Reformation
    "Lutheranism (Early)":                  (5, 10, 3, 4, 7, 3, 5, 9),
    "Calvinism (Early)":                    (7,  9, 3, 4, 6, 2, 6, 9),
    "Anabaptists (Swiss)":                  (8,  9, 6, 4, 3, 1, 1,10),
    "Society of Friends (Quakers)":         (5,  8, 4, 2, 8, 1, 1, 7),
    "Methodism (Early)":                    (5,  9, 3, 7, 8, 2, 1, 6),
    "Salvation Army":                       (4,  9, 6, 6, 9, 1, 1, 4),
    "Seventh-day Adventists":               (7,  8, 5, 5, 7, 1, 1, 5),
    "Jehovah's Witnesses":                  (8,  6, 6, 4, 4, 1, 1, 8),
    "Christian Science":                    (6,  4, 4, 3, 8, 1, 1, 7),
    "Unity School of Christianity":         (3,  4, 2, 3, 9, 1, 1, 5),
    "Hare Krishnas (ISKCON)":               (8,  2, 9, 8, 4, 1, 1, 4),

    # Closed ethno-religions
    "Druze":                                (8,  4, 6, 5, 2, 1, 7, 9),
    "Alawites":                             (7,  4, 5, 6, 3, 1, 8, 9),
    "Yazidis":                              (8,  3, 6, 6, 2, 1, 5, 8),
    "Zoroastrianism (Post-Sassanian)":      (7, 10, 4, 4, 6, 1, 2, 2),
    "Mandaeism":                            (8,  5, 5, 5, 2, 1, 1, 7),
    "Manichaeism (later sects)":            (8,  5, 5, 5, 4, 2, 2,10),

    # East / South Asian
    "Shinto (Pre-Meiji)":                   (4, 10, 3, 5,10,10, 7, 1),
    "Taoism (Celestial Masters)":           (6,  8, 4, 6, 8, 4, 6, 4),
    "Neo-Confucianism":                     (4, 10, 3, 3,10,10, 7, 1),
    "Pure Land Buddhism":                   (4,  9, 3, 4, 9, 8, 3, 3),
    "Zen Buddhism (Early)":                 (7,  8, 4, 5, 6, 3, 4, 4),
    "Theravada (Sri Lanka)":                (7, 10, 5, 4, 8, 8, 5, 2),
    "Digambara Jainism":                    (10, 8,10, 4, 4, 2, 1, 2),
    "Ajivika":                              (8,  5, 6, 5, 4, 1, 2, 7),
    "Sufi Orders (Early Qadiri)":           (6,  8, 4, 8, 8, 2, 3, 4),
    "Ibadi Islam":                          (7,  6, 4, 4, 7, 1, 8, 6),
    "Mutazilism":                           (3,  8, 2, 2, 9, 1, 2, 7),
    "Wahhabism":                            (10, 8, 8, 4, 4, 5,10, 7),
    "Ahmadiyya":                            (6,  6, 4, 4, 6, 2, 1,10),
    "Rastafari":                            (6,  4, 8, 8, 5, 1, 1, 5),

    # Eastern / Oriental Christianity
    "Coptic Orthodox Church":               (6, 10, 4, 5, 6, 2, 2, 2),
    "Ethiopian Orthodox Tewahedo":          (6, 10, 4, 5, 9, 2, 5, 2),
    "Russian Old Believers":                (9,  8, 7, 5, 2, 2, 2,10),
    "Eastern Orthodox Church":              (4, 10, 3, 5, 9, 6, 4, 3),
    "Roman Catholic Church":                (4, 10, 3, 4,10,10, 5, 2),

    # Anglophone Protestant
    "Baptists (Early)":                     (5,  9, 3, 5, 8, 2, 1, 5),
    "Presbyterians (Scottish)":             (5,  9, 3, 4, 8, 2, 4, 5),
    "Congregationalism":                    (4,  9, 3, 4, 8, 1, 2, 4),
    "Episcopalianism":                      (3, 10, 3, 3,10, 1, 2, 2),
    "Restoration Movement (Disciples)":     (4,  9, 3, 5, 9, 1, 1, 4),
    "Church of God (Anderson, IN)":         (5,  8, 3, 6, 8, 1, 1, 3),
    "Pentecostalism (Early Azusa)":         (5,  8, 4,10, 7, 2, 1, 5),
    "Assembly of God":                      (5,  8, 4, 8, 8, 2, 1, 3),
    "Church of the Nazarene":               (6,  8, 4, 6, 8, 1, 1, 3),

    # Modern Esoteric / Asian-derived / NRMs
    "Theosophy":                            (2,  2, 2, 3,10, 1, 1, 4),
    "Esoteric Buddhism (Tibet)":            (7,  8, 7, 7, 5, 2, 3, 4),
    "Nichiren Buddhism (Soka Gakkai)":      (6,  8, 4, 6, 7, 2, 1, 6),
    "Paganism (Icelandic Asatru)":          (3,  4, 4, 5, 9, 1, 1, 2),
    "Unitarian Universalism":               (1,  4, 1, 2,10, 1, 1, 4),
    "Sufi Order International":             (3,  3, 2, 5,10, 1, 1, 3),
    "Transcendental Meditation":            (2,  2, 1, 3,10, 1, 1, 2),
    "Native American Church":               (6,  4, 4, 9, 6, 2, 1, 4),
    "Wicca (Gardnerian)":                   (3,  2, 3, 5, 9, 1, 1, 3),
    "Dukhobors":                            (8,  5, 6, 5, 3, 1, 1, 9),
    "Mennonites (Conservative)":            (10, 8, 9, 2, 2, 1, 1, 2),
    "Hutterites":                           (10, 8, 9, 2, 1, 1, 1, 2),
    "Community of Christ (RLDS)":           (3,  8, 2, 3, 9, 1, 1, 3),
    "Scientology":                          (8,  2, 3, 4, 4, 1, 2, 5),
    "Atheist/Secular Humanism (Historical)":(1,  2, 1, 1,10, 2, 1, 2),
    "Episcopal Church (USA)":               (2, 10, 2, 3,10, 1, 2, 2),
    "Anglican Church of Canada":            (2, 10, 2, 3,10, 1, 2, 2),
    "Unification Church (Moonies)":         (8,  4, 4, 5, 5, 1, 1, 7),
    "Shia Islam (Twelver)":                 (7,  8, 5, 7, 7, 6, 8, 6),
    "Kharijite Islam":                      (8,  6, 5, 4, 3, 1, 8,10),
    "Moorish Science Temple of America":    (6,  3, 5, 6, 5, 1, 1, 6),
    "Nation of Islam":                      (8,  3, 6, 7, 5, 1, 3, 8),
    "Black Hebrew Israelites (Original)":   (7,  4, 6, 7, 4, 1, 2, 8),
    "Church of Satan (LaVeyan)":            (2,  2, 2, 4,10, 1, 1, 3),
    "Ordo Templi Orientis (OTO)":           (3,  2, 3, 6, 9, 1, 1, 4),
    "Theosophical Society Adyar":           (2,  3, 2, 3,10, 1, 1, 3),
    "Raja Yoga (Self-Realization Fellowship)":(4, 3, 3, 4, 9, 1, 1, 3),
    "Vedanta Societies":                    (2,  3, 2, 3,10, 1, 1, 3),
    "Church of Scientology (Sea Org)":      (10, 2, 5, 4, 2, 1, 4, 5),
    "Unitarianism (Historical)":            (2,  8, 2, 3,10, 1, 1, 5),
    "Universalism (Historical)":            (2,  8, 2, 3,10, 1, 1, 4),

    # US Holiness / Pentecostal / Methodist family
    "Congregational Holiness Church":       (5,  8, 4, 7, 8, 1, 1, 3),
    "Apostolic Faith Mission (South Africa)":(5, 8, 4, 8, 7, 2, 1, 3),
    "Church of God of Prophecy":            (5,  8, 4, 7, 7, 1, 1, 3),
    "Church of God (Cleveland, TN)":        (5,  8, 4, 7, 7, 2, 1, 3),
    "Holiness Movement (Late 19th C)":      (5,  8, 4, 6, 8, 1, 1, 3),
    "African Methodist Episcopal Church":   (4,  9, 3, 6, 8, 2, 1, 3),
    "African Methodist Episcopal Zion Church":(4, 9, 3, 6, 8, 2, 1, 3),
    "Christian Reformed Church":            (5,  9, 3, 4, 7, 1, 1, 3),
    "Free Methodist Church":                (5,  8, 4, 6, 8, 1, 1, 3),
    "Primitive Methodism":                  (6,  8, 4, 6, 7, 1, 1, 4),
    "Wesleyan Church":                      (5,  8, 4, 6, 8, 1, 1, 3),
    "Disciples of Christ":                  (3,  9, 2, 4,10, 1, 1, 3),
    "Church of Christ (Non-Instrumental)":  (6,  9, 4, 4, 7, 1, 1, 4),
    "Christadelphians":                     (6,  7, 3, 3, 6, 1, 1, 6),
    "Plymouth Brethren":                    (6,  8, 4, 3, 5, 1, 1, 4),
    "Exclusive Brethren":                   (10, 8, 7, 3, 1, 1, 1, 5),

    # Russian sects
    "Khlysty":                              (8,  4, 5,10, 2, 1, 1,10),
    "Skoptsy":                              (10, 2, 8, 8, 1, 1, 1,10),
    "Molokans":                             (7,  7, 4, 4, 3, 1, 1, 9),
    "Subbotniki":                           (8,  4, 5, 4, 3, 1, 1,10),
    "Tolstoyans":                           (4,  5, 3, 3, 5, 1, 1, 9),

    # African / Diasporic
    "Yoruba Traditional (Ifa)":             (5, 10, 4, 8,10, 5, 4, 2),
    "Vodun (West African)":                 (6,  8, 5, 9, 8, 4, 3, 4),
    "Candomble":                            (5,  7, 4, 9, 8, 2, 1, 4),
    "Santeria (Lukumi)":                    (5,  7, 4, 9, 8, 2, 1, 4),
    "Zion Christian Church (SA)":           (6,  6, 5, 8, 7, 4, 1, 4),
    "Kimbanguism":                          (6,  6, 4, 7, 7, 3, 1, 5),

    # East Asian / Japanese New Religions
    "Tendai Buddhism":                      (6, 10, 4, 5, 8, 2, 4, 2),
    "Shingon Buddhism":                     (7,  9, 5, 6, 8, 2, 4, 2),
    "Jodo Shinshu":                         (4,  9, 3, 4,10, 8, 3, 2),
    "Tenrikyo":                             (6,  4, 4, 5, 7, 1, 1, 4),
    "Oomoto":                               (5,  4, 3, 5, 6, 1, 1, 5),
    "Won Buddhism (Korea)":                 (4,  7, 3, 4, 8, 1, 1, 3),
    "Cao Dai":                              (6,  4, 4, 5, 6, 2, 2, 6),

    # South Asian
    "Lingayats (Veerashaiva)":              (7,  4, 5, 5, 8, 2, 2, 5),
    "Brahmo Samaj":                         (3,  4, 2, 2,10, 1, 1, 7),
    "Arya Samaj":                           (6,  6, 3, 4, 8, 2, 2, 5),
    "Swaminarayan (BAPS)":                  (8,  6, 6, 5, 7, 2, 1, 4),
    "Radhasoami (Sant Mat)":                (7,  4, 4, 5, 7, 1, 1, 3),
    "Tibetan Bon":                          (7,  4, 5, 6, 4, 1, 2, 5),

    # Islamic offshoots
    "Zaydi Shia":                           (6,  6, 4, 4, 7, 2, 8, 5),
    "Alevi":                                (5,  4, 4, 7, 6, 3, 2, 8),
    "Bektashi Sufi":                        (6,  4, 4, 8, 7, 1, 2, 7),
    "Naqshbandi Sufi":                      (7,  8, 4, 6, 8, 2, 3, 3),
    "Sanusi Order":                         (7,  7, 4, 6, 6, 1, 7, 5),

    # Ancient / Classical Mediterranean
    "Eleusinian Mysteries":                 (4,  8, 3, 8,10, 3, 1, 2),
    "Cult of Isis":                         (4,  4, 3, 7,10, 4, 1, 3),
    "Pythagoreans":                         (8,  4, 5, 5, 4, 1, 1, 5),
    "Stoicism":                             (4,  8, 2, 2,10, 2, 2, 2),
    "Neoplatonism":                         (4,  6, 2, 4, 8, 1, 1, 5),
    "Marcionism":                           (7,  4, 4, 4, 4, 2, 1,10),
    "Montanism":                            (7,  4, 4, 9, 4, 1, 1,10),

    # Other Christian
    "Jansenism":                            (7,  9, 3, 4, 8, 1, 2, 8),
    "Old Catholic Church":                  (4, 10, 3, 4, 9, 1, 1, 6),
    "Hesychasm":                            (8,  9, 5, 4, 4, 2, 1, 3),

    # Modern Jewish movements + diasporic Jewish (the strategic ones for endgame)
    "Reform Judaism":                       (2, 10, 1, 3,10, 6, 1, 5),
    "Conservative Judaism":                 (4, 10, 2, 4, 9, 4, 1, 4),
    "Reconstructionist Judaism":            (2, 10, 1, 3,10, 1, 1, 4),
    "Hasidic Judaism":                      (10, 8,10, 7, 2, 4, 1, 4),
    "Samaritans":                           (8,  4, 4, 6, 2, 1, 2, 8),
    "Beta Israel (Ethiopian Jews)":         (8,  8, 5, 5, 4, 2, 1, 6),
    "Rabbinic Judaism":                     (8, 10, 5, 5, 5,10, 2, 2),
    "Sephardic Judaism":                    (7, 10, 4, 4, 6, 5, 2, 2),
    "Yemenite Jews (Teimanim)":             (9, 10, 6, 5, 4, 3, 2, 3),
    "Lithuanian Judaism (Mitnagdim)":       (10,10, 8, 4, 3, 3, 1, 3),
    "Modern Orthodox Judaism":              (7, 10, 5, 4, 8, 4, 2, 4),
    "Bukharan Jews":                        (8, 10, 4, 4, 4, 2, 1, 3),
    "Nizari Isma'ili":                      (6,  4, 2, 4,10, 1, 2, 8),
    "Dawoodi Bohra":                        (8,  5, 6, 5, 5, 1, 2, 8),
    "Parsis (Indian Zoroastrians)":         (6,  6, 3, 5,10, 1, 1, 3),
    "Armenian Apostolic Church":            (5, 10, 4, 5, 8, 2, 4, 3),
    "Chishti Sufi Order":                   (5,  7, 3, 8,10, 2, 1, 3),
    "Mevlevi Order":                        (5,  4, 4, 9, 8, 1, 1, 4),
    "Tijaniyya Sufi":                       (6,  7, 4, 8, 8, 3, 2, 3),
    "Yarsanism (Ahl-e Haqq)":               (8,  4, 4, 6, 3, 1, 2, 8),
    "Ukrainian Greek Catholic":             (4,  9, 3, 5, 9, 1, 2, 4),
}


# Persistence-mechanics features (round 2, added 2026-05).
# Tuple order: (EnD, Disp, Lang, Endow)
#
#   EnD    Endogamy strictness     — % of marriages in-group
#   Disp   Geographic dispersion   — # of major population centers
#   Lang   Distinct community lang — daily-use community register vs. liturgical-only
#   Endow  Institutional endowment — beyond member wealth (treasury, properties, waqf)
#
# Anchors (see features.md):
#   EnD   1=Episcopalians (~30%); 4=Reform Jews (~50%); 7=Modern Orthodox (~90%);
#         10=Samaritans/Druze/Haredi (>98%)
#   Disp  1=single town (Samaritans); 4=single country/region (Druze); 7=multi-continental
#         (Mormons, Orthodox Jewry); 10=global ubiquity (Catholic, Sunni)
#   Lang  1=no distinct (UU); 4=ceremonial-only (Latin); 7=living liturgical+community
#         (Modern Orthodox Hebrew); 10=full daily community (Hasidic Yiddish, Druze)
#   Endow 1=no central wealth; 4=local property; 7=major denominational endowment;
#         10=state-treasury level (Vatican, LDS $150B+, Wahhabi-Saudi)
EXTRA_FEATURES_2: dict[str, tuple[int, int, int, int]] = {
    # Second Temple / Antique Jewish
    "Pharisees":                            (8, 5, 8, 4),
    "Sadducees":                            (9, 2, 9, 9),
    "Sons of Prophets":                     (6, 2, 8, 1),
    "Zadokite Priests":                     (10, 2, 10, 9),
    "Elephantine Jews":                     (8, 1, 8, 4),
    "Essenes":                              (10, 2, 9, 4),
    "Philo-Hellenists":                     (4, 3, 5, 3),
    "Jewish Christians":                    (6, 4, 7, 2),
    "Karaites":                             (9, 4, 8, 3),
    "Khazars":                              (4, 2, 4, 6),
    "Sp. Kabbalists":                       (8, 3, 9, 2),
    "Chassidei Ashk.":                      (9, 2, 8, 2),
    "Golden Age Phil.":                     (5, 2, 5, 3),
    "Sabbateans":                           (8, 5, 7, 3),
    "Jacob Frankists":                      (6, 2, 6, 2),

    # Anabaptist / Pietist / heterodox medieval
    "Amish":                                (10, 4, 10, 3),
    "Early Mormons":                        (9, 3, 5, 4),
    "Sikh Khalsa":                          (8, 5, 9, 6),
    "Jains":                                (9, 5, 7, 7),
    "Arian Christians":                     (5, 7, 4, 6),
    "Paulicians":                           (7, 3, 4, 2),
    "Gnosticism (late period)":             (4, 6, 5, 2),
    "Albigensians (Cathars)":               (7, 3, 4, 4),
    "Shakers":                              (10, 2, 4, 5),
    "Huguenots":                            (8, 5, 4, 5),
    "Monophysitism (pre-Chalcedon)":        (7, 6, 7, 6),
    "Donatism":                             (8, 3, 5, 5),
    "Nestorian Church":                     (7, 8, 8, 6),
    "Bogomils":                             (7, 3, 4, 2),
    "Mithraism":                            (3, 7, 4, 4),
    "Mazdakism":                            (5, 2, 5, 3),
    "Takiya (Isma'ili)":                    (9, 5, 5, 7),
    "Baha'i Faith":                         (4, 9, 4, 7),
    "Waldensians":                          (8, 4, 5, 3),
    "Lollardy":                             (5, 3, 4, 1),
    "Hussites":                             (6, 3, 5, 4),

    # Reformation
    "Lutheranism (Early)":                  (5, 7, 4, 7),
    "Calvinism (Early)":                    (6, 7, 4, 6),
    "Anabaptists (Swiss)":                  (9, 5, 5, 3),
    "Society of Friends (Quakers)":         (7, 6, 4, 6),
    "Methodism (Early)":                    (5, 8, 3, 6),
    "Salvation Army":                       (4, 9, 3, 7),
    "Seventh-day Adventists":               (6, 9, 3, 7),
    "Jehovah's Witnesses":                  (8, 9, 5, 7),
    "Christian Science":                    (5, 5, 4, 6),
    "Unity School of Christianity":         (3, 5, 3, 4),
    "Hare Krishnas (ISKCON)":               (6, 8, 7, 6),

    # Closed ethno-religions
    "Druze":                                (10, 3, 8, 5),
    "Alawites":                             (9, 3, 7, 7),
    "Yazidis":                              (10, 2, 7, 3),
    "Zoroastrianism (Post-Sassanian)":      (9, 3, 9, 5),
    "Mandaeism":                            (9, 2, 9, 2),
    "Manichaeism (later sects)":            (5, 6, 6, 3),

    # East / South Asian
    "Shinto (Pre-Meiji)":                   (8, 4, 6, 8),
    "Taoism (Celestial Masters)":           (6, 5, 7, 6),
    "Neo-Confucianism":                     (7, 5, 6, 9),
    "Pure Land Buddhism":                   (5, 7, 5, 7),
    "Zen Buddhism (Early)":                 (5, 6, 6, 6),
    "Theravada (Sri Lanka)":                (7, 5, 8, 7),
    "Digambara Jainism":                    (10, 4, 8, 6),
    "Ajivika":                              (6, 2, 5, 2),
    "Sufi Orders (Early Qadiri)":           (5, 8, 5, 5),
    "Ibadi Islam":                          (7, 3, 5, 6),
    "Mutazilism":                           (3, 4, 3, 4),
    "Wahhabism":                            (7, 8, 5, 10),
    "Ahmadiyya":                            (7, 8, 4, 5),
    "Rastafari":                            (5, 6, 6, 2),

    # Eastern / Oriental Christianity
    "Coptic Orthodox Church":               (8, 4, 9, 5),
    "Ethiopian Orthodox Tewahedo":          (7, 4, 9, 6),
    "Russian Old Believers":                (9, 4, 8, 3),
    "Eastern Orthodox Church":              (6, 8, 7, 8),
    "Roman Catholic Church":                (5, 10, 4, 10),

    # Anglophone Protestant
    "Baptists (Early)":                     (5, 9, 2, 6),
    "Presbyterians (Scottish)":             (5, 7, 2, 6),
    "Congregationalism":                    (4, 5, 2, 5),
    "Episcopalianism":                      (3, 7, 2, 8),
    "Restoration Movement (Disciples)":     (5, 6, 2, 5),
    "Church of God (Anderson, IN)":         (5, 5, 2, 5),
    "Pentecostalism (Early Azusa)":         (5, 9, 4, 4),
    "Assembly of God":                      (6, 9, 4, 6),
    "Church of the Nazarene":               (5, 7, 2, 5),

    # Modern Esoteric / Asian-derived / NRMs
    "Theosophy":                            (2, 5, 3, 4),
    "Esoteric Buddhism (Tibet)":            (6, 5, 9, 6),
    "Nichiren Buddhism (Soka Gakkai)":      (5, 7, 5, 8),
    "Paganism (Icelandic Asatru)":          (3, 4, 3, 2),
    "Unitarian Universalism":               (2, 4, 1, 5),
    "Sufi Order International":             (2, 5, 3, 3),
    "Transcendental Meditation":            (2, 7, 3, 6),
    "Native American Church":               (7, 3, 6, 3),
    "Wicca (Gardnerian)":                   (3, 6, 4, 2),
    "Dukhobors":                            (9, 3, 6, 3),
    "Mennonites (Conservative)":            (10, 7, 7, 5),
    "Hutterites":                           (10, 3, 9, 7),
    "Community of Christ (RLDS)":           (4, 5, 3, 6),
    "Scientology":                          (5, 7, 5, 9),
    "Atheist/Secular Humanism (Historical)":(1, 8, 1, 3),
    "Episcopal Church (USA)":               (2, 4, 2, 8),
    "Anglican Church of Canada":            (2, 3, 2, 7),
    "Unification Church (Moonies)":         (8, 7, 5, 8),
    "Shia Islam (Twelver)":                 (5, 8, 6, 8),
    "Kharijite Islam":                      (9, 3, 5, 3),
    "Moorish Science Temple of America":    (6, 3, 4, 3),
    "Nation of Islam":                      (7, 3, 5, 5),
    "Black Hebrew Israelites (Original)":   (6, 3, 5, 2),
    "Church of Satan (LaVeyan)":            (1, 6, 3, 2),
    "Ordo Templi Orientis (OTO)":           (2, 6, 4, 3),
    "Theosophical Society Adyar":           (2, 5, 3, 4),
    "Raja Yoga (Self-Realization Fellowship)":(3, 5, 4, 5),
    "Vedanta Societies":                    (3, 5, 5, 4),
    "Church of Scientology (Sea Org)":      (9, 4, 6, 7),
    "Unitarianism (Historical)":            (4, 4, 1, 4),
    "Universalism (Historical)":            (4, 4, 1, 3),

    # US Holiness / Pentecostal / Methodist family
    "Congregational Holiness Church":       (5, 4, 4, 3),
    "Apostolic Faith Mission (South Africa)":(5, 7, 4, 5),
    "Church of God of Prophecy":            (5, 7, 4, 4),
    "Church of God (Cleveland, TN)":        (5, 8, 4, 6),
    "Holiness Movement (Late 19th C)":      (5, 5, 3, 3),
    "African Methodist Episcopal Church":   (5, 6, 3, 5),
    "African Methodist Episcopal Zion Church":(5, 5, 3, 4),
    "Christian Reformed Church":            (6, 5, 4, 6),
    "Free Methodist Church":                (5, 6, 3, 5),
    "Primitive Methodism":                  (5, 4, 3, 3),
    "Wesleyan Church":                      (5, 6, 3, 5),
    "Disciples of Christ":                  (3, 5, 2, 5),
    "Church of Christ (Non-Instrumental)":  (6, 5, 3, 4),
    "Christadelphians":                     (7, 5, 4, 3),
    "Plymouth Brethren":                    (7, 6, 3, 3),
    "Exclusive Brethren":                   (10, 5, 4, 5),

    # Russian sects
    "Khlysty":                              (8, 2, 5, 2),
    "Skoptsy":                              (10, 2, 5, 5),
    "Molokans":                             (8, 3, 5, 3),
    "Subbotniki":                           (8, 2, 6, 2),
    "Tolstoyans":                           (4, 3, 3, 3),

    # African / Diasporic
    "Yoruba Traditional (Ifa)":             (7, 6, 8, 5),
    "Vodun (West African)":                 (5, 5, 7, 3),
    "Candomble":                            (4, 3, 6, 3),
    "Santeria (Lukumi)":                    (4, 4, 6, 3),
    "Zion Christian Church (SA)":           (6, 3, 5, 6),
    "Kimbanguism":                          (5, 3, 5, 4),

    # East Asian / Japanese New Religions
    "Tendai Buddhism":                      (5, 4, 6, 7),
    "Shingon Buddhism":                     (5, 4, 7, 7),
    "Jodo Shinshu":                         (4, 5, 5, 8),
    "Tenrikyo":                             (5, 4, 5, 6),
    "Oomoto":                               (4, 3, 5, 4),
    "Won Buddhism (Korea)":                 (4, 3, 5, 5),
    "Cao Dai":                              (6, 3, 5, 5),

    # South Asian
    "Lingayats (Veerashaiva)":              (8, 4, 6, 5),
    "Brahmo Samaj":                         (3, 3, 3, 4),
    "Arya Samaj":                           (6, 5, 5, 6),
    "Swaminarayan (BAPS)":                  (8, 7, 6, 8),
    "Radhasoami (Sant Mat)":                (6, 5, 5, 5),
    "Tibetan Bon":                          (7, 3, 8, 3),

    # Islamic offshoots
    "Zaydi Shia":                           (7, 3, 5, 5),
    "Alevi":                                (8, 4, 7, 4),
    "Bektashi Sufi":                        (5, 4, 7, 4),
    "Naqshbandi Sufi":                      (5, 8, 5, 5),
    "Sanusi Order":                         (6, 3, 5, 6),

    # Ancient / Classical Mediterranean
    "Eleusinian Mysteries":                 (3, 3, 5, 6),
    "Cult of Isis":                         (3, 8, 5, 5),
    "Pythagoreans":                         (7, 4, 5, 2),
    "Stoicism":                             (2, 6, 3, 1),
    "Neoplatonism":                         (3, 5, 4, 2),
    "Marcionism":                           (6, 5, 4, 4),
    "Montanism":                            (6, 4, 6, 2),

    # Other Christian
    "Jansenism":                            (5, 4, 4, 5),
    "Old Catholic Church":                  (4, 4, 4, 4),
    "Hesychasm":                            (6, 5, 6, 6),

    # Modern Jewish movements + diasporic Jewish
    "Reform Judaism":                       (4, 5, 3, 6),
    "Conservative Judaism":                 (6, 4, 4, 6),
    "Reconstructionist Judaism":            (4, 3, 3, 4),
    "Hasidic Judaism":                      (10, 6, 10, 6),
    "Samaritans":                           (10, 1, 9, 2),
    "Beta Israel (Ethiopian Jews)":         (8, 2, 7, 2),
    "Rabbinic Judaism":                     (8, 9, 9, 7),
    "Sephardic Judaism":                    (8, 7, 8, 6),
    "Yemenite Jews (Teimanim)":             (9, 3, 9, 3),
    "Lithuanian Judaism (Mitnagdim)":       (10, 5, 10, 5),
    "Modern Orthodox Judaism":              (8, 6, 7, 7),
    "Bukharan Jews":                        (9, 3, 8, 4),
    "Nizari Isma'ili":                      (7, 7, 5, 8),
    "Dawoodi Bohra":                        (9, 5, 6, 7),
    "Parsis (Indian Zoroastrians)":         (9, 4, 8, 8),
    "Armenian Apostolic Church":            (7, 5, 9, 6),
    "Chishti Sufi Order":                   (5, 5, 5, 4),
    "Mevlevi Order":                        (4, 4, 6, 4),
    "Tijaniyya Sufi":                       (5, 6, 5, 5),
    "Yarsanism (Ahl-e Haqq)":               (8, 2, 6, 2),
    "Ukrainian Greek Catholic":             (5, 4, 6, 5),
}


def main() -> None:
    bad = [r for r in ROWS if len(r) != 23]
    if bad:
        raise SystemExit(f"rows with wrong column count: {[r[0] for r in bad]}")

    # Check unique group names
    names = [r[0] for r in ROWS]
    dups = {n for n in names if names.count(n) > 1}
    if dups:
        raise SystemExit(f"duplicate group names: {dups}")

    # Verify every row has both EXTRA_FEATURES dicts populated and vice versa
    name_set = set(names)
    for dict_name, d in (("EXTRA_FEATURES", EXTRA_FEATURES),
                         ("EXTRA_FEATURES_2", EXTRA_FEATURES_2)):
        missing = [n for n in names if n not in d]
        if missing:
            raise SystemExit(f"missing {dict_name} for: {missing}")
        extra_only = [n for n in d if n not in name_set]
        if extra_only:
            raise SystemExit(f"{dict_name} references unknown groups: {extra_only}")

    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        for r in ROWS:
            (group, years, status,
             econ, land, auth, lead, pop, rm, ext,
             s1, s2, s3, rf, s5, s6, s7,        # s4 -> rf
             d, p, h, ret, elas, bd) = r

            sc, cc, sm, ra, en, ps, ac, pt = EXTRA_FEATURES[group]
            end_, disp, lang, endow = EXTRA_FEATURES_2[group]

            rupture = round((d * h) / max(p, 1), 2)
            persistence = (ret + elas) * rf
            actual_growth = round((s2 * ret) / 10, 2)

            w.writerow([
                group, years, status,
                econ, land, auth, lead, pop, rm, ext,
                s1, s2, s3, rf, s5, s6, s7,
                d, p, h, ret, elas, bd,
                sc, cc, sm, ra, en,
                ps, ac, pt,
                end_, disp, lang, endow,
                rupture, persistence, actual_growth,
            ])

    print(f"wrote {len(ROWS)} rows to {OUT}")


if __name__ == "__main__":
    main()
