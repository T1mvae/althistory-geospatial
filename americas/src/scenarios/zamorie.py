"""Zamorie (Заморье) - snapshot c. 1520-1650.

Source: author's canon (История.md, Хронология.md, Cultures/Politic maps). Centres are read
off the canon maps (+-1-2 deg). strength = relative political/demographic weight (0-1);
reach = cost-distance scale in "flat-land km"; urbanism = propensity to build towns (0-1);
packages = crop complexes the society uses (config.PACKAGES). Magic is canon but has no
mapped spatial effect, so it is not modelled.
"""
NAME = "Zamorie"
TITLE = "Zamorie (Заморье), c. 1600"
YEAR = 1600

C = dict  # shorthand
CULTURES = {
    # ---------------- Old-World migrants ----------------
    "Zamorian (Rus')": C(ru="Заморская Русь", centres=[(-69.5, 44.0), (-71.5, 42.3), (-74.5, 40.9), (-77.0, 38.6),
                         (-79.5, 35.0), (-81.5, 31.5), (-81.7, 28.0), (-71.2, 46.8)],
                         strength=1.0, reach=420, packages=["cereals", "maize"], urbanism=0.9, waterborne=1.0, color="#c8323c"),
    "Vinlandic (Norse)": C(ru="Винланд", centres=[(-68.0, 51.0), (-56.0, 48.5), (-63.0, 53.5)],
                           strength=0.75, reach=520, packages=["cereals"], urbanism=0.45, waterborne=1.0, color="#3f6f7f"),
    "Pagonian (Baltic)": C(ru="Пагония", centres=[(-85.0, 44.5), (-84.7, 45.8), (-88.5, 45.0)],
                           strength=0.8, reach=330, packages=["cereals", "maize"], urbanism=0.7, waterborne=1.0, color="#c9a227"),
    "Hellen (Greek)": C(ru="Айолидония", centres=[(-79.0, 21.8), (-82.4, 23.0), (-72.3, 18.8), (-77.3, 18.1), (-66.5, 18.2)],
                        strength=0.9, reach=260, packages=["cereals", "maize", "tropical"], urbanism=1.0, waterborne=1.0, color="#3a3fb0"),
    "Japanese (Kagai no Tochi)": C(ru="Кагай но Точи", centres=[(-122.3, 37.8), (-120.8, 37.0), (-121.5, 39.0)],
                                   strength=0.7, reach=280, packages=["cereals", "maize"], urbanism=0.8, waterborne=1.0, color="#e377c2"),
    "English (Louisiana)": C(ru="Британская Луизиана", centres=[(-95.3, 29.5)], strength=0.45, reach=230,
                             packages=["cereals", "maize"], urbanism=0.6, color="#f08080"),
    "French (Louisiana)": C(ru="Французская Луизиана", centres=[(-90.1, 30.0), (-89.5, 37.0)], strength=0.45, reach=260,
                            packages=["cereals", "maize"], urbanism=0.6, color="#6a6ad9"),
    "Spanish (C. America)": C(ru="Испанская Центр. Америка", centres=[(-86.0, 15.9), (-79.5, 9.0)], strength=0.45,
                              reach=200, packages=["cereals", "maize", "tropical"], urbanism=0.6, color="#f2d22e"),
    "Portuguese (Columbia)": C(ru="Португальская Колумбия", centres=[(-71.6, 10.6)], strength=0.45, reach=230,
                               packages=["cereals", "maize", "tropical"], urbanism=0.6, color="#2e8b57"),
    "Kalmar (Greenland)": C(ru="Кальмарская уния", centres=[(-46.0, 61.0)], strength=0.25, reach=250,
                            packages=["cereals"], urbanism=0.2, color="#b0b0b0"),
    # ---------------- Indigenous nations ----------------
    "Iroquoian (Haudenosaunee, Huron, Erie)": C(ru="Ирокезы", centres=[(-76.5, 42.9), (-79.5, 44.8), (-81.0, 41.5)],
                                                strength=0.65, reach=260, packages=["maize"], urbanism=0.5, color="#4fb3d9"),
    "Shawnee / Miami-Illinois": C(ru="Шауни", centres=[(-86.0, 38.0), (-87.5, 40.5)], strength=0.5, reach=280,
                                  packages=["maize"], urbanism=0.4, color="#7fbf7f"),
    "Cherokee": C(ru="Чероки", centres=[(-84.0, 35.4)], strength=0.6, reach=230, packages=["maize"], urbanism=0.5,
                  color="#5aa05a"),
    "Muskogean (Creek, Choctaw)": C(ru="Крики, чокто", centres=[(-85.3, 32.5), (-89.0, 32.3)], strength=0.6, reach=270,
                                    packages=["maize"], urbanism=0.5, color="#a5865f"),
    "Powhatan / Catawba": C(ru="Поухатаны, катоба", centres=[(-77.3, 37.4), (-81.0, 34.6)], strength=0.4, reach=200,
                            packages=["maize"], urbanism=0.4, color="#2f6f2f"),
    "Cree-Ojibwe": C(ru="Кри, оджибве", centres=[(-97.0, 50.0), (-92.0, 53.5), (-84.0, 49.0)], strength=0.6, reach=650,
                     packages=[], urbanism=0.15, color="#9b6fc6"),
    "Siouan Plains (Lakota, Dakota, Nakota)": C(ru="Лакота, дакота", centres=[(-101.0, 45.0), (-94.5, 44.0), (-104.0, 50.5)],
                                                strength=0.55, reach=480, packages=[], urbanism=0.15, waterborne=0.3, color="#0d6e2b"),
    "Caddoan Plains (Pawnee, Wichita, Caddo)": C(ru="Пауни, уичита, кадо", centres=[(-98.5, 40.8), (-97.5, 35.3), (-94.5, 32.5), (-93.0, 39.0)],
                                                 strength=0.55, reach=380, packages=["maize"], urbanism=0.35, waterborne=0.4, color="#e0a96d"),
    "Southwest (Hopi, Navajo, Apache, Tanoan)": C(ru="Хопи, навахо, апачи", centres=[(-110.5, 35.8), (-108.0, 35.6), (-103.0, 33.5), (-106.4, 31.8)],
                                                  strength=0.5, reach=330, packages=["maize"], urbanism=0.35, waterborne=0.2, color="#87ceeb"),
    "Great Basin (Ute, Shoshone, Paiute)": C(ru="Юты, шошоны", centres=[(-108.0, 39.0), (-112.0, 41.0), (-116.5, 39.0)],
                                             strength=0.4, reach=420, packages=[], urbanism=0.1, waterborne=0.3, color="#a6c8e8"),
    "Pacific Northwest (Salish, Penutian, Haida, Tlingit)": C(ru="Сэлиши, хайда", centres=[(-122.5, 47.5), (-122.5, 44.0), (-130.5, 54.0), (-134.5, 58.0)],
                                                              strength=0.5, reach=330, packages=[], urbanism=0.35, waterborne=1.0, color="#8e44ad"),
    "Athabaskan Subarctic": C(ru="Атабаски", centres=[(-122.0, 57.5), (-110.0, 56.0), (-145.0, 63.0)], strength=0.35,
                              reach=700, packages=[], urbanism=0.05, color="#d4e157"),
    "Aleut-Eyak": C(ru="Алеуты", centres=[(-155.0, 57.5), (-145.0, 60.5)], strength=0.3, reach=280, packages=[],
                    urbanism=0.1, color="#7a7aa8"),
    "Northern Mexico (Opata, Yaqui, Tohono, Coahuiltecan)": C(ru="Опата, яки, тохоно", centres=[(-109.5, 29.0), (-106.5, 27.0), (-113.0, 31.8), (-100.0, 27.5)],
                                                              strength=0.4, reach=360, packages=["maize"], urbanism=0.3, waterborne=0.3, color="#bcbd22"),
    "Aztlan (Excan Tlahtoloyan)": C(ru="Ацтлан", centres=[(-99.1, 19.4), (-103.3, 20.7), (-96.7, 17.1), (-97.4, 20.4)],
                                    strength=1.0, reach=480, packages=["maize"], urbanism=1.0, waterborne=0.3, color="#6b8e23"),
    "Maya (Mutul)": C(ru="Мутуль", centres=[(-89.5, 20.6), (-89.6, 17.2), (-90.6, 14.8), (-88.2, 18.5)],
                      strength=0.9, reach=330, packages=["maize", "tropical"], urbanism=0.9, waterborne=0.5, color="#8b1a1a"),
    "Lenca-Nicarao": C(ru="Ленка, никарао", centres=[(-87.5, 14.3), (-85.8, 12.3)], strength=0.4, reach=200,
                       packages=["maize"], urbanism=0.45, color="#1f6f78"),
    "Muisca and northern Andes": C(ru="Муиска", centres=[(-73.8, 5.0), (-72.3, 11.4), (-76.5, 4.0)], strength=0.6,
                                   reach=260, packages=["maize", "andean"], urbanism=0.6, waterborne=0.2, color="#a0522d"),
    "Arawak (Orinoco)": C(ru="Аравак", centres=[(-66.0, 8.0), (-62.0, 6.5)], strength=0.4, reach=550,
                          packages=["tropical"], urbanism=0.25, waterborne=0.9, color="#9575cd"),
    "Tupi (Amazonia, Atlantic Brazil)": C(ru="Тупи", centres=[(-60.0, -3.0), (-50.0, -2.0), (-40.0, -8.0), (-45.0, -20.0), (-65.0, -8.0)],
                                          strength=0.4, reach=800, packages=["tropical"], urbanism=0.25, waterborne=0.9, color="#aed581"),
    "Inca (Tawantinsuyu)": C(ru="Тауантинсуйу", centres=[(-71.97, -13.5), (-76.5, -11.0), (-79.0, -8.1), (-78.5, -0.2), (-68.2, -16.5), (-66.0, -22.0)],
                             strength=1.0, reach=600, packages=["andean", "maize"], urbanism=0.85, waterborne=0.1, niche=["andean", "irrigated"], color="#5d4037"),
}

