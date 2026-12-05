"""Structural checks and rendered page sheets for author visual review."""
from pathlib import Path
import json,re,hashlib
import fitz
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1]
OUT=R/'qa'; OUT.mkdir(exist_ok=True)
d=fitz.open(R/'main.pdf'); aux=(R/'main.aux').read_text(encoding='utf-8'); log=(R/'main.log').read_text(encoding='utf-8',errors='replace')
end=int(re.search(r'\\newlabel\{end-main-content\}\{\{[^}]*\}\{(\d+)\}',aux).group(1))
assert end<=8, f'Main content ends on page {end}'
main_labels=['tab:data','tab:systems','tab:heads','tab:ablation','tab:retention','fig:overlap','fig:minority','fig:effects']
float_pages={k:int(re.search(r'\\newlabel\{'+re.escape(k)+r'\}\{\{[^}]*\}\{(\d+)\}',aux).group(1)) for k in main_labels}
assert max(float_pages.values())<=8, f'Main result floats beyond content limit: {float_pages}'
assert 'Overfull \\hbox' not in log
assert 'undefined citations' not in log and 'undefined references' not in log
text='\n'.join(p.get_text() for p in d)
assert 'Limitations' in text and 'Ethical Considerations' in text
assert not re.search(r'\bTODO\b|\bTBD\b|\?\?',text)
source=(R/'main.tex').read_text(encoding='utf-8')
assert r'\usepackage[review]{acl}' in source
assert 'geometry' not in source and 'setlength' not in source and 'vspace' not in source
assert 'Acknowledgements' not in text
bib=(R/'references.bib').read_text(encoding='utf-8')
keys=set(re.findall(r'@\w+\{([^,]+),',bib))
cites=set(re.findall(r'\\citation\{([^}]+)\}',aux)); cites={k for v in cites for k in v.split(',')}
assert cites<=keys
fonts={}
for p in d:
    for f in p.get_fonts(full=True):
        if f[0] not in fonts:
            info=d.extract_font(f[0]);fonts[f[0]]={'name':f[3],'embedded':bool(info[3])}
assert all(v['embedded'] for v in fonts.values())
pages=[]
for i,p in enumerate(d):
    pix=p.get_pixmap(matrix=fitz.Matrix(1.45,1.45),alpha=False)
    pix.save(OUT/f'page-{i+1:02d}.png')
    img=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
    img.thumbnail((650,925));pages.append(img)
for start in range(0,len(pages),4):
    sheet=Image.new('RGB',(1340,1950),'#e8ebef');draw=ImageDraw.Draw(sheet)
    for j,img in enumerate(pages[start:start+4]):
        x=10+(j%2)*670;y=28+(j//2)*965
        draw.text((x,y-18),f'Page {start+j+1}',fill='#172033');sheet.paste(img,(x,y))
    sheet.save(OUT/f'sheet-{start//4+1}.png')
summary={'pdf_pages':len(d),'main_content_end_page':end,'main_content_within_8_pages':True,
 'main_float_pages':float_pages,
 'paper_size_points':[round(d[0].rect.width,2),round(d[0].rect.height,2)],
 'citation_keys_used':len(cites),'bibliography_entries':len(keys),'unresolved_citations':False,
 'overfull_boxes':False,'all_fonts_embedded':True,'review_mode':True,
 'pdf_sha256':hashlib.sha256((R/'main.pdf').read_bytes()).hexdigest(),
 'visual_review':'Page images generated; inspect sheets separately.',
 'scope':'Format and content consistency checks, not an official ACL compliance certificate.'}
(OUT/'format_check.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
