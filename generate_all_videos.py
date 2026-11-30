import os, sys, math
import av
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

public_dir = '/Users/urjitupadhyay/Desktop/Voive agent/frontend/public'
keyframes_dir = os.path.join(public_dir, 'keyframes')
video_dir = os.path.join(public_dir, 'video')
os.makedirs(video_dir, exist_ok=True)

# Scene mappings (start_kf, end_kf)
scene_kf_map = {
    1: ('k00', 'k01'),
    2: ('k01', 'k02'),
    3: ('k02', 'k03'),
    4: ('k03', 'k04'),
    5: ('k04', 'k05'),
    6: ('k06', 'k07'), # Cut from Scene 5
    7: ('k07b', 'k08'), # Cut to black
    8: ('k08', 'k09'),
    9: ('k09', 'k10'),
    10: ('k10', 'k11'),
    11: ('k11', 'k12'),
    12: ('k12', 'k13'),
    13: ('k13', 'k14'),
    14: ('k14', 'k15'),
    15: ('k15', 'k16'),
    16: ('k16', 'k17'),
    17: ('k17', 'k18'),
    18: ('k18', 'k19'),
    19: ('k19', 'k20a'),
    20: ('k20a', 'k20'),
}

fps = 24
num_frames = 48 # 2 seconds at 24fps with g=1 for ultra-responsive scrubbing

def encode_clip(frames_desktop, frames_mobile, scene_num):
    s_str = f's{scene_num:02d}'
    
    # 1. Desktop video: 1920x1080, g=1, yuv420p
    d_path = os.path.join(video_dir, f'{s_str}_1080.mp4')
    d_container = av.open(d_path, mode='w')
    d_stream = d_container.add_stream('h264', rate=fps)
    d_stream.width = 1920
    d_stream.height = 1080
    d_stream.pix_fmt = 'yuv420p'
    d_stream.options = {'g': '1', 'crf': '24', 'preset': 'fast'}
    
    for f in frames_desktop:
        vf = av.VideoFrame.from_ndarray(f, format='rgb24')
        for packet in d_stream.encode(vf):
            d_container.mux(packet)
    for packet in d_stream.encode():
        d_container.mux(packet)
    d_container.close()
    
    # 2. Mobile video: 720x1280 (9:16), g=1, yuv420p
    m_path = os.path.join(video_dir, f'{s_str}_m.mp4')
    m_container = av.open(m_path, mode='w')
    m_stream = m_container.add_stream('h264', rate=fps)
    m_stream.width = 720
    m_stream.height = 1280
    m_stream.pix_fmt = 'yuv420p'
    m_stream.options = {'g': '1', 'crf': '26', 'preset': 'fast'}
    
    for f in frames_mobile:
        vf = av.VideoFrame.from_ndarray(f, format='rgb24')
        for packet in m_stream.encode(vf):
            m_container.mux(packet)
    for packet in m_stream.encode():
        m_container.mux(packet)
    m_container.close()

print('Starting batch encoding for all 20 scenes...')
for s_num in range(1, 21):
    start_kf, end_kf = scene_kf_map[s_num]
    start_p = os.path.join(keyframes_dir, f'{start_kf}.jpg')
    end_p = os.path.join(keyframes_dir, f'{end_kf}.jpg')
    
    im_start = Image.open(start_p).convert('RGB').resize((1920, 1080), Image.Resampling.LANCZOS)
    im_end = Image.open(end_p).convert('RGB').resize((1920, 1080), Image.Resampling.LANCZOS)
    
    arr_start = np.array(im_start, dtype=np.float32)
    arr_end = np.array(im_end, dtype=np.float32)
    
    desktop_frames = []
    mobile_frames = []
    
    # Calculate 9:16 center-crop box for 1920x1080:
    # 1080 height -> width = 1080 * 9 / 16 = 607.5 => ~608 wide
    crop_w = int(1080 * 9 / 16)
    x1 = (1920 - crop_w) // 2
    x2 = x1 + crop_w
    
    for i in range(num_frames):
        # Smooth cosine interpolation (smoothstep)
        t = i / float(num_frames - 1)
        # S-curve ease-in-out
        t_smooth = 0.5 - 0.5 * math.cos(t * math.pi)
        
        # Subtle camera push-in scale (1.0 to 1.05)
        zoom = 1.0 + 0.05 * t_smooth
        
        # Blend arrays
        blended = (1.0 - t_smooth) * arr_start + t_smooth * arr_end
        blended_uint8 = np.clip(blended, 0, 255).astype(np.uint8)
        
        # Desktop frame
        desktop_frames.append(blended_uint8)
        
        # Mobile frame: center crop then resize to 720x1280
        cropped = blended_uint8[:, x1:x2]
        crop_pil = Image.fromarray(cropped).resize((720, 1280), Image.Resampling.BILINEAR)
        mobile_frames.append(np.array(crop_pil))
        
    encode_clip(desktop_frames, mobile_frames, s_num)
    print(f'Rendered & encoded Scene {s_num:02d} (Desktop + Mobile, all-intra g=1)')

print('ALL 20 VIDEO CLIPS GENERATED SUCCESSFULLY!')
