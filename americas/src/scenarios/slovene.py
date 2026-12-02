"""Slovene Tsardom (Словенское царство) - snapshot 1470.

Source: канон.md (authoritative) and the author's AtlasForge map, 1470 snapshot
(polygons in americas/canon/slovene_1470_states.geojson). The Tsardom is cut back to
~97 W for 1470 as the canon text requires (the map's western extent is anachronistic).
Indigenous states take their centres from the canon map / real archaeological capitals.
"""
NAME = "Slovene"
TITLE = "Slovene Tsardom (Словенское царство), 1470"
YEAR = 1470

C = dict
CULTURES = {
    "Slovene Tsardom": C(ru="Словенское царство", centres=[(-84.7, 45.8), (-83.0, 43.0), (-77.5, 43.5), (-72.5, 46.5),
                         (-71.2, 42.4), (-63.5, 45.5), (-76.5, 40.3), (-84.0, 39.5), (-76.5, 38.5), (-88.0, 44.0)],
                         strength=1.0, reach=430, packages=["cereals", "maize", "potato"], urbanism=0.85, waterborne=1.0, color="#b22222"),
    "Mogilyane (Cahokia, vassal)": C(ru="Могиляне", centres=[(-90.06, 38.66), (-92.4, 39.8)], strength=0.7, reach=260,
                                     packages=["maize", "cereals"], urbanism=0.7, waterborne=0.8, color="#d2691e", canon="Кахокия"),
    "Angel Mounds (vassal)": C(ru="Энджел-Маундс", centres=[(-87.45, 37.94), (-86.1, 36.8)], strength=0.45, reach=170,
                               packages=["maize"], urbanism=0.5, color="#f4a460", canon="Энджел-Маундс"),
    "Tsenacommacah (vassal)": C(ru="Тсенакомака", centres=[(-77.0, 37.4), (-79.3, 37.5)], strength=0.5, reach=220,
                                packages=["maize"], urbanism=0.4, color="#556b2f", canon="Тсенакомака"),
    "Inini (Cree)": C(ru="Инины", centres=[(-80.0, 53.0), (-92.0, 53.0), (-72.0, 52.0)], strength=0.4, reach=600,
                      packages=[], urbanism=0.1, waterborne=0.7, color="#9b6fc6"),
    "Caddo Principality": C(ru="Кадское княжество", centres=[(-94.57, 35.31), (-97.5, 36.5), (-99.0, 38.5)], strength=0.7,
                            reach=440, packages=["maize"], urbanism=0.35, waterborne=0.4, color="#e0a96d", canon="Кадское Княжество"),
    "Natchez": C(ru="Натчез", centres=[(-91.3, 31.6), (-95.0, 31.0), (-99.0, 30.5)], strength=0.6, reach=330,
                 packages=["maize"], urbanism=0.5, color="#c71585", canon="Натчез"),
    "Moundville (Tuskaloosa)": C(ru="Мундвиль", centres=[(-87.63, 33.0)], strength=0.4, reach=180, packages=["maize"],
                                 urbanism=0.5, color="#da70d6", canon="Мундвиль"),
    "Etowah (Coosa)": C(ru="Этова", centres=[(-84.8, 34.1), (-81.5, 34.0)], strength=0.5, reach=250, packages=["maize"],
                        urbanism=0.5, color="#5aa05a", canon="Этова"),
    "Apalachee": C(ru="Апалачи", centres=[(-84.3, 30.5), (-86.4, 31.4)], strength=0.4, reach=200, packages=["maize"],
                   urbanism=0.5, color="#20b2aa", canon="Апалачи"),
    "Calusa": C(ru="Калуса", centres=[(-81.86, 26.42), (-81.2, 28.3)], strength=0.4, reach=210, packages=[],
                urbanism=0.3, waterborne=1.0, color="#4682b4", canon="Калуса"),
    "Prairie horse peoples": C(ru="Конные народы прерий", centres=[(-100.0, 42.0), (-104.0, 47.0), (-110.0, 50.0)],
                               strength=0.5, reach=520, packages=[], urbanism=0.1, waterborne=0.3, color="#0d6e2b"),
    "Pueblo-Hohokam": C(ru="Пуэбло, хохокам", centres=[(-108.0, 35.5), (-112.0, 33.4)], strength=0.4, reach=300,
                        packages=["maize"], urbanism=0.4, waterborne=0.2, color="#87ceeb"),
    "Aztec Empire (Mexica)": C(ru="Ацтекская империя", centres=[(-99.13, 19.43), (-103.3, 20.7), (-96.7, 17.1), (-97.4, 20.4)],
                               strength=1.0, reach=500, packages=["maize"], urbanism=1.0, waterborne=0.3, color="#6b8e23", canon="Ацтекская Империя"),
    "Mayapan (Maya)": C(ru="Майяпан", centres=[(-89.46, 20.63), (-90.5, 15.0), (-86.9, 14.3), (-89.6, 17.2), (-84.5, 11.5)],
                        strength=0.9, reach=380, packages=["maize", "tropical"], urbanism=0.9, waterborne=0.5, color="#8b1a1a", canon="Майяпан"),
    "Taino": C(ru="Таино", centres=[(-78.7, 21.5), (-77.3, 18.1), (-70.5, 19.0)], strength=0.45, reach=240,
               packages=["tropical", "maize"], urbanism=0.4, waterborne=0.9, color="#3a3fb0", canon="Княжество Таино"),
    "Inca Empire": C(ru="Тауантинсуйу", centres=[(-71.97, -13.52), (-79.07, -8.1), (-78.5, -0.2), (-76.8, -9.9), (-68.2, -16.5)],
                     strength=1.0, reach=620, packages=["andean", "maize"], urbanism=0.85, waterborne=0.1, niche=["andean", "irrigated"], color="#5d4037", canon="Инкская Империя"),
    "Muisca": C(ru="Муиска", centres=[(-73.8, 5.0)], strength=0.55, reach=220, packages=["maize", "andean"],
                urbanism=0.6, waterborne=0.2, color="#a0522d", canon="Муиска"),
    "Tairona": C(ru="Тайрона", centres=[(-73.9, 11.1)], strength=0.35, reach=150, packages=["maize", "tropical"],
                 urbanism=0.5, color="#cd853f", canon="Тайрона"),
    "Zenu": C(ru="Зену", centres=[(-75.6, 8.8)], strength=0.35, reach=170, packages=["maize", "tropical"],
              urbanism=0.4, color="#bc8f8f", canon="Зену"),
    "Caquetio": C(ru="Какетио", centres=[(-69.7, 11.3)], strength=0.3, reach=170, packages=["maize", "tropical"],
                  urbanism=0.35, color="#deb887", canon="Какетио"),
    "Timoto-Cuica": C(ru="Тимото-Куика", centres=[(-71.1, 8.6)], strength=0.3, reach=150, packages=["andean", "maize"],
                      urbanism=0.4, waterborne=0.2, color="#8fbc8f", canon="Тимото-Куика"),
    "Orinoco union": C(ru="Оринокский союз", centres=[(-63.0, 7.5), (-66.5, 7.5)], strength=0.35, reach=380,
                       packages=["tropical"], urbanism=0.25, color="#9575cd", canon="Оринокский союз"),
    "Guiana coastal unions": C(ru="Прибрежные союзы Гвиан", centres=[(-56.0, 5.5)], strength=0.3, reach=300,
                               packages=["tropical"], urbanism=0.2, color="#b39ddb", canon="Прибрежные союзы Гвиан"),
    "Omagua": C(ru="Омагуа", centres=[(-69.0, -3.5), (-72.5, -4.0)], strength=0.45, reach=420, packages=["tropical"],
                urbanism=0.45, waterborne=1.0, color="#66bb6a", canon="Омагуа"),
    "Tapajos": C(ru="Тапажос", centres=[(-54.7, -2.43)], strength=0.45, reach=380, packages=["tropical"],
                 urbanism=0.45, waterborne=1.0, color="#9ccc65", canon="Тапажос"),
    "Marajoara": C(ru="Маражо", centres=[(-49.6, -1.0)], strength=0.4, reach=300, packages=["tropical"],
                   urbanism=0.45, waterborne=1.0, color="#c5e1a5", canon="Маражо"),
    "Tupinamba alliances": C(ru="Тупинамбские объединения", centres=[(-38.5, -8.0), (-42.0, -14.0), (-44.0, -22.0)],
                             strength=0.4, reach=520, packages=["tropical"], urbanism=0.2, color="#aed581", canon="Тупинамбские объединения"),
}

