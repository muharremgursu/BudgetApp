from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum
from datetime import date, timedelta, datetime
from .models import FinansalIslem
from django.db.models import Sum, Q
from .models import FinansalIslem, Kategori
from .forms import FinansalIslemForm, KategoriForm
from django.http import JsonResponse, HttpResponse
import csv



def tarih_ayristir(tarih_str):
    if not tarih_str:
        return None
    for fmt in ('%d/%m/%Y', '%d.%m.%Y', '%d-%m-%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(tarih_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


def dashboard(request):
    bugun = date.today()
    
    # URL'den filtre değerlerini al
    filter_type = request.GET.get('filter', '30days')
    transaction_type = request.GET.get('type', 'all') # YENİ: İşlem tipi filtresi
    start_date = bugun
    
    if filter_type == 'today':
        end_date = bugun
    elif filter_type == '3days':
        end_date = bugun + timedelta(days=3)
    elif filter_type == '7days':
        end_date = bugun + timedelta(days=7)
    elif filter_type == '10days':
        end_date = bugun + timedelta(days=10)
    elif filter_type == 'custom':
        custom_start = request.GET.get('start_date')
        custom_end = request.GET.get('end_date')
        parsed_start = tarih_ayristir(custom_start)
        parsed_end = tarih_ayristir(custom_end)
        if parsed_start and parsed_end:
            start_date = parsed_start
            end_date = parsed_end
        else:
            end_date = bugun + timedelta(days=30)
    else:
        end_date = bugun + timedelta(days=30)
        filter_type = '30days'

    # Temel tarih sorgusu
    bekleyenler = FinansalIslem.objects.filter(
        durum='BEKLIYOR', 
        tarih__range=[start_date, end_date]
    )

    # YENİ: Gelir/Gider durumuna göre ek filtreleme yap
    if transaction_type == 'gelir':
        bekleyenler = bekleyenler.filter(islem_tipi='GELIR')
    elif transaction_type == 'gider':
        bekleyenler = bekleyenler.filter(islem_tipi='GIDER')

    bekleyenler = bekleyenler.order_by('tarih')

    # YENİ: Gelir/Gider durumuna göre ek filtreleme yap
    if transaction_type == 'gelir':
        bekleyenler = bekleyenler.filter(islem_tipi='GELIR')
    elif transaction_type == 'gider':
        bekleyenler = bekleyenler.filter(islem_tipi='GIDER')

    bekleyenler = bekleyenler.order_by('tarih')

    # DÜZELTME: Liste toplamını hesaplarken giderleri eksi olarak değerlendir
    liste_gelir = bekleyenler.filter(islem_tipi='GELIR').aggregate(Sum('tutar'))['tutar__sum'] or 0
    liste_gider = bekleyenler.filter(islem_tipi='GIDER').aggregate(Sum('tutar'))['tutar__sum'] or 0
    gosterilen_toplam = liste_gelir - liste_gider    

    # Geçmiş ve özet hesaplamaları aynen kalıyor
    gecmis = FinansalIslem.objects.filter(durum='TAMAMLANDI').order_by('-guncellenme_tarihi')[:10]
    bu_ay_islemler = FinansalIslem.objects.filter(tarih__month=bugun.month, tarih__year=bugun.year, durum='TAMAMLANDI')
    
    toplam_gelir = bu_ay_islemler.filter(islem_tipi='GELIR').aggregate(Sum('tutar'))['tutar__sum'] or 0
    toplam_gider = bu_ay_islemler.filter(islem_tipi='GIDER').aggregate(Sum('tutar'))['tutar__sum'] or 0
    bekleyen_gider = bekleyenler.filter(islem_tipi='GIDER').aggregate(Sum('tutar'))['tutar__sum'] or 0
    net_durum = toplam_gelir - toplam_gider

    context = {
        'bekleyenler': bekleyenler,
        'gecmis': gecmis,
        'toplam_gelir': toplam_gelir,
        'toplam_gider': toplam_gider,
        'bekleyen_gider': bekleyen_gider,
        'net_durum': net_durum,
        
        # Filtre durumlarını şablona gönder
        'current_filter': filter_type, 
        'current_type': transaction_type, # YENİ
        'start_date': start_date.strftime('%d/%m/%Y'),
        'end_date': end_date.strftime('%d/%m/%Y'),

        'gosterilen_toplam': gosterilen_toplam,
    }
    return render(request, 'finance/dashboard.html', context)

def islem_tamamla(request, islem_id):
    islem = get_object_or_404(FinansalIslem, id=islem_id)
    if request.method == 'POST':
        # Eğer değişken tutarlı bir faturaysa formdan gelen net tutarı al
        yeni_tutar = request.POST.get('net_tutar')
        if yeni_tutar:
            islem.tutar = float(yeni_tutar)
            
        islem.durum = 'TAMAMLANDI'
        islem.save() # signals.py burada devreye girip bir sonraki ayın faturasını oluşturacak
        
    return redirect('dashboard')


def raporlar(request):
    # Sadece 'Tamamlanmış' ve 'Gider' olan işlemleri kategorilerine göre topla
    kategori_raporu = Kategori.objects.annotate(
        toplam_gider=Sum(
            'finansalislem__tutar', 
            filter=Q(finansalislem__islem_tipi='GIDER', finansalislem__durum='TAMAMLANDI')
        )
    ).exclude(toplam_gider__isnull=True).order_by('-toplam_gider')
    
    # En çok harcama yapılan kategorinin tutarı (Progress bar hesaplaması için)
    en_yuksek_harcama = kategori_raporu.first().toplam_gider if kategori_raporu.exists() else 0

    context = {
        'kategori_raporu': kategori_raporu,
        'en_yuksek_harcama': en_yuksek_harcama,
    }
    return render(request, 'finance/raporlar.html', context)

def yeni_ekle(request):
    if request.method == 'POST':
        form = FinansalIslemForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('dashboard')
    else:
        form = FinansalIslemForm()
    
    return render(request, 'finance/yeni_ekle.html', {'form': form})

def profil(request):
    return render(request, 'finance/profil.html')


def kategori_yonet(request):
    kategoriler = Kategori.objects.all().order_by('isim')
    
    if request.method == 'POST':
        form = KategoriForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('kategori_yonet')
    else:
        form = KategoriForm()
        
    return render(request, 'finance/kategori_yonet.html', {'kategoriler': kategoriler, 'form': form})

def kategori_sil(request, kategori_id):
    kategori = get_object_or_404(Kategori, id=kategori_id)
    kategori.delete()
    return redirect('kategori_yonet')


def islem_duzenle(request, islem_id):
    islem = get_object_or_404(FinansalIslem, id=islem_id)
    
    if request.method == 'POST':
        form = FinansalIslemForm(request.POST, instance=islem)
        if form.is_valid():
            form.save()
            return redirect('dashboard')
    else:
        form = FinansalIslemForm(instance=islem)
        
    return render(request, 'finance/islem_duzenle.html', {'form': form, 'islem': islem})

def islem_sil(request, islem_id):
    islem = get_object_or_404(FinansalIslem, id=islem_id)
    islem.delete()
    return redirect('dashboard')

def turkish_lower(text):
    if not text:
        return ""
    text = text.replace('İ', 'i').replace('I', 'ı')
    text = text.replace('Ğ', 'ğ').replace('Ü', 'ü').replace('Ş', 'ş').replace('Ö', 'ö').replace('Ç', 'ç')
    return text.lower()

def arsiv(request):
    query = request.GET.get('q', '')
    # Tüm tamamlanmış işlemleri çekiyoruz
    gecmis_islemler = FinansalIslem.objects.filter(durum='TAMAMLANDI').order_by('-tarih')
    
    if query:
        # SQLite'ın Türkçe sorununu aşmak için filtrelemeyi Python listesi ile yapıyoruz
        q_lower = turkish_lower(query)
        gecmis_islemler = [islem for islem in gecmis_islemler if q_lower in turkish_lower(islem.baslik)]
        
    return render(request, 'finance/arsiv.html', {'gecmis_islemler': gecmis_islemler, 'query': query})

# Arama çubuğuna yazarken anlık öneriler (autocomplete) sunacak API
def islem_ara_api(request):
    query = request.GET.get('q', '')
    if query:
        q_lower = turkish_lower(query)
        tum_basliklar = FinansalIslem.objects.filter(durum='TAMAMLANDI').values_list('baslik', flat=True)
        
        # Eşleşenleri bul ve aynı olanları tekilleştir (set ile)
        sonuclar = list(set([baslik for baslik in tum_basliklar if q_lower in turkish_lower(baslik)]))
        return JsonResponse({'suggestions': sonuclar[:10]}) # Sadece ilk 10 öneriyi gönder
    return JsonResponse({'suggestions': []})



# Verileri CSV/Excel olarak indirme fonksiyonu
def disa_aktar_csv(request):
    # Excel'in Türkçe karakterleri (ş, ğ, İ vb.) bozmaması için 'utf-8-sig' kullanıyoruz
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="butce_gecmisi.csv"'

    # Excel'in sütunları otomatik tanıması için ayırıcı olarak noktalı virgül (;) seçiyoruz
    writer = csv.writer(response, delimiter=';')
    
    # Excel tablosunun en üstündeki başlık satırı
    writer.writerow(['İşlem ID', 'Başlık', 'İşlem Tipi', 'Kategori', 'Tutar (TL)', 'Tarih', 'Durum', 'Tekrar Tipi'])
    
    # Tüm işlemleri yeniden eskiye doğru çekiyoruz (İsterseniz sadece TAMAMLANDI olanları da filtreleyebilirsiniz)
    islemler = FinansalIslem.objects.all().order_by('-tarih')
    
    for islem in islemler:
        kategori_isim = islem.kategori.isim if islem.kategori else 'Kategorisiz'
        
        # Türkiye bölgesel ayarlarında Excel'in ondalık sayıları tanıması için noktayı virgüle çeviriyoruz
        tutar_str = str(islem.tutar).replace('.', ',')
        
        writer.writerow([
            islem.id,
            islem.baslik,
            islem.get_islem_tipi_display(),  # 'GIDER' yerine 'Gider' yazdırır
            kategori_isim,
            tutar_str,
            islem.tarih.strftime('%d.%m.%Y'), # Tarihi 31.12.2026 formatına çevirir
            islem.get_durum_display(),
            islem.get_tekrar_tipi_display()
        ])
        
    return response
