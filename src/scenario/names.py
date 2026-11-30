"""Senaryodaki gorunen adlar. Tamami kurgusal senaryo icindir."""

NEIGHBORHOOD_NAMES = {"N1": "Çınar Mahallesi", "N2": "Papatya Mahallesi",
                      "N3": "Yıldız Mahallesi"}

# Her mahalle: 2 yatay yol (J1-J2-J3 ve J4-J5-J6), 3 dikey yol (J1-J4, J2-J5, J3-J6)
STREETS = {
    "N1": (["Atatürk Caddesi", "Lale Sokak"],
           ["Menekşe Sokak", "Zeytinlik Caddesi", "Kardelen Sokak"]),
    "N2": (["Cumhuriyet Caddesi", "Akasya Sokak"],
           ["Gül Sokak", "İnönü Caddesi", "Manolya Sokak"]),
    "N3": (["Barış Caddesi", "Ihlamur Sokak"],
           ["Defne Sokak", "Fatih Caddesi", "Erguvan Sokak"]),
}

# Sira generate_scenario.MAIN_LINKS ile aynidir
MAIN_ROAD_NAMES = ["Çınar Bulvarı", "Papatya Bulvarı", "Yıldız Bulvarı",
                   "Dostluk Caddesi", "Köprübaşı Caddesi"]

CENTER_NAME = "Afet Koordinasyon Merkezi"

BUILDING_NAMES = [
    "Güneş", "Umut", "Huzur", "Yeşilvadi", "Bahar", "Doğa", "Pınar", "Kardeşler",
    "Mutlu", "Safir", "İnci", "Mercan", "Yonca", "Sevgi", "Güven", "Park",
    "Deniz", "Toprak", "Meltem", "Nilüfer", "Zümrüt", "Kristal", "Başak", "Elif",
    "Vadi", "Ufuk", "Şafak", "Selvi", "Karanfil", "Yasemin",
]

TEAM_NAMES = [f"Arama Kurtarma Ekibi {i}" for i in range(1, 6)]
