"""Capture the actual native window under Xvfb or an interactive desktop."""
import base64
import io
from pathlib import Path
import tkinter as tk
from PIL import ImageGrab
from studio import Studio

root=tk.Tk()
studio=Studio(root)
root.geometry("1180x740+0+0")
root.update()
root.after(350,root.quit)
root.mainloop()
x,y=root.winfo_rootx(),root.winfo_rooty()
image=ImageGrab.grab((x,y,x+root.winfo_width(),y+root.winfo_height())).convert("RGB")
root.destroy()
output=Path("screenshots")
output.mkdir(exist_ok=True)
image.save(output/"studio.png")
image.thumbnail((800,550))
preview=io.BytesIO()
image.save(preview,format="WEBP",quality=67)
print("STUDIO_PREVIEW="+base64.b64encode(preview.getvalue()).decode())
