from datetime import date
from decimal import Decimal
from django.test import TestCase
from .forms import FinansalIslemForm
from .models import FinansalIslem
from .signals import add_months


class TekrarliIslemTests(TestCase):
    def test_add_months_ay_sonu_ve_artik_yil(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2026, 8, 31), 6), date(2027, 2, 28))
        self.assertEqual(add_months(date(2024, 2, 29), 12), date(2025, 2, 28))
        self.assertEqual(add_months(date(2026, 11, 15), 3), date(2027, 2, 15))

    def test_tek_seferlik_yeni_kayit_olusturmaz(self):
        islem = FinansalIslem.objects.create(
            baslik='Market',
            islem_tipi='GIDER',
            tutar=Decimal('250.00'),
            tarih=date(2026, 12, 7),
            durum='BEKLIYOR',
            tekrar_tipi='TEK',
        )
        islem.durum = 'TAMAMLANDI'
        islem.save()
        self.assertEqual(FinansalIslem.objects.count(), 1)

    def test_aylik_sabit_suresiz_tekrarlar(self):
        islem = FinansalIslem.objects.create(
            baslik='Kira',
            islem_tipi='GIDER',
            tutar=Decimal('15000.00'),
            tarih=date(2026, 12, 1),
            durum='BEKLIYOR',
            tekrar_tipi='AYLIK_SABIT',
        )
        islem.durum = 'TAMAMLANDI'
        islem.save()

        sonraki = FinansalIslem.objects.filter(durum='BEKLIYOR').get()
        self.assertEqual(sonraki.tarih, date(2027, 1, 1))
        self.assertEqual(sonraki.tutar, Decimal('15000.00'))
        self.assertIsNone(sonraki.toplam_taksit)
        self.assertIsNone(sonraki.mevcut_taksit)

    def test_aylik_sabit_taksit_bitince_durur(self):
        islem = FinansalIslem.objects.create(
            baslik='Telefon Taksiti',
            islem_tipi='GIDER',
            tutar=Decimal('1000.00'),
            tarih=date(2026, 12, 10),
            durum='BEKLIYOR',
            tekrar_tipi='AYLIK_SABIT',
            mevcut_taksit=1,
            toplam_taksit=2,
        )
        islem.durum = 'TAMAMLANDI'
        islem.save()

        ikinci = FinansalIslem.objects.filter(durum='BEKLIYOR').get()
        self.assertEqual(ikinci.mevcut_taksit, 2)
        self.assertEqual(ikinci.toplam_taksit, 2)
        self.assertEqual(ikinci.tarih, date(2027, 1, 10))

        # 2/2 tamamlanınca yeni kayıt oluşmamalı
        ikinci.durum = 'TAMAMLANDI'
        ikinci.save()
        self.assertEqual(FinansalIslem.objects.filter(durum='BEKLIYOR').count(), 0)

    def test_aylik_degisken_kredi_karti_suresiz_tekrarlar(self):
        islem = FinansalIslem.objects.create(
            baslik='Kredi Kartı Ödemesi',
            islem_tipi='GIDER',
            tutar=Decimal('8500.00'),
            tarih=date(2026, 12, 15),
            durum='BEKLIYOR',
            tekrar_tipi='AYLIK_DEGISKEN',
        )
        islem.durum = 'TAMAMLANDI'
        islem.save()

        sonraki = FinansalIslem.objects.filter(durum='BEKLIYOR').get()
        self.assertEqual(sonraki.tarih, date(2027, 1, 15))
        self.assertEqual(sonraki.tutar, Decimal('0.00'))
        self.assertEqual(sonraki.tekrar_tipi, 'AYLIK_DEGISKEN')

    def test_alti_aylik_ve_yillik_suresiz_tekrarlar(self):
        mtv = FinansalIslem.objects.create(
            baslik='MTV',
            islem_tipi='GIDER',
            tutar=Decimal('3200.00'),
            tarih=date(2026, 1, 31),
            durum='BEKLIYOR',
            tekrar_tipi='ALTI_AYLIK',
        )
        mtv.durum = 'TAMAMLANDI'
        mtv.save()
        sonraki_mtv = FinansalIslem.objects.filter(baslik='MTV', durum='BEKLIYOR').get()
        self.assertEqual(sonraki_mtv.tarih, date(2026, 7, 31))
        self.assertEqual(sonraki_mtv.tutar, Decimal('3200.00'))

        kasko = FinansalIslem.objects.create(
            baslik='Kasko',
            islem_tipi='GIDER',
            tutar=Decimal('18000.00'),
            tarih=date(2026, 12, 7),
            durum='BEKLIYOR',
            tekrar_tipi='YILLIK',
        )
        kasko.durum = 'TAMAMLANDI'
        kasko.save()
        sonraki_kasko = FinansalIslem.objects.filter(baslik='Kasko', durum='BEKLIYOR').get()
        self.assertEqual(sonraki_kasko.tarih, date(2027, 12, 7))
        self.assertEqual(sonraki_kasko.tutar, Decimal('18000.00'))

    def test_form_tek_seferlik_taksit_temizler_ve_degisken_bos_tutar_kabul_eder(self):
        form_tek = FinansalIslemForm(data={
            'baslik': 'Kahve',
            'islem_tipi': 'GIDER',
            'tutar': '120.00',
            'tarih': '2026-12-07',
            'durum': 'BEKLIYOR',
            'tekrar_tipi': 'TEK',
            'mevcut_taksit': '1',
            'toplam_taksit': '6',
        })
        self.assertTrue(form_tek.is_valid(), form_tek.errors)
        self.assertIsNone(form_tek.cleaned_data['mevcut_taksit'])
        self.assertIsNone(form_tek.cleaned_data['toplam_taksit'])

        form_kk = FinansalIslemForm(data={
            'baslik': 'Garanti Kredi Kartı',
            'islem_tipi': 'GIDER',
            'tutar': '',
            'tarih': '2026-12-20',
            'durum': 'BEKLIYOR',
            'tekrar_tipi': 'AYLIK_DEGISKEN',
        })
        self.assertTrue(form_kk.is_valid(), form_kk.errors)
        self.assertEqual(form_kk.cleaned_data['tutar'], Decimal('0.00'))

        form_hatali_taksit = FinansalIslemForm(data={
            'baslik': 'Kredi',
            'islem_tipi': 'GIDER',
            'tutar': '5000.00',
            'tarih': '20/12/2026',
            'durum': 'BEKLIYOR',
            'tekrar_tipi': 'AYLIK_SABIT',
            'mevcut_taksit': '5',
            'toplam_taksit': '3',
        })
        self.assertFalse(form_hatali_taksit.is_valid())

    def test_turkce_tarih_girisi_ve_duzenleme_formu(self):
        form = FinansalIslemForm(data={
            'baslik': 'Elektrik Faturası',
            'islem_tipi': 'GIDER',
            'tutar': '450.50',
            'tarih': '07/12/2026',
            'durum': 'BEKLIYOR',
            'tekrar_tipi': 'TEK',
        })
        self.assertTrue(form.is_valid(), form.errors)
        islem = form.save()
        self.assertEqual(islem.tarih, date(2026, 12, 7))

        # Düzenleme formunda GG/AA/YYYY ve geçerli number input formatı görünmeli
        duzenle_form = FinansalIslemForm(instance=islem)
        self.assertIn('value="07/12/2026"', str(duzenle_form['tarih']))
        self.assertIn('value="450.50"', str(duzenle_form['tutar']))

        # Geçersiz tarihte Türkçe hata mesajı dönmeli
        hatali_form = FinansalIslemForm(data={
            'baslik': 'Test',
            'islem_tipi': 'GIDER',
            'tutar': '100',
            'tarih': '31/02/2026',
            'durum': 'BEKLIYOR',
            'tekrar_tipi': 'TEK',
        })
        self.assertFalse(hatali_form.is_valid())
        self.assertIn('GG/AA/YYYY', hatali_form.errors['tarih'][0])

    def test_dashboard_ozel_tarih_filtresi_gg_aa_yyyy(self):
        FinansalIslem.objects.create(
            baslik='Aralık Faturası',
            islem_tipi='GIDER',
            tutar=Decimal('300.00'),
            tarih=date(2026, 12, 15),
            durum='BEKLIYOR',
            tekrar_tipi='TEK',
        )
        response = self.client.get('/', {
            'filter': 'custom',
            'start_date': '01/12/2026',
            'end_date': '31/12/2026',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['start_date'], '01/12/2026')
        self.assertEqual(response.context['end_date'], '31/12/2026')
        self.assertEqual(len(response.context['bekleyenler']), 1)

