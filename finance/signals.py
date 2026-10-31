import datetime
import calendar
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import FinansalIslem

def get_next_month_date(dt):
    # Bir sonraki ayın aynı gününü hesaplar (31 çeken aylardaki hataları önler)
    month = dt.month
    year = dt.year
    day = dt.day
    
    if month == 12:
        month = 1
        year += 1
    else:
        month += 1
        
    max_day = calendar.monthrange(year, month)[1]
    day = min(day, max_day)
    return datetime.date(year, month, day)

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

    if durum_changed_to_tamamlandi:
        next_tarih = get_next_month_date(instance.tarih)

        if instance.tekrar_tipi == 'AYLIK_DEGISKEN':
            # Su faturası gibi tutarı değişenler için yeni ay kaydı (tutar sıfır)
            FinansalIslem.objects.create(
                baslik=instance.baslik,
                islem_tipi=instance.islem_tipi,
                kategori=instance.kategori,
                tutar=0, 
                tarih=next_tarih,
                durum='BEKLIYOR',
                tekrar_tipi='AYLIK_DEGISKEN'
            )
            
        elif instance.tekrar_tipi == 'AYLIK_SABIT':
            # Telefon faturası gibi taahhütlü ödemeler (taksit limiti dolana kadar)
            if instance.toplam_taksit and instance.mevcut_taksit and instance.mevcut_taksit < instance.toplam_taksit:
                FinansalIslem.objects.create(
                    baslik=instance.baslik,
                    islem_tipi=instance.islem_tipi,
                    kategori=instance.kategori,
                    tutar=instance.tutar, # Aynı sabit tutarı kopyala
                    tarih=next_tarih,
                    durum='BEKLIYOR',
                    tekrar_tipi='AYLIK_SABIT',
                    toplam_taksit=instance.toplam_taksit,
                    mevcut_taksit=instance.mevcut_taksit + 1
                )