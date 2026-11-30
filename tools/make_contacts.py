import sys, time, os
sys.path.insert(0, "vendor")
sys.path.insert(0, ".")
from game.art import THEMES, build_atlas, ATLAS
from PIL import Image
t0=time.time()
for i, th in enumerate(THEMES):
    a=build_atlas(th, force=True)
    print(th["key"], a.image.size, len(a.rects), round(time.time()-t0,2))
# contact sheet of all tiles
a=build_atlas(THEMES[0])
sheet=Image.new("RGBA",(ATLAS,ATLAS),(30,30,40,255))
sheet.alpha_composite(a.image)
sheet.resize((768,768)).save("assets/contact_rose.png")
a=build_atlas(THEMES[1]); a.image.resize((768,768)).save("assets/contact_star.png")
a=build_atlas(THEMES[2]); a.image.resize((768,768)).save("assets/contact_candy.png")
print("done", round(time.time()-t0,2))
