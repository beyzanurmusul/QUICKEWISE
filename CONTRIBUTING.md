# Ekip Git Kuralları

## Klasör sahipliği

| Kişi | Klasörler | Branch |
|---|---|---|
| Yasin | `src/scenario/`, `data/scenario/` | `data/scenario-dataset` |
| Buse | `src/sensor/`, `data/sensor/` | `data/sensor-dataset` |
| Beyza | `src/images/`, `data/images/` | `data/image-dataset` |

Başkasının klasöründe değişiklik yapılmaz; sorun varsa sahibine Issue açılır.
Ortak dosyalar (`README.md`, `CONTRIBUTING.md`, `docs/`, `.gitignore`) küçük ve ayrı PR ile değişir.

## Kurallar

1. `main` branch'ine doğrudan push yapılmaz.
2. Her iş kendi branch'inde yapılır; `main`'e yalnızca Pull Request ile girer.
3. Her PR'ı en az 1 ekip arkadaşı inceleyip onaylar.
4. `git push --force` kullanılmaz.
5. CSV dosyaları elle veya Excel ile düzenlenmez; üretici kod değiştirilip yeniden çalıştırılır.
6. Şifre, token ve büyük veri dosyaları commit edilmez.

## Günlük akış

```bash
git switch main
git pull
git switch -c data/sensor-dataset     # branch zaten varsa: git switch data/sensor-dataset
# ... çalış ...
git status                            # yalnızca kendi dosyaların görünmeli
git add src/sensor data/sensor        # "git add ." kullanma
git commit -m "feat(sensor): sentetik sensör verisi üreticisi"
git push -u origin data/sensor-dataset
```

Sonra GitHub'da **Compare & pull request** → reviewer seç → onay → **Squash and merge**.
Birleştirilen branch silinir; yeni iş için güncel `main`'den yeni branch açılır.

Çalışırken `main` güncellendiyse, kendi branch'inde: `git fetch origin` ve `git merge origin/main`.
