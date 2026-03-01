#!/usr/bin/env python3
"""
修复视频编码问题，确保浏览器兼容性
"""

import subprocess
import sys
import os

def re_encode_video():
    """重新编码视频以确保浏览器兼容性"""
    input_video = "paper_videos/2508.16279v1/final_video.mp4"
    output_video = "paper_videos/2508.16279v1/final_video_fixed.mp4"
    
    if not os.path.exists(input_video):
        print(f"❌ 输入视频不存在: {input_video}")
        return False
    
    print("🔧 重新编码视频以提高浏览器兼容性...")
    
    # 使用H.264编码，这是最兼容的格式
    ffmpeg_cmd = [
        'ffmpeg', 
        '-i', input_video,
        '-c:v', 'libx264',      # 使用H.264视频编码
        '-profile:v', 'baseline', # 使用baseline profile确保兼容性
        '-level', '3.0',         # 设置level
        '-pix_fmt', 'yuv420p',   # 像素格式
        '-r', '24',              # 帧率
        '-b:v', '1M',            # 视频比特率
        '-movflags', '+faststart', # 优化web播放
        '-y',                    # 覆盖输出文件
        output_video
    ]
    
    try:
        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ 视频重新编码成功: {output_video}")
            
            # 替换原文件
            os.rename(output_video, input_video)
            print("✅ 原文件已替换")
            
            # 验证新视频
            probe_cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', 
                        '-show_format', input_video]
            probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
            
            if probe_result.returncode == 0:
                import json
                info = json.loads(probe_result.stdout)
                duration = float(info['format']['duration'])
                size = int(info['format']['size'])
                print(f"📊 新视频信息: {duration:.1f}秒, {size/1024/1024:.1f}MB")
                return True
            else:
                print("⚠️ 无法验证新视频信息")
                return True
                
        else:
            print(f"❌ 视频编码失败: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 编码过程出错: {e}")
        return False

def create_simple_test_video():
    """创建一个简单的测试视频"""
    output_video = "paper_videos/2508.16279v1/test_simple.mp4"
    os.makedirs(os.path.dirname(output_video), exist_ok=True)
    
    print("🎬 创建简单测试视频...")
    
    # 创建一个简单的颜色视频
    ffmpeg_cmd = [
        'ffmpeg',
        '-f', 'lavfi',
        '-i', 'color=c=blue:size=1280x720:duration=5:rate=24',
        '-c:v', 'libx264',
        '-profile:v', 'baseline',
        '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart',
        '-y',
        output_video
    ]
    
    try:
        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ 简单测试视频创建成功: {output_video}")
            return True
        else:
            print(f"❌ 测试视频创建失败: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 创建测试视频出错: {e}")
        return False

def main():
    print("🚀 修复Paper2Video视频播放问题")
    print("=" * 40)
    
    # 1. 重新编码现有视频
    success1 = re_encode_video()
    
    # 2. 创建简单测试视频
    success2 = create_simple_test_video()
    
    if success1:
        print("\n✅ 主要修复完成！")
        print("🎬 请重新访问: http://localhost:5002/api/papers/2508.16279v1/video")
    
    if success2:
        print("🧪 测试视频已创建")
    
    print("\n💡 如果仍有问题，可能是:")
    print("  1. 浏览器缓存 - 尝试强制刷新 (Ctrl+F5)")
    print("  2. 视频格式不兼容 - 尝试不同浏览器")
    print("  3. API服务器问题 - 检查服务器日志")
    
    return success1 or success2

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)