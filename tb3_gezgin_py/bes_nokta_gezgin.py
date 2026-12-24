#!/usr/bin/env python3
"""TurtleBot3 Nav2 ile haritada parametre dosyasindan okunan 5 noktaya gezinme dugumu."""

import math
import time

from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
import rclpy
from rclpy.duration import Duration
from rclpy.node import Node


def poz_olustur(navigator: BasicNavigator, x: float, y: float, yaw: float) -> PoseStamped:
    """Verilen (x, y, yaw) koordinatlarindan map cercevesinde PoseStamped olusturur."""
    poz = PoseStamped()
    poz.header.frame_id = 'map'
    poz.header.stamp = navigator.get_clock().now().to_msg()
    poz.pose.position.x = float(x)
    poz.pose.position.y = float(y)
    poz.pose.position.z = 0.0
    poz.pose.orientation.x = 0.0
    poz.pose.orientation.y = 0.0
    poz.pose.orientation.z = math.sin(float(yaw) / 2.0)
    poz.pose.orientation.w = math.cos(float(yaw) / 2.0)
    return poz


class ParametreOkuyucu(Node):
    """Hedef noktalari ve gezinme ayarlarini ROS 2 parametre dosyasindan okuyan dugum."""

    def __init__(self):
        super().__init__('bes_nokta_gezgin')

        self.declare_parameter('baslangic_pozu_ayarla', True)
        self.declare_parameter('baslangic_x', -2.0)
        self.declare_parameter('baslangic_y', -0.5)
        self.declare_parameter('baslangic_yaw', 0.0)

        self.declare_parameter(
            'nokta_isimleri',
            [
                'Nokta 1 (Guney-Bati Koridoru)',
                'Nokta 2 (Guney-Dogu Meydani)',
                'Nokta 3 (Dogu Uc Bolgesi)',
                'Nokta 4 (Kuzey-Dogu Koridoru)',
                'Nokta 5 (Kuzey-Bati Meydani)',
            ],
        )
        self.declare_parameter('noktalar_x', [-0.55, 0.55, 1.80, 0.55, -0.55])
        self.declare_parameter('noktalar_y', [-1.65, -0.55, 0.00, 1.65, 0.55])
        self.declare_parameter('noktalar_yaw', [0.0, 1.57, 1.57, 3.14, -1.57])
        self.declare_parameter('nokta_bekleme_sn', 1.0)
        self.declare_parameter('zaman_asimi_sn', 120.0)

    def ayarlari_al(self) -> dict:
        """Okunan parametreleri dogrulayarak sozluk olarak dondurur."""
        isimler = list(self.get_parameter('nokta_isimleri').value)
        xs = list(self.get_parameter('noktalar_x').value)
        ys = list(self.get_parameter('noktalar_y').value)
        yaws = list(self.get_parameter('noktalar_yaw').value)

        if not (len(xs) == len(ys) == len(yaws)):
            raise ValueError(
                'noktalar_x, noktalar_y ve noktalar_yaw listeleri ayni uzunlukta olmalidir!'
            )
        if len(xs) < 5:
            raise ValueError(
                f'En az 5 hedef nokta tanimlanmalidir (bulunan: {len(xs)}).'
            )

        while len(isimler) < len(xs):
            isimler.append(f'Nokta {len(isimler) + 1}')

        noktalar = [
            {
                'isim': isimler[i],
                'x': float(xs[i]),
                'y': float(ys[i]),
                'yaw': float(yaws[i]),
            }
            for i in range(len(xs))
        ]

        return {
            'baslangic_pozu_ayarla': bool(self.get_parameter('baslangic_pozu_ayarla').value),
            'baslangic_x': float(self.get_parameter('baslangic_x').value),
            'baslangic_y': float(self.get_parameter('baslangic_y').value),
            'baslangic_yaw': float(self.get_parameter('baslangic_yaw').value),
            'noktalar': noktalar,
            'nokta_bekleme_sn': float(self.get_parameter('nokta_bekleme_sn').value),
            'zaman_asimi_sn': float(self.get_parameter('zaman_asimi_sn').value),
        }


def sonuc_metni(sonuc: TaskResult) -> str:
    """Nav2 TaskResult degerini okunakli Turkce metne cevirir."""
    if sonuc == TaskResult.SUCCEEDED:
        return 'BASARILI (SUCCEEDED)'
    if sonuc == TaskResult.CANCELED:
        return 'IPTAL EDILDI (CANCELED)'
    if sonuc == TaskResult.FAILED:
        return 'BASARISIZ (FAILED)'
    return f'BILINMEYEN ({sonuc})'


