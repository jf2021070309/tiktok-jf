import os
from PIL import Image, ImageDraw

assets_dir = r"C:\Users\Jaimeelias\Documents\Proyectos\tiktok-jf\assets"
os.makedirs(assets_dir, exist_ok=True)
out_png = os.path.join(assets_dir, "player_controls.png")

# Width 900, Height 120, transparent RGBA
w, h = 900, 120
img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

cy = h // 2

# 1. Shuffle (Left, x ~ 100)
sx = 100
draw.line([(sx-15, cy-12), (sx+5, cy+12)], fill=(185, 43, 255, 255), width=4)
draw.line([(sx-15, cy+12), (sx+5, cy-12)], fill=(185, 43, 255, 255), width=4)
draw.polygon([(sx+5, cy-18), (sx+15, cy-12), (sx+5, cy-6)], fill=(185, 43, 255, 255))
draw.polygon([(sx+5, cy+6), (sx+15, cy+12), (sx+5, cy+18)], fill=(185, 43, 255, 255))

# 2. Previous Track (x ~ 280)
px = 280
draw.rectangle([(px-18, cy-14), (px-14, cy+14)], fill=(255, 255, 255, 240))
draw.polygon([(px-12, cy), (px, cy-14), (px, cy+14)], fill=(255, 255, 255, 240))
draw.polygon([(px, cy), (px+12, cy-14), (px+12, cy+14)], fill=(255, 255, 255, 240))

# 3. Pause Button in Glowing Cyan Circle (Center, x = 450)
cx = 450
r = 42
# Outer glow
for gi in range(6, 0, -1):
    draw.ellipse([cx - (r + gi*2), cy - (r + gi*2), cx + (r + gi*2), cy + (r + gi*2)], outline=(0, 229, 255, int(40 / gi)))
# Main circle
draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 229, 255, 255), width=4)
# Pause bars
bar_w, bar_h, gap = 8, 28, 10
draw.rectangle([cx - gap - bar_w, cy - bar_h//2, cx - gap, cy + bar_h//2], fill=(255, 255, 255, 255))
draw.rectangle([cx + gap, cy - bar_h//2, cx + gap + bar_w, cy + bar_h//2], fill=(255, 255, 255, 255))

# 4. Next Track (x ~ 620)
nx = 620
draw.polygon([(nx-12, cy-14), (nx-12, cy+14), (nx, cy)], fill=(255, 255, 255, 240))
draw.polygon([(nx, cy-14), (nx, cy+14), (nx+12, cy)], fill=(255, 255, 255, 240))
draw.rectangle([(nx+14, cy-14), (nx+18, cy+14)], fill=(255, 255, 255, 240))

# 5. Repeat Icon (Right, x ~ 800)
rx = 800
draw.arc([rx-16, cy-16, rx+16, cy+16], start=45, end=315, fill=(0, 229, 255, 255), width=4)
draw.polygon([(rx+12, cy-18), (rx+22, cy-10), (rx+10, cy-6)], fill=(0, 229, 255, 255))

img.save(out_png)
print("CREATED PLAYER CONTROLS ASSET:", out_png)
