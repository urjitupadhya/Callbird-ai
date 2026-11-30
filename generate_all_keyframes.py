import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

brain_dir = '/Users/urjitupadhyay/.gemini/antigravity-ide/brain/743a4241-b657-4a6a-a055-9867d280488d'
public_dir = '/Users/urjitupadhyay/Desktop/Voive agent/frontend/public'
posters_dir = os.path.join(public_dir, 'posters')
keyframes_dir = os.path.join(public_dir, 'keyframes')
references_dir = os.path.join(public_dir, 'references')

os.makedirs(posters_dir, exist_ok=True)
os.makedirs(keyframes_dir, exist_ok=True)

w, h = 1920, 1080

def load_and_scale(path):
    im = Image.open(path).convert('RGBA')
    if im.size != (w, h):
        im = im.resize((w, h), Image.Resampling.LANCZOS)
    return im

# Standardize existing K00 - K07 to 1920x1080
for i in range(8):
    name = f'k{i:02d}'
    p = os.path.join(keyframes_dir, f'{name}.jpg')
    if os.path.exists(p):
        std_im = load_and_scale(p).convert('RGB')
        std_im.save(p, quality=95)
        std_im.save(os.path.join(posters_dir, f'{name}_poster.webp'), 'WEBP', quality=90)
        # Also save sNN_poster.webp for scenes 1-7
        if i > 0:
            std_im.save(os.path.join(posters_dir, f's{i:02d}_poster.webp'), 'WEBP', quality=90)
        print(f'Standardized {name} to 1920x1080')

k01 = load_and_scale(os.path.join(keyframes_dir, 'k01.jpg'))

bg_dark = (5, 7, 13) # #05070D
teal = (45, 212, 191) # #2DD4BF
amber = (251, 191, 36) # #FBBF24
crimson = (244, 63, 94) # #F43F5E
green = (74, 222, 128) # #4ADE80

def create_base(bg=bg_dark):
    return Image.new('RGBA', (w, h), color=(*bg, 255))

def add_fog(img, color=teal, intensity=0.15):
    fog = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(fog)
    for _ in range(8):
        cx = random.randint(300, w - 300)
        cy = random.randint(200, h - 200)
        rx = random.randint(300, 700)
        ry = random.randint(150, 400)
        fdraw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(*color, int(255 * intensity * 0.3)))
    fog = fog.filter(ImageFilter.GaussianBlur(radius=80))
    return Image.alpha_composite(img, fog)

# K08: Orb enclosed by luminous teal torus ring (Governor Ring)
def gen_k08():
    img = k01.copy()
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx, cy = w // 2, h // 2
    rx, ry = 280, 110
    for thickness, alpha in [(12, 40), (8, 90), (4, 180), (2, 255)]:
        draw.ellipse([cx - rx - thickness, cy - ry - thickness, cx + rx + thickness, cy + ry + thickness], 
                     outline=(*teal, alpha), width=thickness)
        draw.ellipse([cx - rx + 5, cy - ry + 5, cx + rx - 5, cy + ry - 5], 
                     outline=(*amber, alpha // 3), width=1)
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=1.5))
    return Image.alpha_composite(img, overlay)

