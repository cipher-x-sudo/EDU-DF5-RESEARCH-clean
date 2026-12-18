# usage: python -W ignore work/render.py PDF OUTPNG [cols]  -- contact sheet of all pages
import sys, fitz
d=fitz.open(sys.argv[1]); c=int(sys.argv[3]) if len(sys.argv)>3 else 3
W,H=d[0].rect.width,d[0].rect.height; rows=(len(d)+c-1)//c
o=fitz.open(); pg=o.new_page(width=W*c,height=H*rows)
for i in range(len(d)):
    r=fitz.Rect((i%c)*W,(i//c)*H,(i%c+1)*W,(i//c+1)*H); pg.show_pdf_page(r,d,i); pg.draw_rect(r,color=(1,0,0))
pg.get_pixmap(dpi=int(sys.argv[4]) if len(sys.argv)>4 else 55).save(sys.argv[2])
