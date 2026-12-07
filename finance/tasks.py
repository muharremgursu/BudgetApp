from celery import shared_task
from django.utils import timezone
from .models import FinansalIslem

@shared_task
def gunluk_fatura_kontrolu():
    bugun = timezone.now().date()
    # Vadesi bugün olan ve henüz ödenmemiş işlemleri bul
    bekleyenler = FinansalIslem.objects.filter(durum='BEKLIYOR', tarih=bugun)

    if bekleyenler.exists():
        mesaj = f"🔔 DİKKAT: Bugün son ödeme tarihi olan {bekleyenler.count()} işleminiz var!\n"
        for islem in bekleyenler:
            mesaj += f" - {islem.baslik}: {islem.tutar} TL\n"
        
        # Şimdilik terminale yazdırıyoruz. İleride buraya E-posta veya Telegram API eklenebilir.
        print(mesaj)
        return mesaj
    return "Bugün vadesi gelen işlem yok."