# K09: Split composition: particle brain (left) vs crystalline lattice (right) with green/red packets
def gen_k09():
    img = create_base()
    img = add_fog(img, teal, 0.12)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    np.random.seed(42)
    bx, by = w * 0.3, h * 0.5
    for _ in range(3500):
        theta = np.random.uniform(0, 2*np.pi)
        phi = np.random.uniform(0, np.pi)
        r = np.random.normal(160, 45)
        px = int(bx + r * np.sin(phi) * np.cos(theta) * 1.3)
        py = int(by + r * np.cos(phi))
        alpha = int(np.random.uniform(70, 255))
        col = teal if np.random.rand() > 0.15 else amber
        draw.ellipse([px-1, py-1, px+1, py+1], fill=(*col, alpha))
        
    lx, ly = int(w * 0.7), int(h * 0.5)
    nodes = []
    for ix in range(-2, 3):
        for iy in range(-3, 4):
            nx = lx + ix * 80 + (iy % 2) * 40
            ny = ly + iy * 60
            nodes.append((nx, ny))
            draw.ellipse([nx-4, ny-4, nx+4, ny+4], fill=(*teal, 220), outline=(*amber, 180))
            
    for i, n1 in enumerate(nodes):
        for n2 in nodes[i+1:]:
            dist = math.hypot(n1[0]-n2[0], n1[1]-n2[1])
            if dist < 110:
                draw.line([n1, n2], fill=(*teal, 80), width=1)
                
    for _ in range(40):
        sx = int(w * 0.42 + np.random.uniform(0, w * 0.2))
        sy = int(h * 0.4 + np.random.uniform(-100, 100))
        passed = np.random.rand() > 0.4
        p_col = green if passed else crimson
        draw.ellipse([sx-3, sy-3, sx+3, sy+3], fill=(*p_col, 250))
        draw.line([(sx-15, sy), (sx+5, sy)], fill=(*p_col, 140), width=2)
        
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.7))
    return Image.alpha_composite(img, overlay)

