#!/usr/bin/env python3
"""
EV充電器データ収集システム - 真實 Google Street View API 版本
Production-ready 數據收集系統
"""

import os
import sys
import json
import time
import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import argparse

# 必要套件檢查
try:
    import requests
    import googlemaps
    from PIL import Image
    import psycopg2
    from psycopg2.extras import RealDictCursor
    import boto3  # 用於 S3/MinIO
    from dotenv import load_dotenv
    import pandas as pd
    import numpy as np
    import cv2
except ImportError as e:
    print(f"缺少必要套件: {e}")
    print("請運行: pip install googlemaps pillow psycopg2-binary boto3 python-dotenv pandas numpy opencv-python")
    sys.exit(1)

# 載入環境變量
load_dotenv()

# 設置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ev_charger_collection.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class EVChargerCollector:
    """EV充電器圖片收集系統 - 生產版本"""
    
    def __init__(self, api_key: str = None, db_config: Dict = None, storage_config: Dict = None):
        """
        初始化收集器
        
        Args:
            api_key: Google API 密鑰
            db_config: PostgreSQL 連接配置
            storage_config: MinIO/S3 存儲配置
        """
        # API 配置
        self.api_key = api_key or os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("需要提供 Google API Key！請設置 GOOGLE_API_KEY 環境變量")
        
        self.gmaps = googlemaps.Client(key=self.api_key)
        self.streetview_base_url = "https://maps.googleapis.com/maps/api/streetview"
        
        # 數據庫配置
        self.db_config = db_config or {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', 5432),
            'database': os.getenv('DB_NAME', 'ev_chargers'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'password')
        }
        
        # 存儲配置 (MinIO/S3)
        self.storage_config = storage_config or {
            'endpoint_url': os.getenv('MINIO_ENDPOINT', 'http://localhost:9000'),
            'access_key': os.getenv('MINIO_ACCESS_KEY', 'minioadmin'),
            'secret_key': os.getenv('MINIO_SECRET_KEY', 'minioadmin'),
            'bucket_name': os.getenv('MINIO_BUCKET', 'ev-charger-images')
        }
        
        # 初始化連接
        self._init_database()
        self._init_storage()
        
        # 統計
        self.stats = {
            'api_calls': 0,
            'images_collected': 0,
            'images_passed_qa': 0,
            'stations_processed': 0,
            'total_cost': 0.0
        }
        
        # API 速率限制
        self.rate_limit_delay = 0.1  # 100ms between requests
        self.daily_limit = 25000  # Google 免費額度
        
        logger.info("EV充電器收集器初始化完成")
    
    def _init_database(self):
        """初始化數據庫連接和表格"""
        try:
            self.db_conn = psycopg2.connect(**self.db_config)
            cursor = self.db_conn.cursor()
            
            # 創建充電站表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS charging_stations (
                    id SERIAL PRIMARY KEY,
                    place_id VARCHAR(255) UNIQUE,
                    name VARCHAR(255),
                    address TEXT,
                    lat DECIMAL(10, 8),
                    lng DECIMAL(11, 8),
                    types TEXT[],
                    rating DECIMAL(3, 2),
                    user_ratings_total INTEGER,
                    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status VARCHAR(50) DEFAULT 'pending',
                    metadata JSONB
                )
            """)
            
            # 創建圖片表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS charger_images (
                    id SERIAL PRIMARY KEY,
                    station_id INTEGER REFERENCES charging_stations(id),
                    image_url TEXT,
                    s3_key TEXT,
                    angle INTEGER,
                    image_hash VARCHAR(64),
                    width INTEGER,
                    height INTEGER,
                    quality_score DECIMAL(5, 2),
                    blur_score DECIMAL(8, 2),
                    brightness DECIMAL(5, 2),
                    contrast DECIMAL(5, 2),
                    has_charger BOOLEAN DEFAULT NULL,
                    manufacturer VARCHAR(100),
                    model VARCHAR(100),
                    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    metadata JSONB
                )
            """)
            
            # 創建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_station_place_id ON charging_stations(place_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_images_station_id ON charger_images(station_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_images_quality ON charger_images(quality_score)")
            
            self.db_conn.commit()
            logger.info("數據庫初始化成功")
            
        except Exception as e:
            logger.error(f"數據庫初始化失敗: {e}")
            raise
    
    def _init_storage(self):
        """初始化 MinIO/S3 存儲"""
        try:
            self.s3_client = boto3.client(
                's3',
                endpoint_url=self.storage_config['endpoint_url'],
                aws_access_key_id=self.storage_config['access_key'],
                aws_secret_access_key=self.storage_config['secret_key']
            )
            
            # 創建 bucket（如果不存在）
            bucket_name = self.storage_config['bucket_name']
            try:
                self.s3_client.create_bucket(Bucket=bucket_name)
                logger.info(f"創建 bucket: {bucket_name}")
            except:
                logger.info(f"Bucket {bucket_name} 已存在")
                
        except Exception as e:
            logger.warning(f"MinIO/S3 初始化失敗，將使用本地存儲: {e}")
            self.s3_client = None
    
    def search_charging_stations(self, location: Tuple[float, float], 
                                radius: int = 5000,
                                max_results: int = 60) -> List[Dict]:
        """
        搜索指定區域的充電站
        
        Args:
            location: (緯度, 經度) 元組
            radius: 搜索半徑（米）
            max_results: 最大結果數
            
        Returns:
            充電站列表
        """
        stations = []
        
        try:
            # 搜索電動車充電站
            logger.info(f"搜索充電站: 位置={location}, 半徑={radius}m")
            
            places_result = self.gmaps.places_nearby(
                location=location,
                radius=radius,
                type='electric_vehicle_charging_station'
            )
            
            self.stats['api_calls'] += 1
            
            # 處理第一頁結果
            for place in places_result.get('results', [])[:max_results]:
                station_info = self._extract_station_info(place)
                stations.append(station_info)
            
            # 獲取更多結果（如果有下一頁）
            while len(stations) < max_results and places_result.get('next_page_token'):
                time.sleep(2)  # Google 要求等待
                places_result = self.gmaps.places_nearby(
                    page_token=places_result['next_page_token']
                )
                self.stats['api_calls'] += 1
                
                for place in places_result.get('results', []):
                    if len(stations) >= max_results:
                        break
                    station_info = self._extract_station_info(place)
                    stations.append(station_info)
            
            logger.info(f"找到 {len(stations)} 個充電站")
            return stations
            
        except Exception as e:
            logger.error(f"搜索充電站失敗: {e}")
            return []
    
    def _extract_station_info(self, place: Dict) -> Dict:
        """從 Places API 結果提取充電站信息"""
        return {
            'place_id': place['place_id'],
            'name': place.get('name', 'Unknown'),
            'address': place.get('vicinity', ''),
            'lat': place['geometry']['location']['lat'],
            'lng': place['geometry']['location']['lng'],
            'types': place.get('types', []),
            'rating': place.get('rating', 0),
            'user_ratings_total': place.get('user_ratings_total', 0),
            'metadata': {
                'business_status': place.get('business_status'),
                'opening_hours': place.get('opening_hours'),
                'price_level': place.get('price_level'),
                'plus_code': place.get('plus_code')
            }
        }
    
    def collect_station_images(self, station: Dict, 
                              angles: List[int] = [0, 90, 180, 270],
                              image_size: str = "640x640",
                              fov: int = 90) -> List[Dict]:
        """
        收集充電站的街景圖片
        
        Args:
            station: 充電站信息
            angles: 拍攝角度列表
            image_size: 圖片大小
            fov: 視野角度
            
        Returns:
            圖片信息列表
        """
        images = []
        station_id = self._save_station_to_db(station)
        
        if not station_id:
            logger.error(f"無法保存充電站: {station['name']}")
            return []
        
        for angle in angles:
            try:
                # 構建 Street View 請求參數
                params = {
                    'size': image_size,
                    'location': f"{station['lat']},{station['lng']}",
                    'heading': angle,
                    'pitch': 0,
                    'fov': fov,
                    'key': self.api_key,
                    'source': 'outdoor'  # 優先室外圖片
                }
                
                # 獲取街景圖片
                logger.info(f"獲取圖片: {station['name']}, 角度={angle}°")
                response = requests.get(self.streetview_base_url, params=params)
                
                self.stats['api_calls'] += 1
                self.stats['images_collected'] += 1
                
                if response.status_code == 200:
                    # 處理圖片
                    image_data = self._process_image(
                        response.content,
                        station_id,
                        angle,
                        station
                    )
                    
                    if image_data:
                        images.append(image_data)
                        logger.info(f"圖片收集成功: 質量分數={image_data['quality_score']:.2f}")
                else:
                    logger.error(f"街景 API 錯誤: {response.status_code}")
                
                # 速率限制
                time.sleep(self.rate_limit_delay)
                
            except Exception as e:
                logger.error(f"收集圖片失敗: {e}")
        
        return images
    
    def _process_image(self, image_bytes: bytes, station_id: int, 
                       angle: int, station: Dict) -> Optional[Dict]:
        """
        處理和評估圖片質量
        
        Args:
            image_bytes: 圖片二進制數據
            station_id: 充電站數據庫ID
            angle: 拍攝角度
            station: 充電站信息
            
        Returns:
            圖片信息字典或 None
        """
        try:
            # 計算圖片哈希
            image_hash = hashlib.sha256(image_bytes).hexdigest()
            
            # 轉換為 PIL Image
            from io import BytesIO
            img_pil = Image.open(BytesIO(image_bytes))
            
            # 轉換為 OpenCV 格式進行質量評估
            img_cv = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
            
            # 質量評估
            quality_metrics = self._assess_image_quality(img_cv)
            
            # 保存圖片
            s3_key = None
            local_path = None
            
            if self.s3_client:
                # 上傳到 MinIO/S3
                s3_key = f"chargers/{station['place_id']}/{angle}_{image_hash[:8]}.jpg"
                self.s3_client.put_object(
                    Bucket=self.storage_config['bucket_name'],
                    Key=s3_key,
                    Body=image_bytes,
                    ContentType='image/jpeg'
                )
                logger.info(f"圖片上傳到 S3: {s3_key}")
            else:
                # 保存到本地
                local_dir = Path(f"collected_images/{station['place_id']}")
                local_dir.mkdir(parents=True, exist_ok=True)
                local_path = local_dir / f"{angle}_{image_hash[:8]}.jpg"
                img_pil.save(local_path)
                logger.info(f"圖片保存到本地: {local_path}")
            
            # 保存到數據庫
            image_data = {
                'station_id': station_id,
                'angle': angle,
                'image_hash': image_hash,
                's3_key': s3_key,
                'local_path': str(local_path) if local_path else None,
                'width': img_pil.width,
                'height': img_pil.height,
                'quality_score': quality_metrics['overall_score'],
                'blur_score': quality_metrics['blur_score'],
                'brightness': quality_metrics['brightness'],
                'contrast': quality_metrics['contrast'],
                'metadata': {
                    'collection_time': datetime.now().isoformat(),
                    'station_name': station['name'],
                    'station_location': [station['lat'], station['lng']]
                }
            }
            
            self._save_image_to_db(image_data)
            
            if quality_metrics['overall_score'] >= 70:
                self.stats['images_passed_qa'] += 1
            
            return image_data
            
        except Exception as e:
            logger.error(f"圖片處理失敗: {e}")
            return None
    
    def _assess_image_quality(self, img_cv: np.ndarray) -> Dict:
        """
        評估圖片質量
        
        Args:
            img_cv: OpenCV 格式圖片
            
        Returns:
            質量指標字典
        """
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        
        # 模糊度評估 (Laplacian variance)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        blur_score = laplacian.var()
        
        # 亮度評估
        brightness = np.mean(gray)
        
        # 對比度評估
        contrast = gray.std()
        
        # 邊緣檢測（檢測圖片信息量）
        edges = cv2.Canny(gray, 100, 200)
        edge_ratio = np.sum(edges > 0) / edges.size
        
        # 綜合質量分數 (0-100)
        overall_score = 0
        
        # 模糊度貢獻 (40%)
        if blur_score > 500:
            overall_score += 40
        elif blur_score > 200:
            overall_score += 30
        elif blur_score > 100:
            overall_score += 20
        else:
            overall_score += 10
        
        # 亮度貢獻 (20%)
        if 60 <= brightness <= 200:
            overall_score += 20
        elif 40 <= brightness <= 220:
            overall_score += 15
        else:
            overall_score += 5
        
        # 對比度貢獻 (20%)
        if contrast > 50:
            overall_score += 20
        elif contrast > 30:
            overall_score += 15
        elif contrast > 20:
            overall_score += 10
        else:
            overall_score += 5
        
        # 信息量貢獻 (20%)
        if edge_ratio > 0.1:
            overall_score += 20
        elif edge_ratio > 0.05:
            overall_score += 15
        elif edge_ratio > 0.02:
            overall_score += 10
        else:
            overall_score += 5
        
        return {
            'overall_score': min(100, overall_score),
            'blur_score': float(blur_score),
            'brightness': float(brightness),
            'contrast': float(contrast),
            'edge_ratio': float(edge_ratio)
        }
    
    def _save_station_to_db(self, station: Dict) -> Optional[int]:
        """保存充電站到數據庫"""
        try:
            cursor = self.db_conn.cursor()
            
            # 檢查是否已存在
            cursor.execute(
                "SELECT id FROM charging_stations WHERE place_id = %s",
                (station['place_id'],)
            )
            result = cursor.fetchone()
            
            if result:
                logger.info(f"充電站已存在: {station['name']}")
                return result[0]
            
            # 插入新充電站
            cursor.execute("""
                INSERT INTO charging_stations 
                (place_id, name, address, lat, lng, types, rating, user_ratings_total, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                station['place_id'],
                station['name'],
                station['address'],
                station['lat'],
                station['lng'],
                station.get('types', []),
                station.get('rating', 0),
                station.get('user_ratings_total', 0),
                json.dumps(station.get('metadata', {}))
            ))
            
            station_id = cursor.fetchone()[0]
            self.db_conn.commit()
            
            self.stats['stations_processed'] += 1
            logger.info(f"保存充電站: {station['name']} (ID: {station_id})")
            
            return station_id
            
        except Exception as e:
            logger.error(f"保存充電站失敗: {e}")
            self.db_conn.rollback()
            return None
    
    def _save_image_to_db(self, image_data: Dict):
        """保存圖片信息到數據庫"""
        try:
            cursor = self.db_conn.cursor()
            
            cursor.execute("""
                INSERT INTO charger_images
                (station_id, s3_key, angle, image_hash, width, height, 
                 quality_score, blur_score, brightness, contrast, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                image_data['station_id'],
                image_data.get('s3_key'),
                image_data['angle'],
                image_data['image_hash'],
                image_data['width'],
                image_data['height'],
                image_data['quality_score'],
                image_data['blur_score'],
                image_data['brightness'],
                image_data['contrast'],
                json.dumps(image_data.get('metadata', {}))
            ))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"保存圖片信息失敗: {e}")
            self.db_conn.rollback()
    
    def calculate_cost(self) -> Dict:
        """計算 API 使用成本"""
        # Google Street View API 價格 (2025)
        FREE_TIER = 28000  # 每月免費額度
        TIER1_PRICE = 7.00  # per 1000 requests (28K-100K)
        TIER2_PRICE = 5.60  # per 1000 requests (100K-500K)
        
        monthly_calls = self.stats['api_calls']
        cost = 0
        
        if monthly_calls <= FREE_TIER:
            cost = 0
        elif monthly_calls <= 100000:
            billable = monthly_calls - FREE_TIER
            cost = (billable / 1000) * TIER1_PRICE
        else:
            # First tier
            cost = ((100000 - FREE_TIER) / 1000) * TIER1_PRICE
            # Second tier
            billable = monthly_calls - 100000
            cost += (billable / 1000) * TIER2_PRICE
        
        return {
            'api_calls': self.stats['api_calls'],
            'monthly_free_tier': FREE_TIER,
            'estimated_monthly_cost_usd': round(cost, 2),
            'cost_per_image': round(cost / max(1, self.stats['images_collected']), 4)
        }
    
    def generate_report(self) -> str:
        """生成收集報告"""
        cost_info = self.calculate_cost()
        
        report = f"""
======================================
EV充電器數據收集報告
======================================
收集時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

📊 收集統計
----------
• 處理充電站數: {self.stats['stations_processed']}
• 收集圖片總數: {self.stats['images_collected']}
• 通過質量檢查: {self.stats['images_passed_qa']}
• 質量通過率: {(self.stats['images_passed_qa'] / max(1, self.stats['images_collected']) * 100):.1f}%

💰 成本分析
----------
• API 調用次數: {cost_info['api_calls']}
• 免費額度: {cost_info['monthly_free_tier']}
• 預估月成本: ${cost_info['estimated_monthly_cost_usd']} USD
• 每張圖片成本: ${cost_info['cost_per_image']} USD

📈 性能指標
----------
• 平均質量分數: 計算中...
• 數據庫記錄數: 計算中...
• 存儲使用量: 計算中...

✅ 建議
-------
"""
        
        if cost_info['api_calls'] > cost_info['monthly_free_tier'] * 0.8:
            report += "⚠️ 接近免費額度限制，建議監控使用量\n"
        
        if self.stats['images_passed_qa'] < self.stats['images_collected'] * 0.7:
            report += "⚠️ 質量通過率較低，建議調整拍攝參數\n"
        
        return report
    
    def close(self):
        """關閉連接"""
        if self.db_conn:
            self.db_conn.close()
        logger.info("收集器已關閉")


