import fitz
import re

def classify_pages(pdf_path):
    doc = fitz.open(pdf_path)
    total = len(doc)
    print(f"Total de páginas: {total}")
    
    digital_count = 0
    scanned_count = 0
    
    # Vamos verificar as primeiras 50 páginas
    for i in range(min(50, total)):
        page = doc.load_page(i)
        texto = page.get_text()
        
        # Lógica de limpeza do e-SAJ ou PJE
        # Vamos limpar o texto do rodapé do PJE para ver o texto real
        linhas = texto.splitlines()
        limpas = []
        for linha in linhas:
            l = linha.lower()
            if "pje.tjce.jus.br" in l:
                continue
            if "assinado eletronicamente" in l:
                continue
            if "número do documento" in l or "numero do documento" in l:
                continue
            if "este documento foi gerado pelo" in l:
                continue
            if l.strip().startswith("num.") and "- pág." in l:
                continue
            limpas.append(linha)
        texto_limpo = "\n".join(limpas)
        
        num_chars = sum(1 for c in texto_limpo if c.isalnum())
        tipo = "digital" if num_chars >= 150 else "scanned"
        
        if tipo == "digital":
            digital_count += 1
        else:
            scanned_count += 1
            
        # Pegar os primeiros 100 caracteres e os últimos 100
        bloco_rodape = ""
        # Buscar se há texto com "Num." na página
        match_id = re.search(r"Num\.\s*(\d+)\s*-\s*Pág\.\s*(\d+)", texto)
        if match_id:
            bloco_rodape = match_id.group(0)
            
        print(f"Pág {i+1:3d}: Tipo={tipo:7s} | Chars limpos={num_chars:4d} | Rodapé ID={bloco_rodape}")
        
    doc.close()

if __name__ == "__main__":
    pdf_path = r"c:\Users\wesle\OneDrive - tjce.jus.br\Área de Trabalho\IA - testes\preprocessamento_pje\Processo_pje.pdf"
    classify_pages(pdf_path)
