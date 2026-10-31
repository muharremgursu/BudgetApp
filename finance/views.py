from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum
from datetime import date, timedelta, datetime
from .models import FinansalIslem
from django.db.models import Sum, Q
from .models import FinansalIslem, Kategori
from .forms import FinansalIslemForm, KategoriForm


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
        if custom_start and custom_end:
            try:
                start_date = datetime.strptime(custom_start, '%Y-%m-%d').date()
                end_date = datetime.strptime(custom_end, '%Y-%m-%d').date()
            except ValueError:
                end_date = bugun + timedelta(days=30)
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
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d'),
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