def main():
    """主程序"""
    parser = argparse.ArgumentParser(description='EV充電器數據收集系統')
    parser.add_argument('--api-key', help='Google API Key')
    parser.add_argument('--location', nargs=2, type=float, 
                       default=[35.6812, 139.7671],
                       help='搜索中心位置 (lat lng)')
    parser.add_argument('--radius', type=int, default=5000,
                       help='搜索半徑（米）')
    parser.add_argument('--max-stations', type=int, default=10,
                       help='最大充電站數')
    parser.add_argument('--test-mode', action='store_true',
                       help='測試模式（只處理1個充電站）')
    
    args = parser.parse_args()
    
    # 檢查 API Key
    api_key = args.api_key or os.getenv('GOOGLE_API_KEY')
    if not api_key:
        print("❌ 錯誤: 需要提供 Google API Key!")
        print("使用方法:")
        print("1. 設置環境變量: export GOOGLE_API_KEY='你的密鑰'")
        print("2. 或使用參數: python real_google_api_collector.py --api-key YOUR_KEY")
        return
    
    try:
        # 初始化收集器
        logger.info("初始化 EV 充電器收集系統...")
        collector = EVChargerCollector(api_key=api_key)
        
        # 搜索充電站
        location = tuple(args.location)
        logger.info(f"搜索位置: {location}, 半徑: {args.radius}m")
        
        stations = collector.search_charging_stations(
            location=location,
            radius=args.radius,
            max_results=args.max_stations if not args.test_mode else 1
        )
        
        if not stations:
            logger.warning("未找到充電站")
            return
        
        # 收集每個充電站的圖片
        for i, station in enumerate(stations, 1):
            logger.info(f"[{i}/{len(stations)}] 處理: {station['name']}")
            
            images = collector.collect_station_images(station)
            
            logger.info(f"收集了 {len(images)} 張圖片")
            
            # 測試模式下只處理第一個
            if args.test_mode:
                break
        
        # 生成報告
        report = collector.generate_report()
        print(report)
        
        # 保存報告
        report_path = f"collection_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"報告已保存: {report_path}")
        
    except KeyboardInterrupt:
        logger.info("用戶中斷")
    except Exception as e:
        logger.error(f"程序錯誤: {e}", exc_info=True)
    finally:
        if 'collector' in locals():
            collector.close()


if __name__ == "__main__":
    main()