# K10: Four huge obsidian monoliths in a row with 4 glowing emblems and Orb above
def gen_k10():
    img = create_base()
    img = add_fog(img, teal, 0.18)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    spacing = w // 5
    m_w, m_h = 160, 520
    base_y = h - 160
    
    for i, emblem in enumerate(['wave', 'graph', 'shield', 'chain']):
        mx = (i + 1) * spacing
        draw.polygon([(mx - m_w//2, base_y), (mx + m_w//2, base_y), 
                      (mx + m_w//2 - 10, base_y - m_h), (mx - m_w//2 + 10, base_y - m_h)], 
                     fill=(12, 16, 24, 250), outline=(*teal, 120))
        draw.line([(mx - m_w//2 + 10, base_y - m_h), (mx - m_w//2, base_y)], fill=(*teal, 200), width=2)
        draw.line([(mx + m_w//2 - 10, base_y - m_h), (mx + m_w//2, base_y)], fill=(*teal, 200), width=2)
        
        ey = base_y - m_h // 2
        if emblem == 'wave':
            for ox in range(-30, 31, 10):
                h_bar = int(40 * math.cos(ox * 0.08))
                draw.line([(mx + ox, ey - h_bar), (mx + ox, ey + h_bar)], fill=(*teal, 240), width=3)
        elif emblem == 'graph':
            pts = [(mx-25, ey-20), (mx+25, ey-20), (mx, ey+25)]
            draw.polygon(pts, outline=(*teal, 240), width=2)
            for p in pts:
                draw.ellipse([p[0]-5, p[1]-5, p[0]+5, p[1]+5], fill=(*amber, 255))
        elif emblem == 'shield':
            draw.polygon([(mx-25, ey-30), (mx+25, ey-30), (mx+25, ey+10), (mx, ey+35), (mx-25, ey+10)], 
                         outline=(*teal, 240), width=2)
            draw.line([(mx, ey-30), (mx, ey+30)], fill=(*amber, 200), width=2)
        elif emblem == 'chain':
            draw.ellipse([mx-28, ey-15, mx-2, ey+15], outline=(*teal, 240), width=3)
            draw.ellipse([mx+2, ey-15, mx+28, ey+15], outline=(*teal, 240), width=3)
            draw.line([(mx-10, ey), (mx+10, ey)], fill=(*amber, 255), width=3)
            
    orb_small = k01.resize((320, 180)).filter(ImageFilter.GaussianBlur(radius=0.5))
    img.paste(orb_small, (w//2 - 160, 60), orb_small)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K11: Futuristic studio mixer console with 4 glowing sliders and ring of 10 voice discs
def gen_k11():
    img = create_base()
    img = add_fog(img, teal, 0.15)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    slider_x = [w//2 - 240, w//2 - 80, w//2 + 80, w//2 + 240]
    fader_vals = [0.8, 0.6, 0.9, 0.75]
    for x, val in zip(slider_x, fader_vals):
        draw.line([(x, h - 350), (x, h - 80)], fill=(20, 30, 45, 230), width=8)
        draw.line([(x, h - 350), (x, h - 80)], fill=(*teal, 100), width=2)
        fy = int((h - 80) - val * 270)
        draw.rectangle([x - 28, fy - 14, x + 28, fy + 14], fill=(15, 23, 42, 255), outline=(*teal, 240), width=2)
        draw.line([x - 20, fy, x + 20, fy], fill=(*amber, 255), width=2)
        
    cx, cy = w // 2, h // 2 - 120
    radius = 180
    for i in range(10):
        angle = i * (2 * math.pi / 10)
        dx = int(cx + radius * math.cos(angle))
        dy = int(cy + radius * math.sin(angle) * 0.6)
        draw.ellipse([dx - 18, dy - 18, dx + 18, dy + 18], fill=(10, 20, 30, 220), outline=(*teal, 220), width=2)
        draw.ellipse([dx - 6, dy - 6, dx + 6, dy + 6], fill=(*amber, 240))
        
    for x in range(cx - 100, cx + 101, 4):
        dist = abs(x - cx)
        amp = (1.0 - dist / 100.0) * 35 * math.sin(x * 0.2)
        draw.line([(x, cy - int(amp)), (x, cy + int(amp))], fill=(*teal, 220), width=2)
        
    draw.ellipse([w//2 - 25, h - 50, w//2 + 25, h - 20], fill=(*amber, 220))
    draw.line([(w//2, h - 35), (w//2, h)], fill=(*teal, 255), width=6)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.7))
    return Image.alpha_composite(img, overlay)

# K12: Glowing teal rail curving through deep space with Orb riding it
def gen_k12():
    img = create_base()
    img = add_fog(img, teal, 0.15)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    rail_pts = []
    for t in np.linspace(0, 1, 80):
        rx = int(w * 0.1 + t * w * 0.85 + math.sin(t * 3.14) * 120)
        ry = int(h * 0.85 - t * h * 0.65)
        rail_pts.append((rx, ry))
    
    for i in range(len(rail_pts)-1):
        draw.line([rail_pts[i], rail_pts[i+1]], fill=(*teal, 220), width=4)
        draw.line([(rail_pts[i][0], rail_pts[i][1]+4), (rail_pts[i+1][0], rail_pts[i+1][1]+4)], fill=(*teal, 120), width=2)
        
    sx, sy = rail_pts[45]
    for gy in range(sy - 100, sy + 101, 15):
        draw.line([(sx - 80, gy), (sx + 80, gy)], fill=(*teal, 90), width=1)
    draw.line([(sx, sy - 110), (sx, sy + 110)], fill=(*teal, 240), width=2)
    
    draw.ellipse([sx + 60, sy - 40, sx + 72, sy - 28], fill=(*crimson, 255))
    draw.line([(sx, sy), (sx + 66, sy - 34)], fill=(*crimson, 180), width=2)
    
    ox, oy = rail_pts[38]
    orb_cut = k01.resize((260, 150)).filter(ImageFilter.GaussianBlur(radius=0.4))
    img.paste(orb_cut, (ox - 130, oy - 75), orb_cut)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K13: Colossal mechanical gate with green stamp glow
def gen_k13():
    img = create_base()
    img = add_fog(img, teal, 0.16)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    gx1, gx2 = w // 2 - 260, w // 2 + 260
    draw.rectangle([gx1 - 60, 100, gx1 + 60, h - 150], fill=(12, 18, 28, 255), outline=(*teal, 140), width=3)
    draw.rectangle([gx2 - 60, 100, gx2 + 60, h - 150], fill=(12, 18, 28, 255), outline=(*teal, 140), width=3)
    
    draw.rectangle([gx1 - 80, 80, gx2 + 80, 190], fill=(15, 22, 35, 255), outline=(*teal, 180), width=3)
    
    draw.rectangle([gx1 + 60, 190, gx2 - 60, 360], fill=(*green, 40), outline=(*green, 240), width=4)
    draw.line([(gx1 + 60, 275), (gx2 - 60, 275)], fill=(*green, 255), width=3)
    
    px = w // 2 - 120
    py = h - 180
    draw.rectangle([px - 40, py, px + 40, h - 120], fill=(18, 25, 38, 255), outline=(*amber, 180), width=2)
    draw.ellipse([px - 8, py - 6, px + 8, py + 6], fill=(*amber, 255))
    draw.ellipse([px - 14, py - 45, px - 2, py - 33], fill=(8, 12, 18, 255))
    draw.polygon([(px - 16, py - 32), (px, py - 32), (px + 4, py - 10), (px - 20, py - 10)], fill=(8, 12, 18, 255))
    
    orb_cut = k01.resize((240, 135)).filter(ImageFilter.GaussianBlur(radius=0.4))
    img.paste(orb_cut, (w // 2 - 120, 340), orb_cut)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K14: Ladder of 4 glowing rungs, Orb stopped at 3rd amber rung
def gen_k14():
    img = create_base()
    img = add_fog(img, teal, 0.15)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    lx1, lx2 = w // 2 - 150, w // 2 + 150
    draw.line([(lx1, 150), (lx1, h - 150)], fill=(*teal, 180), width=4)
    draw.line([(lx2, 150), (lx2, h - 150)], fill=(*teal, 180), width=4)
    
    rungs = [
        (h - 220, green, 'A0'),
        (h - 380, green, 'A1'),
        (h - 540, amber, 'A2'),
        (h - 700, (60, 80, 110), 'A3')
    ]
    for ry, col, label in rungs:
        draw.line([(lx1, ry), (lx2, ry)], fill=(*col, 240), width=6)
        draw.ellipse([lx1-8, ry-8, lx1+8, ry+8], fill=(*col, 255))
        draw.ellipse([lx2-8, ry-8, lx2+8, ry+8], fill=(*col, 255))
        
    lock_y = h - 540
    draw.rectangle([w//2 - 20, lock_y - 25, w//2 + 20, lock_y + 15], fill=(*amber, 220), outline=(255, 255, 255, 200), width=2)
    draw.arc([w//2 - 14, lock_y - 42, w//2 + 14, lock_y - 20], start=180, end=360, fill=(*amber, 255), width=4)
    
    kx, ky = w // 2 + 70, lock_y - 10
    draw.polygon([(kx, ky-6), (kx+25, ky-6), (kx+25, ky+6), (kx, ky+6)], fill=(*green, 255))
    draw.ellipse([kx+20, ky-10, kx+36, ky+10], outline=(*green, 255), width=3)
    
    orb_cut = k01.resize((220, 125)).filter(ImageFilter.GaussianBlur(radius=0.4))
    img.paste(orb_cut, (w // 2 - 110, lock_y - 120), orb_cut)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K15: Massive refractive glass slab floating in void
def gen_k15():
    img = create_base()
    img = add_fog(img, teal, 0.12)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    sx1, sy1 = w // 2 - 380, h // 2 - 220
    sx2, sy2 = w // 2 + 380, h // 2 + 220
    draw.rectangle([sx1, sy1, sx2, sy2], fill=(10, 16, 26, 230), outline=(*teal, 220), width=3)
    draw.line([(sx1 + 40, sy1 + 10), (sx1 + 120, sy2 - 10)], fill=(255, 255, 255, 45), width=2)
    draw.line([(sx1 + 60, sy1 + 10), (sx1 + 140, sy2 - 10)], fill=(*teal, 60), width=4)
    
    for dy in range(0, 50, 8):
        draw.ellipse([w//2 - 420 - dy*4, sy2 - 10 + dy, w//2 + 420 + dy*4, sy2 + 30 + dy*2], 
                     outline=(*crimson, max(10, 200 - dy*4)), width=2)
    draw.line([(sx1 - 20, sy2), (sx2 + 20, sy2)], fill=(*crimson, 255), width=4)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K16: Long chain of glowing glass hexagonal blocks
def gen_k16():
    img = create_base()
    img = add_fog(img, teal, 0.14)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    chain_x = np.linspace(w * 0.1, w * 0.9, 7)
    cy = h // 2
    for i, x in enumerate(chain_x):
        r = int(55 - abs(i - 3) * 6)
        if i == 3:
            for _ in range(16):
                ang = np.random.uniform(0, 2*np.pi)
                dist = np.random.uniform(10, 80)
                px = int(x + dist * math.cos(ang))
                py = int(cy + dist * math.sin(ang))
                draw.polygon([(px-8, py-5), (px+8, py), (px-2, py+7)], fill=(*crimson, 240))
            for sw in [40, 80, 130]:
                draw.ellipse([x - sw, cy - sw//2, x + sw, cy + sw//2], outline=(*crimson, 180), width=3)
        else:
            hex_pts = []
            for a in range(6):
                ha = a * math.pi / 3
                hex_pts.append((int(x + r * math.cos(ha)), int(cy + r * math.sin(ha))))
            col = teal if i < 3 else (200, 50, 70)
            draw.polygon(hex_pts, fill=(12, 18, 28, 230), outline=(*col, 240), width=2)
            
    draw.line([(w * 0.1, cy), (w * 0.9, cy)], fill=(*teal, 100), width=2)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K17: Tilted glass operator console floating in space
def gen_k17():
    img = create_base()
    img = add_fog(img, teal, 0.14)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    for row in range(3):
        for col in range(8):
            px = 200 + col * 200
            py = 120 + row * 140
            draw.rectangle([px-30, py-50, px+30, py+50], fill=(8, 12, 18, 220), outline=(20, 35, 50, 180), width=1)
            
    c_pts = [(w//2 - 320, h - 380), (w//2 + 320, h - 380), (w//2 + 240, h - 80), (w//2 - 240, h - 80)]
    draw.polygon(c_pts, fill=(10, 16, 28, 245), outline=(*teal, 220), width=3)
    
    for ox in [-160, 0, 160]:
        draw.rectangle([w//2 + ox - 65, h - 340, w//2 + ox + 65, h - 220], fill=(16, 25, 40, 240), outline=(*teal, 120), width=1)
        
    bx, by = w // 2, h - 145
    draw.ellipse([bx - 32, by - 24, bx + 32, by + 24], fill=(*crimson, 255), outline=(255, 255, 255, 220), width=2)
    draw.ellipse([bx - 42, by - 32, bx + 42, by + 32], outline=(*crimson, 150), width=3)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K18: Extreme close view of bright empty rectangular glass screen
def gen_k18():
    img = create_base()
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    draw.rectangle([0, 0, w, h], fill=(8, 11, 18, 255))
    
    sx1, sy1 = w // 2 - 580, h // 2 - 340
    sx2, sy2 = w // 2 + 580, h // 2 + 340
    
    draw.rectangle([sx1 - 18, sy1 - 18, sx2 + 18, sy2 + 18], fill=(14, 20, 32, 255), outline=(*teal, 160), width=2)
    draw.rectangle([sx1, sy1, sx2, sy2], fill=(18, 28, 44, 255), outline=(*teal, 240), width=3)
    
    draw.line([(sx1 + 40, sy1), (sx1 + 240, sy2)], fill=(255, 255, 255, 30), width=4)
    
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.6))
    return Image.alpha_composite(img, overlay)

# K19: Orb centered, surrounded by exactly 37 glowing satellite points
def gen_k19():
    img = k01.copy()
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx, cy = w // 2, h // 2
    
    for r in [280, 380, 460]:
        draw.ellipse([cx - r, cy - int(r * 0.45), cx + r, cy + int(r * 0.45)], outline=(*teal, 60), width=1)
        
    total_pts = 37
    for i in range(total_pts):
        angle = i * (2 * math.pi / total_pts)
        r = 280 if i % 3 == 0 else (380 if i % 3 == 1 else 460)
        px = int(cx + r * math.cos(angle))
        py = int(cy + r * math.sin(angle) * 0.45)
        draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(*teal, 255))
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], outline=(*amber, 180), width=1)
        
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.6))
    return Image.alpha_composite(img, overlay)

# K20a: Pulled-back constellation view: 7 stations forming bird silhouette
def gen_k20a():
    img = create_base()
    img = add_fog(img, teal, 0.16)
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    cx, cy = w // 2, h // 2
    stations = [
        (cx - 180, cy + 40),
        (cx - 70, cy - 60),
        (cx, cy - 120),
        (cx + 70, cy - 60),
        (cx + 180, cy + 40),
        (cx, cy + 20),
        (cx, cy + 140)
    ]
    
    links = [(0, 1), (1, 2), (2, 3), (3, 4), (1, 5), (3, 5), (5, 6)]
    for u, v in links:
        draw.line([stations[u], stations[v]], fill=(*teal, 180), width=3)
        draw.line([stations[u], stations[v]], fill=(255, 255, 255, 120), width=1)
        
    for sx, sy in stations:
        draw.ellipse([sx - 14, sy - 14, sx + 14, sy + 14], fill=(*teal, 240), outline=(*amber, 255), width=2)
        draw.ellipse([sx - 28, sy - 28, sx + 28, sy + 28], outline=(*teal, 100), width=2)
        
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.8))
    return Image.alpha_composite(img, overlay)

# K20: LIGHT THEME - soft sunrise gradient, warm off-white, deep teal bird
def gen_k20():
    bg_light = Image.new('RGBA', (w, h), (245, 247, 242, 255))
    draw_bg = ImageDraw.Draw(bg_light)
    for y in range(h):
        grad = y / h
        r = int(245 + grad * 6)
        g = int(247 - grad * 5)
        b = int(242 - grad * 12)
        draw_bg.line([(0, y), (w, y)], fill=(r, g, b, 255))
        
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    deep_teal = (15, 118, 110)
    cx, cy = w // 2, h // 2
    
    np.random.seed(101)
    for _ in range(4500):
        t = np.random.uniform(-math.pi, math.pi)
        r_scale = np.random.uniform(0.3, 1.0)
        bx = cx + r_scale * (220 * math.sin(t) * (1 - 0.5 * math.cos(t)))
        by = cy + r_scale * (-160 * math.cos(t) + 60 * math.sin(2*t))
        px = int(bx + np.random.normal(0, 6))
        py = int(by + np.random.normal(0, 6))
        alpha = int(np.random.uniform(90, 240))
        draw.ellipse([px-2, py-2, px+2, py+2], fill=(*deep_teal, alpha))
        
    for _ in range(800):
        px = int(cx + np.random.normal(0, 45))
        py = int(cy + np.random.normal(0, 35))
        draw.ellipse([px-1, py-1, px+1, py+1], fill=(230, 160, 40, int(np.random.uniform(80, 200))))
        
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.6))
    return Image.alpha_composite(bg_light, overlay)

generators = {
    'k08': (gen_k08, 8),
    'k09': (gen_k09, 9),
    'k10': (gen_k10, 10),
    'k11': (gen_k11, 11),
    'k12': (gen_k12, 12),
    'k13': (gen_k13, 13),
    'k14': (gen_k14, 14),
    'k15': (gen_k15, 15),
    'k16': (gen_k16, 16),
    'k17': (gen_k17, 17),
    'k18': (gen_k18, 18),
    'k19': (gen_k19, 19),
    'k20a': (gen_k20a, None),
    'k20': (gen_k20, 20),
}

for name, (gen, s_num) in generators.items():
    res = gen().convert('RGB')
    res.save(os.path.join(keyframes_dir, f'{name}.jpg'), quality=95)
    res.save(os.path.join(posters_dir, f'{name}_poster.webp'), 'WEBP', quality=90)
    if s_num is not None:
        res.save(os.path.join(posters_dir, f's{s_num:02d}_poster.webp'), 'WEBP', quality=90)
    print(f'Rendered {name} successfully!')

print('ALL 21 KEYFRAMES COMPLETED!')
