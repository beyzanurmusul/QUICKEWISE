# Veri Sözleşmesi

Üç veri seti yalnızca `building_id` (B001–B030) üzerinden birleşir.
Bu dosyadaki bir sütun adı veya ID değişecekse üç kişi de PR üzerinde onaylamalıdır.

Tüm senaryo ve sensör verileri **sentetiktir**. Koordinatlar, isimler ve adresler kurgusaldır; gerçek bir yerle benzerlik bu yeri temsil etmez.

Kod ve veri birleştirme **ID'leri** kullanır; adlar yalnızca arayüzde gösterim içindir.
Bir yol birden fazla parçadan (edge_id) oluşabildiği için `road_name` tekrar eder.
Adlar `src/scenario/names.py` dosyasından değiştirilir.

## Senaryo veri seti (`data/scenario/`) – Yasin

| Dosya | Sütunlar | Not |
|---|---|---|
| neighborhoods.csv | neighborhood_id, neighborhood_name | N1–N3 için görünen adlar |
| buildings.csv | building_id, neighborhood, node_id, has_sensor, building_name, street, door_no | 30 bina, N1–N3 (10'ar), has_sensor: 1/0 (20/10) |
| occupancy.csv | building_id, units, people_per_unit, time_factor | Tahmini kişi = round(units × people_per_unit × time_factor). Doğrulanmış kişi sayısı değildir |
| nodes.csv | node_id, node_type, neighborhood, x_km, y_km, node_name | CENTER / JUNCTION / BUILDING; harita çizimi için |
| roads.csv | edge_id, from_node, to_node, travel_min, road_type, road_name | Yollar **çift yönlü**; başlangıçta hepsi açık |
| teams.csv | team_id, team_name, center_id, node_id, state | 1 merkez (C01), 5 ekip |
| events.csv | event_id, time_min, observed_min, event_type, target_id | Aşağıya bakın |

`event_type`: `PHOTO_REPORT`, `SENSOR_REPORT` (target: building_id);
`ROAD_CLOSURE`, `ROAD_REOPEN` (target: edge_id).

- `observed_min`: ölçümün/olayın gerçekleştiği dakika (deprem = 0).
- `time_min`: bilginin sisteme ulaştığı dakika. Simülasyon veriyi bundan önce **kullanamaz**.
- Aynı dakikadaki olayların tümü uygulandıktan sonra karar verilmelidir.

Test senaryosu: 40–55. dakikalar arasında N3'e ulaşılamaz.

Varsayımlar: ortalama hız 20 km/sa (yol başına 1.0–1.3 gecikme katsayısı),
daire sayısı 6–40, daire başı kişi 2.2–4.0, gece depremi için time_factor 0.85.

## Sensör veri seti (`data/sensor/sensor_data.csv`) – Buse (öneri, Buse onaylayacak)

| Sütun | Açıklama |
|---|---|
| building_id | buildings.csv ile aynı |
| window | REFERENCE (deprem öncesi) / POST_EVENT |
| window_id | Pencere numarası; bina başına birden fazla REFERENCE penceresi |
| time_s | Pencere başından itibaren saniye; örnekleme hızı sabit ve belgelenmiş |
| ax, ay | İvme, m/s². Eksik değer boş bırakılır (0 yazılmaz) |

- `has_sensor=1` olan 20 bina için veri üretilir. Sensörsüz 10 bina için satır üretilmez;
  sistem bu binaları `UNKNOWN` sayar (`NO_ANOMALY` değil).
- Eksik ve geçersiz veri örnekleri sensörlü binaların bir kısmında bulunmalıdır.
- Hangi binaya anormallik/hata eklendiği ayrı bir `sensor_labels.csv` dosyasında tutulur.
  Tespit algoritması bu dosyayı okumaz; yalnızca değerlendirmede kullanılır.
- Veri sabit seed ile tekrar üretilebilir olmalıdır.

## Görüntü veri seti (`data/images/`) – Beyza (öneri, Beyza onaylayacak)

`image_manifest.csv`: building_id, photo_path, source, license, original_label

Tezdeki `photo_path` alanı bilerek `buildings.csv` yerine bu dosyada tutulur;
böylece iki kişi aynı dosyayı değiştirmez. İki dosya building_id ile birleştirilir.
Büyük/ham görüntü setleri Git'e yüklenmez; indirme kaynağı ve lisansı belgelenir.