def main(args=None):
    rclpy.init(args=args)

    param_dugumu = ParametreOkuyucu()
    logger = param_dugumu.get_logger()

    try:
        ayarlar = param_dugumu.ayarlari_al()
    except ValueError as hata:
        logger.error(f'Parametre hatasi: {hata}')
        param_dugumu.destroy_node()
        rclpy.shutdown()
        return

    noktalar = ayarlar['noktalar']
    logger.info('=' * 60)
    logger.info('TurtleBot3 Bes Nokta Gezinme Dugumu Baslatildi')
    logger.info(f'Parametre dosyasindan {len(noktalar)} hedef nokta okundu:')
    for idx, n in enumerate(noktalar, start=1):
        logger.info(
            f"  {idx}. {n['isim']} -> x={n['x']:.2f} m, y={n['y']:.2f} m, yaw={n['yaw']:.2f} rad"
        )
    logger.info('=' * 60)

    navigator = BasicNavigator()

    try:
        if ayarlar['baslangic_pozu_ayarla']:
            baslangic_pozu = poz_olustur(
                navigator,
                ayarlar['baslangic_x'],
                ayarlar['baslangic_y'],
                ayarlar['baslangic_yaw'],
            )
            logger.info(
                f"Baslangic pozu ayarlaniyor: "
                f"x={ayarlar['baslangic_x']:.2f}, y={ayarlar['baslangic_y']:.2f}, "
                f"yaw={ayarlar['baslangic_yaw']:.2f}"
            )
            navigator.setInitialPose(baslangic_pozu)

        logger.info('Nav2 sisteminin aktif olmasi bekleniyor...')
        navigator.waitUntilNav2Active()
        logger.info('Nav2 aktif! Sirali gezinme gorevi basliyor.')

        sonuc_raporu = []
        zaman_asimi = ayarlar['zaman_asimi_sn']
        bekleme_sn = ayarlar['nokta_bekleme_sn']

        for idx, nokta in enumerate(noktalar, start=1):
            logger.info('-' * 60)
            logger.info(
                f"[{idx}/{len(noktalar)}] Hedefe gidiliyor: {nokta['isim']} "
                f"(x={nokta['x']:.2f}, y={nokta['y']:.2f}, yaw={nokta['yaw']:.2f})"
            )

            hedef_pozu = poz_olustur(navigator, nokta['x'], nokta['y'], nokta['yaw'])
            baslangic_zamani = time.monotonic()
            son_bilgi_zamani = baslangic_zamani
            zaman_asimi_oldu = False

            navigator.goToPose(hedef_pozu)

            while not navigator.isTaskComplete():
                geri_bildirim = navigator.getFeedback()
                simdi = time.monotonic()

                if geri_bildirim and (simdi - son_bilgi_zamani) >= 2.0:
                    kalan_mesafe = getattr(geri_bildirim, 'distance_remaining', None)
                    nav_suresi = getattr(geri_bildirim, 'navigation_time', None)
                    if kalan_mesafe is not None:
                        logger.info(
                            f"  [{idx}/{len(noktalar)}] Kalan mesafe: {kalan_mesafe:.2f} m"
                        )
                    if nav_suresi is not None and Duration.from_msg(nav_suresi) > Duration(
                        seconds=zaman_asimi
                    ):
                        logger.warn(
                            f"  [{idx}/{len(noktalar)}] Zaman asimi ({zaman_asimi:.0f} sn) asildi, gorev iptal ediliyor!"
                        )
                        navigator.cancelTask()
                        zaman_asimi_oldu = True
                    son_bilgi_zamani = simdi

                if (simdi - baslangic_zamani) > zaman_asimi and not zaman_asimi_oldu:
                    logger.warn(
                        f"  [{idx}/{len(noktalar)}] Duvar saati zaman asimi ({zaman_asimi:.0f} sn), gorev iptal ediliyor!"
                    )
                    navigator.cancelTask()
                    zaman_asimi_oldu = True

            gecen_sure = time.monotonic() - baslangic_zamani
            sonuc = navigator.getResult()
            durum_yazi = sonuc_metni(sonuc)

            # Bonus: Her noktaya varis sonucunu ekrana yazdirma
            if sonuc == TaskResult.SUCCEEDED:
                logger.info(
                    f"[SONUC] {idx}/{len(noktalar)} - {nokta['isim']}: {durum_yazi} "
                    f"(Sure: {gecen_sure:.1f} sn)"
                )
            elif sonuc == TaskResult.CANCELED:
                logger.warn(
                    f"[SONUC] {idx}/{len(noktalar)} - {nokta['isim']}: {durum_yazi} "
                    f"(Sure: {gecen_sure:.1f} sn)"
                )
            else:
                logger.error(
                    f"[SONUC] {idx}/{len(noktalar)} - {nokta['isim']}: {durum_yazi} "
                    f"(Sure: {gecen_sure:.1f} sn)"
                )

            sonuc_raporu.append((idx, nokta['isim'], durum_yazi, gecen_sure, sonuc))

            if idx < len(noktalar) and bekleme_sn > 0.0:
                time.sleep(bekleme_sn)

        # Genel ozet raporu
        basarili_sayisi = sum(1 for item in sonuc_raporu if item[4] == TaskResult.SUCCEEDED)
        toplam_sure = sum(item[3] for item in sonuc_raporu)

        logger.info('=' * 60)
        logger.info('GOREV OZETI (5 NOKTA GEZINME SONUCLARI)')
        logger.info('=' * 60)
        for idx, isim, durum, sure, _ in sonuc_raporu:
            logger.info(f'  {idx}. {isim:<34} | {durum:<24} | {sure:5.1f} sn')
        logger.info('-' * 60)
        logger.info(
            f'Toplam Basarili: {basarili_sayisi}/{len(noktalar)} | Toplam Sure: {toplam_sure:.1f} sn'
        )
        logger.info('=' * 60)

    except KeyboardInterrupt:
        logger.warn('Kullanici tarafindan durduruldu (Ctrl+C). Aktif gorev iptal ediliyor...')
        navigator.cancelTask()
    finally:
        navigator.destroy_node()
        param_dugumu.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
