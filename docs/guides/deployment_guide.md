# EV充電器識別系統 - 完整部署指南

## 🚀 快速開始

### 1. 環境準備
```bash
# 克隆項目
git clone https://github.com/your-repo/ev-charger-detection.git
cd ev-charger-detection

# 設置環境變量
cp .env.example .env
# 編輯 .env 文件，添加您的 Google API Key
```

### 2. 一鍵部署
```bash
# 啟動完整系統
docker-compose up -d

# 查看服務狀態
docker-compose ps

# 查看日誌
docker-compose logs -f
```

### 3. 驗證部署
```bash
# 檢查系統健康狀態
curl http://localhost/health

# 檢查API服務
curl http://localhost/api/stations

# 訪問管理面板（統一端口80）
open http://localhost/admin/monitoring/   # Grafana監控
open http://localhost/admin/database/     # 數據庫管理
open http://localhost/admin/storage/      # 存儲管理
open http://localhost/admin/logs/         # 日誌分析
```

## 📊 系統架構

### 服務組件（統一端口80入口）
| 服務 | 訪問路徑 | 描述 |
|------|----------|------|
| nginx | http://localhost | 統一入口反向代理 |
| api | http://localhost/api/ | FastAPI服務 |
| grafana | http://localhost/admin/monitoring/ | 監控面板 |
| pgadmin | http://localhost/admin/database/ | 數據庫管理 |
| minio | http://localhost/admin/storage/ | 存儲管理 |
| kibana | http://localhost/admin/logs/ | 日誌分析 |
| collector | - | 後台數據收集服務 |
| postgres | - | 內部數據庫（不對外） |
| redis | - | 內部緩存（不對外） |

### 網絡架構（簡化統一入口）
```
Internet → NGINX :80 (統一入口)
             ├── /api/ → API服務
             ├── /admin/monitoring/ → Grafana
             ├── /admin/database/ → PgAdmin  
             ├── /admin/storage/ → MinIO
             └── /admin/logs/ → Kibana
                    ↓
         PostgreSQL ← → Redis ← → MinIO (內部網絡)
                    ↓
         Prometheus → Elasticsearch (數據收集)
```

## 💰 成本監控

### 實時成本追蹤
```bash
# 查看當日API成本
curl http://localhost/api/cost/daily

# 查看月度預算
curl http://localhost/api/cost/monthly

# 設置成本警報
curl -X POST http://localhost/api/cost/alert \
  -H "Content-Type: application/json" \
  -d '{"daily_limit": 100, "monthly_limit": 2000}'
```

### Grafana監控面板
1. 訪問 http://localhost/admin/monitoring/
2. 登錄: admin / admin123
3. 查看預置儀表板:
   - **API性能監控**
   - **成本追蹤儀表板**
   - **系統資源監控**
   - **Google API使用量**

## 🔧 配置管理

### 環境變量 (.env)
```bash
# Google API
GOOGLE_API_KEY=your_api_key_here

# 數據庫配置
DB_HOST=postgres
DB_PORT=5432
DB_NAME=ev_chargers
DB_USER=postgres
DB_PASSWORD=password123

# Redis配置
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=redis123

# MinIO配置
MINIO_ENDPOINT=http://minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin123
MINIO_BUCKET=ev-charger-images

# 收集配置
MAX_DAILY_API_CALLS=28000
COLLECTION_BATCH_SIZE=100
QUALITY_THRESHOLD=0.8
```

### 數據收集參數
```bash
# 自定義收集範圍
docker-compose exec collector python real_google_api_collector.py \
  --location 35.6812 139.7671 \
  --radius 10000 \
  --max-stations 500 \
  --batch-size 50

# 特定區域收集
docker-compose exec collector python real_google_api_collector.py \
  --region "Tokyo" \
  --city-bounds 35.5,139.5,35.8,140.0
```

## 📈 監控與警報

### Prometheus指標
- `google_api_calls_total` - API調用總數
- `google_api_cost_usd` - API成本(美元)
- `image_quality_score` - 圖片質量評分
- `charging_stations_discovered` - 發現的充電站數量
- `processing_time_seconds` - 處理時間

