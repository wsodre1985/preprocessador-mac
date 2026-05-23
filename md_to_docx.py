import sys
import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def md_to_docx(md_path, docx_path):
    doc = Document()
    
    # Configure default style
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Trebuchet MS'
    font.size = Pt(11.5)

    with open(md_path, 'r', encoding='utf-8') as f:
        text = f.read()

    # Sanitizar caracteres de controle incompatíveis com XML (0x00-0x08, 0x0b, 0x0c, 0x0e-0x1f, 0x7f-0x9f)
    invalid_chars = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]')
    text = invalid_chars.sub('', text)

    lines = text.split('\n')
    
    for line in lines:
        if not line.strip():
            continue
            
        # Pular ou formatar marcadores de página (suporta e-SAJ e PJE)
        if line.startswith('--- PÁGINA') or line.startswith('[ID: '):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            texto_cabecalho = line.replace('---', '').strip()
            run = p.add_run(texto_cabecalho)
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(128, 128, 128) # Cinza
            continue

        if line.startswith('### '):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(line[4:])
            run.bold = True
            run.font.size = Pt(12)
        elif line.startswith('#### '):
            p = doc.add_paragraph()
            run = p.add_run(line[5:])
            run.bold = True
        elif line.startswith('>'):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.5)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            run = p.add_run(line[1:].strip())
        elif line.startswith('---'):
            continue
        elif any(x in line.upper() for x in [
            'JUÍZO DE DIREITO', 'JUIZ DE DIREITO', 'CABEÇALHO', 
            'PETIÇÃO INICIAL', 'CONTESTAÇÃO', 'RÉPLICA', 
            'SENTENÇA', 'DECISÃO', 'DESPACHO', 'LAUDO PERICIAL'
        ]):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(line)
            run.bold = True
        else:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            
            # Melhor regex para negrito e itálico
            # Regex que encontra **bold** ou *italic*
            pattern = re.compile(r'(\*\*.+?\*\*|\*.+?\*)')
            last_pos = 0
            for match in pattern.finditer(line):
                # Texto normal antes do match
                p.add_run(line[last_pos:match.start()])
                
                content = match.group(0)
                if content.startswith('**'):
                    run = p.add_run(content[2:-2])
                    run.bold = True
                else:
                    run = p.add_run(content[1:-1])
                    run.italic = True
                
                last_pos = match.end()
            
            # Texto normal restante
            p.add_run(line[last_pos:])

    doc.save(docx_path)
    print(f"Saved to {docx_path}")

if __name__ == '__main__':
    md_to_docx(sys.argv[1], sys.argv[2])
