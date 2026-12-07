#!/usr/bin/env bash

# BudgetApp SQLite Veritabanı Yedekleme Betiği
# Bu betik cron veya Celery ile düzenli olarak çalıştırılabilir.

# Proje yolları
PROJECT_DIR="/home/muharrem/Projeler/BudgetApp"
DB_FILE="${PROJECT_DIR}/db.sqlite3"
BACKUP_DIR="${PROJECT_DIR}/backups"

# Yedekleme klasörü yoksa oluştur
mkdir -p "${BACKUP_DIR}"

# Tarih formatı (Örn: 20261105_085430)
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/db_backup_${TIMESTAMP}.sqlite3"

# Veritabanını kopyala
cp "${DB_FILE}" "${BACKUP_FILE}"

# İşlem sonucunu kontrol et
if [ $? -eq 0 ]; then
    echo "Yedekleme başarılı: ${BACKUP_FILE}"
    
    # İsteğe bağlı: Sadece son 30 yedeği tut, eskileri sil
    # ls -t "${BACKUP_DIR}"/db_backup_*.sqlite3 | tail -n +31 | xargs -I {} rm -- {}
else
    echo "HATA: Yedekleme başarısız oldu!"
    exit 1
fi