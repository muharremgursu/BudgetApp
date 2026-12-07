import datetime
import calendar
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import FinansalIslem

TEKRAR_AY_ARALIKLARI = {
    'AYLIK_SABIT': 1,
    'AYLIK_DEGISKEN': 1,
    'UC_AYLIK': 3,
    'ALTI_AYLIK': 6,
    'YILLIK': 12,
}


def add_months(dt, months):
    # Verilen tarihe belirtilen ay sayısını ekler (31 çeken aylardaki taşmaları önler)
    total_months = (dt.month - 1) + months
    year = dt.year + total_months // 12
    month = (total_months % 12) + 1
    max_day = calendar.monthrange(year, month)[1]
    day = min(dt.day, max_day)
    return datetime.date(year, month, day)


def get_next_month_date(dt):
    return add_months(dt, 1)


@receiver(pre_save, sender=FinansalIslem)
def track_durum_change(sender, instance, **kwargs):
    # İşlem kaydedilmeden önce eski durumunu hafızaya al
    if instance.pk:
        previous = FinansalIslem.objects.get(pk=instance.pk)
        instance._previous_durum = previous.durum
    else:
        instance._previous_durum = None


@receiver(post_save, sender=FinansalIslem)
def create_recurring_transaction(sender, instance, created, **kwargs):
    # Durum sadece 'BEKLIYOR'dan 'TAMAMLANDI'ya geçtiğinde tetikle
    durum_changed_to_tamamlandi = (
        not created
        and getattr(instance, '_previous_durum', None) != 'TAMAMLANDI'
        and instance.durum == 'TAMAMLANDI'
    )

    if not durum_changed_to_tamamlandi:
        return

    ay_araligi = TEKRAR_AY_ARALIKLARI.get(instance.tekrar_tipi)
    if not ay_araligi:
        return

    next_tarih = add_months(instance.tarih, ay_araligi)
    # Değişken tutarlı (fatura / kredi kartı vb.) ödemelerde sonraki ay 0 TL olarak açılır
    yeni_tutar = 0 if instance.tekrar_tipi == 'AYLIK_DEGISKEN' else instance.tutar

    if instance.toplam_taksit:
        # Taksit/taahhüt limiti girilmişse, son taksite ulaşana kadar yeni kayıt oluştur
        mevcut = instance.mevcut_taksit or 1
        if mevcut < instance.toplam_taksit:
            FinansalIslem.objects.create(
                baslik=instance.baslik,
                islem_tipi=instance.islem_tipi,
                kategori=instance.kategori,
                tutar=yeni_tutar,
                tarih=next_tarih,
                durum='BEKLIYOR',
                tekrar_tipi=instance.tekrar_tipi,
                toplam_taksit=instance.toplam_taksit,
                mevcut_taksit=mevcut + 1,
            )
    else:
        # Toplam taksit boşsa belirsiz süre (süresiz) boyunca her dönem otomatik yenilenir
        FinansalIslem.objects.create(
            baslik=instance.baslik,
            islem_tipi=instance.islem_tipi,
            kategori=instance.kategori,
            tutar=yeni_tutar,
            tarih=next_tarih,
            durum='BEKLIYOR',
            tekrar_tipi=instance.tekrar_tipi,
        )
