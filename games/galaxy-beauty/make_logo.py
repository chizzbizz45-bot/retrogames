# Logo matte for the Galaxy title screen (bright sky, so tools/logo_matte.py does not work).
# Run from games/galaxy-beauty after fetch.py: grabs the frame, writes art/logo_final.png.
import subprocess, os
os.makedirs("art", exist_ok=True); os.makedirs("review", exist_ok=True)
subprocess.run(["ffmpeg","-v","error","-y","-ss","3.0","-i","src/lp4k/lp_6.mp4","-frames:v","1","art/logo_frame.png"],check=True)
import cv2,numpy as np
from PIL import Image
a=cv2.imread("art/logo_frame.png")
hsv=cv2.cvtColor(a,cv2.COLOR_BGR2HSV);h,s,v=[hsv[...,i].astype(int) for i in range(3)]
grey=(s<45)&(v>110)
blue=(h>=100)&(h<=130)
col=(s>110)&(v>110)&~((h>75)&(h<100))&(~blue|(v>215))
m=((grey|col)*255).astype(np.uint8)
box=np.zeros_like(m);box[150:1390,880:2990]=1;m*=box
m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,k,iterations=2)
cnts,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
cnts=[c for c in cnts if cv2.contourArea(c)>5000]
mm=np.zeros_like(m);cv2.drawContours(mm,cnts,-1,255,-1)
mm=cv2.morphologyEx(mm,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31)))
x,y,w,hh=cv2.boundingRect(mm);print(x,y,w,hh)
mm=cv2.GaussianBlur(mm,(0,0),1.5)
p=8;crop=a[y-p:y+hh+p,x-p:x+w+p];al=mm[y-p:y+hh+p,x-p:x+w+p]
cv2.imwrite("art/logo_final.png",np.dstack([crop,al]))
l=Image.open("art/logo_final.png");bg=Image.new("RGBA",l.size,(200,40,40,255));bg.alpha_composite(l);bg.convert("RGB").resize((l.size[0]//2,l.size[1]//2)).save("review/logo_check.jpg")
