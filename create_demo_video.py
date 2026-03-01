#!/usr/bin/env python3
"""
創建Paper2Video演示視頻
使用簡單的方法生成一個演示視頻
"""

import os
import json
from datetime import datetime

def create_simple_demo_video():
    """創建簡單的演示視頻"""
    try:
        # 確保目錄存在
        video_dir = "paper_videos/2508.16279v1"
        os.makedirs(video_dir, exist_ok=True)
        
        # 使用cv2創建簡單視頻
        import cv2
        import numpy as np
        
        # 視頻參數
        width, height = 1280, 720
        fps = 24
        duration = 10  # 10秒
        total_frames = fps * duration
        
        # 創建視頻寫入器
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(f'{video_dir}/final_video.mp4', fourcc, fps, (width, height))
        
        print("🎬 正在創建演示視頻...")
        
        for frame_num in range(total_frames):
            # 創建背景
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            frame[:] = (234, 126, 64)  # 藍色背景 (BGR格式)
            
            # 添加標題
            title = "AgentScope 1.0"
            subtitle = "A Developer-Centric Framework"
            description = "Paper2Video Integration Demo"
            
            # 字體設置
            font = cv2.FONT_HERSHEY_SIMPLEX
            
            # 標題
            title_size = cv2.getTextSize(title, font, 2.5, 3)[0]
            title_x = (width - title_size[0]) // 2
            cv2.putText(frame, title, (title_x, 200), font, 2.5, (255, 255, 255), 3)
            
            # 副標題
            subtitle_size = cv2.getTextSize(subtitle, font, 1.2, 2)[0]
            subtitle_x = (width - subtitle_size[0]) // 2
            cv2.putText(frame, subtitle, (subtitle_x, 280), font, 1.2, (255, 255, 255), 2)
            
            # 描述
            desc_size = cv2.getTextSize(description, font, 1, 2)[0]
            desc_x = (width - desc_size[0]) // 2
            cv2.putText(frame, description, (desc_x, 400), font, 1, (255, 255, 255), 2)
            
            # 進度條
            progress = frame_num / total_frames
            bar_width = 400
            bar_height = 20
            bar_x = (width - bar_width) // 2
            bar_y = 500
            
            # 背景條
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (100, 100, 100), -1)
            # 進度條
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_width * progress), bar_y + bar_height), (0, 255, 0), -1)
            
            # 時間戳
            timestamp = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            cv2.putText(frame, timestamp, (50, height - 50), font, 0.6, (200, 200, 200), 1)
            
            # 寫入幀
            out.write(frame)
        
        # 釋放資源
        out.release()
        cv2.destroyAllWindows()
        
        print(f"✅ 演示視頻創建成功: {video_dir}/final_video.mp4")
        
        # 更新狀態文件
        status_file = f"{video_dir}/status.json"
        if os.path.exists(status_file):
            with open(status_file, 'r') as f:
                status = json.load(f)
        else:
            status = {}
        
        status.update({
            'status': 'completed',
            'has_actual_video': True,
            'video_type': 'demo',
            'video_duration': duration,
            'video_resolution': f"{width}x{height}",
            'completed_at': datetime.now().isoformat()
        })
        
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
        
        print("✅ 狀態文件已更新")
        return True
        
    except Exception as e:
        print(f"❌ 視頻創建失敗: {e}")
        return False

def update_api_response():
    """更新API響應以支持實際視頻"""
    print("🔄 更新API響應邏輯...")
    
    # 這裡我們需要修改API服務器代碼
    # 但現在我們只需要確保視頻文件存在即可
    
    video_path = "paper_videos/2508.16279v1/final_video.mp4"
    if os.path.exists(video_path):
        print("✅ 視頻文件已就緒，API將返回實際視頻")
        return True
    else:
        print("❌ 視頻文件不存在")
        return False

def main():
    print("🚀 創建Paper2Video演示視頻")
    print("=" * 40)
    
    # 創建視頻
    video_success = create_simple_demo_video()
    
    if video_success:
        # 更新API響應
        api_success = update_api_response()
        
        if api_success:
            print("\n🎉 完成！現在可以觀看演示視頻:")
            print("   http://localhost:5002/api/papers/2508.16279v1/video")
            print("\n💡 提示: 這是一個基本的演示視頻，展示了Paper2Video集成的可能性")
            print("   實際的Paper2Video可以生成更複雜的演示文稿視頻")
        
        return True
    else:
        print("\n❌ 視頻創建失敗")
        return False

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)