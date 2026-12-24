# tb3_gezgin_py — Haritada Beş Noktaya Gezinme (ROS 2 Humble & Nav2)

ROS 2 (`rclpy`, `nav2_simple_commander`, `geometry_msgs`) kullanılarak **TurtleBot3** robotunun, SLAM ile haritası çıkarılmış `turtlebot3_world` ortamında parametre dosyasından okunan **5 ayrı noktaya sırayla otonom gezinmesini** sağlayan ROS 2 Python paketidir.

## Özellikler

- **SLAM Haritası:** `turtlebot3_world` dünyasının kaydedilmiş harita dosyaları (`maps/map.pgm` ve `maps/map.yaml`) paket içerisinde yer alır.
- **Nav2 Simple Commander:** `BasicNavigator` ve `TaskResult` API'si ile başlangıç pozu (`setInitialPose`) ayarlanır, Nav2'nin aktif olması (`waitUntilNav2Active`) beklenir ve her hedefe `goToPose` ile sırayla gidilir.
- **YAML Parametre Dosyası:** Başlangıç konumu, 5 hedef noktanın `(x, y, yaw)` koordinatları, bekleme süresi ve zaman aşımı değerleri `config/noktalar.yaml` dosyasından okunur.
- **Launch Desteği:** `launch/gezgin.launch.py` ile parametre dosyası otomatik yüklenir; `params_file` ve `use_sim_time` argümanları komut satırından değiştirilebilir.
- **Bonus (Varış Sonucu Raporlama):** Her hedef noktaya varış sonucu (`BASARILI / SUCCEEDED`, `IPTAL EDILDI / CANCELED`, `BASARISIZ / FAILED`), kalan mesafe geri bildirimi, geçen süre ve görev sonunda 5 noktalık özet tablo ekrana yazdırılır.

## Paket Yapısı

```text
tb3_gezgin_py/
├── config/
│   └── noktalar.yaml                # 5 hedef nokta ve başlangıç pozu parametreleri
├── launch/
│   └── gezgin.launch.py             # Parametreli gezinme launch dosyası
├── maps/
│   ├── map.pgm                      # SLAM ile çıkarılmış harita görüntüsü
│   └── map.yaml                     # Harita meta verisi (resolution, origin, eşikler)
├── rviz/
│   └── tb3_gezgin.rviz              # Harita, costmap, LiDAR, rota ve işaretçi ayarları
├── tb3_gezgin_py/
│   ├── __init__.py
│   └── bes_nokta_gezgin.py          # nav2_simple_commander 5 nokta gezinme düğümü
├── resource/
│   └── tb3_gezgin_py
├── .gitignore
├── package.xml
├── setup.cfg
├── setup.py
├── harita_onizleme.png              # Kaydedilen map.pgm haritasının önizlemesi
├── rviz2_gezinme.png                # RViz2 5 nokta gezinme ekran görüntüsü
└── README.md
```

## Hedef Noktalar (`config/noktalar.yaml`)

Robot, `turtlebot3_world` varsayılan başlangıç konumu olan `(-2.00, -0.50, 0.00)` noktasından başlayarak altıgen arena içindeki 9 silindir engelin etrafından dolaşan 5 güvenli noktaya sırayla gider:

| Sıra | Nokta Adı | `x` (m) | `y` (m) | `yaw` (rad) |
| :---: | :--- | :---: | :---: | :---: |
| Başlangıç | AMCL Başlangıç Pozu | `-2.00` | `-0.50` | `0.00` |
| 1 | Nokta 1 (Güney-Batı Koridoru) | `-0.55` | `-1.65` | `0.00` |
| 2 | Nokta 2 (Güney-Doğu Meydanı) | `0.55` | `-0.55` | `1.57` |
| 3 | Nokta 3 (Doğu Uç Bölgesi) | `1.80` | `0.00` | `1.57` |
| 4 | Nokta 4 (Kuzey-Doğu Koridoru) | `0.55` | `1.65` | `3.14` |
| 5 | Nokta 5 (Kuzey-Batı Meydanı) | `-0.55` | `0.55` | `-1.57` |

---

## Adım Adım Çalıştırma Komutları

### 1. SLAM ile `turtlebot3_world` Haritasını Çıkarma ve Kaydetme