CANON_CAPITALS = [
    ("Velegrad (Mackinac)", -84.73, 45.78, "Slovene Tsardom"),
    ("Quebec", -71.21, 46.81, "Slovene Tsardom"),
    ("Tadoussac", -69.72, 48.14, "Slovene Tsardom"),
    ("Boston area (Algon)", -71.06, 42.36, "Slovene Tsardom"),
    ("Cahokia", -90.06, 38.66, "Mogilyane (Cahokia, vassal)"),
    ("Angel Mounds", -87.45, 37.94, "Angel Mounds (vassal)"),
    ("Spiro", -94.57, 35.31, "Caddo Principality"),
    ("Natchez (Emerald Mound)", -91.33, 31.64, "Natchez"),
    ("Moundville", -87.63, 33.0, "Moundville (Tuskaloosa)"),
    ("Etowah", -84.81, 34.13, "Etowah (Coosa)"),
    ("Lake Jackson (Apalachee)", -84.32, 30.53, "Apalachee"),
    ("Mound Key (Calusa)", -81.86, 26.42, "Calusa"),
    ("Tenochtitlan", -99.13, 19.43, "Aztec Empire (Mexica)"),
    ("Tula (Slovene factory)", -99.34, 20.06, "Aztec Empire (Mexica)"),
    ("Mayapan", -89.46, 20.63, "Mayapan (Maya)"),
    ("Chichen Itza (Slovene factory)", -88.57, 20.68, "Mayapan (Maya)"),
    ("Cusco", -71.97, -13.52, "Inca Empire"),
    ("Chan Chan", -79.07, -8.1, "Inca Empire"),
    ("Santarem (Tapajos)", -54.7, -2.43, "Tapajos"),
]
CANON_POLYGONS = "canon/slovene_1470_states.geojson"
SLOVENE_WEST_LIMIT = -97.0