# Capitals marked on the canon Politic Map (red/white stars), lon/lat +-1-2 deg
CANON_CAPITALS = [
    ("Pervograd (Commonwealth of Zamorie)", -68.8, 44.5, "Zamorian (Rus')"),
    ("St Lawrence capital (Zamorie / Vinland border)", -71.2, 46.8, "Zamorian (Rus')"),
    ("Pagonia (Straits of Mackinac)", -84.7, 45.8, "Pagonian (Baltic)"),
    ("Cree Federation", -97.1, 49.9, "Cree-Ojibwe"),
    ("Dakota", -92.5, 42.0, "Siouan Plains (Lakota, Dakota, Nakota)"),
    ("Pawnee", -98.0, 41.0, "Caddoan Plains (Pawnee, Wichita, Caddo)"),
    ("Hopi Federation", -101.0, 38.0, "Southwest (Hopi, Navajo, Apache, Tanoan)"),
    ("Navajo", -108.0, 36.0, "Southwest (Hopi, Navajo, Apache, Tanoan)"),
    ("Wichita", -97.5, 35.5, "Caddoan Plains (Pawnee, Wichita, Caddo)"),
    ("Apache", -101.9, 33.6, "Southwest (Hopi, Navajo, Apache, Tanoan)"),
    ("Tahoan", -106.4, 31.8, "Southwest (Hopi, Navajo, Apache, Tanoan)"),
    ("Tohono", -114.7, 32.7, "Northern Mexico (Opata, Yaqui, Tohono, Coahuiltecan)"),
    ("Shoshone", -112.0, 41.0, "Great Basin (Ute, Shoshone, Paiute)"),
    ("Salishan", -122.3, 47.6, "Pacific Northwest (Salish, Penutian, Haida, Tlingit)"),
    ("Haida", -129.0, 54.5, "Pacific Northwest (Salish, Penutian, Haida, Tlingit)"),
    ("Kagai no Tochi", -122.3, 37.8, "Japanese (Kagai no Tochi)"),
    ("Excan Tlahtoloyan", -99.1, 19.4, "Aztlan (Excan Tlahtoloyan)"),
    ("Mutul", -88.0, 18.5, "Maya (Mutul)"),
    ("Spanish Central America", -86.0, 15.9, "Spanish (C. America)"),
    ("Elliniki Symmachoi", -72.3, 18.6, "Hellen (Greek)"),
    ("Portuguese Columbia", -71.6, 10.6, "Portuguese (Columbia)"),
    ("Tawantinsuyu", -76.5, -11.0, "Inca (Tawantinsuyu)"),
    ("British Louisiana", -95.0, 29.4, "English (Louisiana)"),
    ("French Louisiana", -90.1, 30.0, "French (Louisiana)"),
]
CANON_POLYGONS = None   # only raster maps exist for Zamorie