### 告警規則
系統包含以下預設告警:
- API服務下線
- 數據庫連接失敗
- 成本超出預算
- 存儲空間不足
- 錯誤率過高

## 🔐 安全配置

### SSL證書設置
```bash
# 生成自簽名證書（開發用）
mkdir -p nginx/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/key.pem \
  -out nginx/ssl/cert.pem

# 重啟NGINX應用SSL
docker-compose restart nginx
```

### API訪問控制
```python
# 在 api_server.py 中配置API密鑰驗證
API_KEYS = {
    "admin": "your-admin-key",
    "readonly": "your-readonly-key"
}
```

## 📊 數據管理

### 數據庫備份
```bash
# 手動備份
docker-compose exec postgres pg_dump -U postgres ev_chargers > backup.sql

# 自動備份（每日）
echo "0 2 * * * docker-compose exec postgres pg_dump -U postgres ev_chargers > /backups/\$(date +%Y%m%d).sql" | crontab -
```

### 數據清理
```bash
# 清理低質量圖片
docker-compose exec api python -c "
from real_google_api_collector import cleanup_low_quality_images
cleanup_low_quality_images(quality_threshold=0.6)
"

# 歸檔舊數據
docker-compose exec api python -c "
from real_google_api_collector import archive_old_data
archive_old_data(days_old=90)
"
```

## 🐛 故障排除

### 常見問題

**1. API Key無效**
```bash
# 驗證API Key
curl "https://maps.googleapis.com/maps/api/streetview?location=40.7128,-74.0060&key=YOUR_API_KEY"
```

**2. 數據庫連接失敗**
```bash
# 檢查數據庫狀態
docker-compose exec postgres pg_isready

# 重置數據庫密碼
docker-compose exec postgres psql -U postgres -c "ALTER USER postgres PASSWORD 'new_password';"
```

**3. 存儲空間不足**
```bash
# 清理舊容器
docker system prune -f

# 清理未使用的數據卷
docker volume prune -f
```

**4. 性能調優**
```bash
# 調整Worker數量
docker-compose up --scale celery-worker=4

# 調整數據庫連接池
# 編輯 docker-compose.yml 中的 DB_MAX_CONNECTIONS
```

### 日誌查看
```bash
# 查看API服務日誌
docker-compose logs -f api

# 查看收集服務日誌
docker-compose logs -f collector

# 查看所有服務日誌
docker-compose logs -f

# 在Kibana中查看結構化日誌
open http://localhost:5601
```

## 🚀 生產部署

### Kubernetes部署
```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: ev-charger-system
```

### CI/CD配置
```yaml
# .github/workflows/deploy.yml
name: Deploy EV Charger System
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to production
        run: |
          docker-compose -f docker-compose.prod.yml up -d
```

### 擴展策略
1. **水平擴展**: 增加API和Worker實例
2. **數據庫分片**: 按地理區域分片
3. **CDN集成**: 使用CloudFlare加速
4. **負載均衡**: NGINX + Consul

## 📞 支持與維護

### 健康檢查端點
- `GET /health` - 系統整體健康狀態
- `GET /health/database` - 數據庫連接狀態
- `GET /health/redis` - Redis連接狀態
- `GET /health/storage` - 存儲系統狀態

### 維護模式
```bash
# 啟用維護模式
curl -X POST http://localhost:8000/api/maintenance/enable

# 禁用維護模式
curl -X POST http://localhost:8000/api/maintenance/disable
```

---

## 🎯 下一步行動

完成部署後，建議按以下順序進行:

1. **驗證系統**: 運行測試收集確保一切正常
2. **設置監控**: 配置Grafana儀表板和告警
3. **成本控制**: 設置每日/月度預算限制
4. **數據質量**: 調整圖片質量閾值
5. **擴展收集**: 逐步增加收集範圍和頻率

**🎉 恭喜！您的EV充電器識別系統已準備就緒！**