from django.db import models

class Kategori(models.Model):
    isim = models.CharField(max_length=100)
    
    class Meta:
        verbose_name = 'Kategori'
        verbose_name_plural = 'Kategoriler'

    def __str__(self):
        return self.isim

class FinansalIslem(models.Model):
    ISLEM_TIPLERI = [
        ('GELIR', 'Gelir'),
        ('GIDER', 'Gider'),
    ]
    
    TEKRAR_TIPLERI = [
        ('TEK', 'Tek Seferlik'),
        ('AYLIK_SABIT', 'Aylık (Sabit Tutar)'),
        ('AYLIK_DEGISKEN', 'Aylık (Değişken - Fatura / Kredi Kartı)'),
        ('UC_AYLIK', '3 Ayda Bir'),
        ('ALTI_AYLIK', '6 Ayda Bir'),
        ('YILLIK', 'Yıllık'),
    ]

    DURUM_SECENEKLERI = [
        ('BEKLIYOR', 'Bekliyor / Planlandı'),
        ('TAMAMLANDI', 'Tamamlandı / Ödendi'),
    ]

    baslik = models.CharField(max_length=200, help_text="Örn: Su Faturası, Mutlu'ya EFT, Maaş")
    islem_tipi = models.CharField(max_length=10, choices=ISLEM_TIPLERI, default='GIDER')
    kategori = models.ForeignKey(Kategori, on_delete=models.SET_NULL, null=True, blank=True)
    
    tutar = models.DecimalField(max_digits=10, decimal_places=2, help_text="Tahmini veya kesinleşmiş tutar")
    tarih = models.DateField(help_text="İşlem Tarihi veya Son Ödeme Tarihi")
    
    durum = models.CharField(max_length=15, choices=DURUM_SECENEKLERI, default='BEKLIYOR')
    tekrar_tipi = models.CharField(max_length=20, choices=TEKRAR_TIPLERI, default='TEK')
    
    toplam_taksit = models.PositiveIntegerField(null=True, blank=True, help_text="Toplam taahhüt ayı (Örn: 12)")
    mevcut_taksit = models.PositiveIntegerField(null=True, blank=True, help_text="Şu anki ay (Örn: 3)")

    olusturulma_tarihi = models.DateTimeField(auto_now_add=True)
    guncellenme_tarihi = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['tarih']
        verbose_name = 'Finansal İşlem'
        verbose_name_plural = 'Finansal İşlemler'

    def __str__(self):
        return f"{self.baslik} - {self.tutar} TL ({self.get_durum_display()})"