**Terminal 1 — Gazebo `turtlebot3_world` simülasyonu:**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2 — SLAM başlatma (Cartographer veya SLAM Toolbox):**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_cartographer cartographer.launch.py use_sim_time:=True
# Alternatif (slam_toolbox):
# ros2 launch slam_toolbox online_async_launch.py use_sim_time:=True
```

**Terminal 3 — Robotu klavye ile gezdirerek haritayı tamamlama:**
```bash
export TURTLEBOT3_MODEL=burger
ros2 run turtlebot3_teleop teleop_keyboard
```

**Terminal 4 — Haritayı `~/map` (`~/map.pgm` ve `~/map.yaml`) olarak kaydetme:**
```bash
ros2 run nav2_map_server map_saver_cli -f ~/map
```

### 2. Tüm Terminalleri Kapatma ve Haritayı Pakete Kopyalama

Harita kaydedildikten sonra SLAM ve Gazebo terminallerinin tamamı kapatılır (`Ctrl+C`), harita dosyaları paket dizinine kopyalanır:

```bash
cd ~/turtlebot3_ws/src/tb3_gezgin_py
cp ~/map.pgm ~/map.yaml maps/
```

### 3. Paketi Derleme

```bash
cd ~/turtlebot3_ws
colcon build --packages-select tb3_gezgin_py
source install/setup.bash
```

### 4. Kaydedilen Harita ile Nav2 ve 5 Nokta Gezinme Düğümünü Çalıştırma

**Terminal 1 — Gazebo `turtlebot3_world` simülasyonu:**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

**Terminal 2 — Kaydedilen harita ile Navigation2 ve RViz2:**
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_navigation2 navigation2.launch.py use_sim_time:=True map:=$HOME/map.yaml
```

**Terminal 3 — `tb3_gezgin_py` Beş Nokta Gezinme Düğümü (Launch ile — Önerilen):**
```bash
source ~/turtlebot3_ws/install/setup.bash
ros2 launch tb3_gezgin_py gezgin.launch.py
```

**Alternatif — Doğrudan `ros2 run` ile parametre dosyası vererek çalıştırma:**
```bash
source ~/turtlebot3_ws/install/setup.bash
ros2 run tb3_gezgin_py bes_nokta_gezgin \
  --ros-args --params-file ~/turtlebot3_ws/src/tb3_gezgin_py/config/noktalar.yaml
```

**Launch argümanlarını görüntüleme:**
```bash
ros2 launch tb3_gezgin_py gezgin.launch.py --show-args
```

---

## Örnek Terminal Çıktısı (Bonus: Her Noktaya Varış Sonucu)

```text
[INFO] [bes_nokta_gezgin]: ============================================================
[INFO] [bes_nokta_gezgin]: TurtleBot3 Bes Nokta Gezinme Dugumu Baslatildi
[INFO] [bes_nokta_gezgin]: Parametre dosyasindan 5 hedef nokta okundu:
[INFO] [bes_nokta_gezgin]:   1. Nokta 1 (Guney-Bati Koridoru) -> x=-0.55 m, y=-1.65 m, yaw=0.00 rad
[INFO] [bes_nokta_gezgin]:   2. Nokta 2 (Guney-Dogu Meydani)  -> x=0.55 m, y=-0.55 m, yaw=1.57 rad
[INFO] [bes_nokta_gezgin]:   3. Nokta 3 (Dogu Uc Bolgesi)     -> x=1.80 m, y=0.00 m, yaw=1.57 rad
[INFO] [bes_nokta_gezgin]:   4. Nokta 4 (Kuzey-Dogu Koridoru) -> x=0.55 m, y=1.65 m, yaw=3.14 rad
[INFO] [bes_nokta_gezgin]:   5. Nokta 5 (Kuzey-Bati Meydani)  -> x=-0.55 m, y=0.55 m, yaw=-1.57 rad
[INFO] [bes_nokta_gezgin]: ============================================================
[INFO] [bes_nokta_gezgin]: Baslangic pozu ayarlaniyor: x=-2.00, y=-0.50, yaw=0.00
[INFO] [bes_nokta_gezgin]: Nav2 aktif! Sirali gezinme gorevi basliyor.
[INFO] [bes_nokta_gezgin]: [SONUC] 1/5 - Nokta 1 (Guney-Bati Koridoru): BASARILI (SUCCEEDED) (Sure: 14.2 sn)
[INFO] [bes_nokta_gezgin]: [SONUC] 2/5 - Nokta 2 (Guney-Dogu Meydani): BASARILI (SUCCEEDED) (Sure: 11.8 sn)
[INFO] [bes_nokta_gezgin]: [SONUC] 3/5 - Nokta 3 (Dogu Uc Bolgesi): BASARILI (SUCCEEDED) (Sure: 10.6 sn)
[INFO] [bes_nokta_gezgin]: [SONUC] 4/5 - Nokta 4 (Kuzey-Dogu Koridoru): BASARILI (SUCCEEDED) (Sure: 16.4 sn)
[INFO] [bes_nokta_gezgin]: [SONUC] 5/5 - Nokta 5 (Kuzey-Bati Meydani): BASARILI (SUCCEEDED) (Sure: 12.9 sn)
[INFO] [bes_nokta_gezgin]: ============================================================
[INFO] [bes_nokta_gezgin]: GOREV OZETI (5 NOKTA GEZINME SONUCLARI)
[INFO] [bes_nokta_gezgin]: Toplam Basarili: 5/5 | Toplam Sure: 65.9 sn
[INFO] [bes_nokta_gezgin]: ============================================================
```

## Kaydedilen SLAM Haritası (`maps/map.pgm` & `maps/map.yaml`)

![TurtleBot3 World SLAM Haritası](harita_onizleme.png)

## RViz2 Ekran Görüntüsü

![RViz2 Haritada Beş Noktaya Gezinme](rviz2_gezinme.png)
