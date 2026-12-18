# usage: python -W ignore work/render_pages.py PDF PREFIX PER_SHEET COLS DPI -> PREFIX_1.png ...
import sys, fitz
d=fitz.open(sys.argv[1]); per,c,dpi=int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
W,H=d[0].rect.width,d[0].rect.height
for s in range(0,len(d),per):
    idx=list(range(s,min(s+per,len(d)))); rows=(len(idx)+c-1)//c
    o=fitz.open(); pg=o.new_page(width=W*c,height=H*rows)
    for j,i in enumerate(idx):
        r=fitz.Rect((j%c)*W,(j//c)*H,(j%c+1)*W,(j//c+1)*H); pg.show_pdf_page(r,d,i); pg.draw_rect(r,color=(1,0,0))
    pg.get_pixmap(dpi=dpi).save(f"{sys.argv[2]}_{s//per+1}.png")
