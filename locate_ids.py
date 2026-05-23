import fitz
import re

def locate_ids(pdf_path, num_pages=20):
    doc = fitz.open(pdf_path)
    print(f"Total pages: {len(doc)}")
    
    # Vamos pesquisar por ocorrências de "Num." ou números de 8-10 dígitos
    id_pattern = re.compile(r"Num\.\s*(\d+)")
    
    for i in range(num_pages):
        page = doc.load_page(i)
        blocks = page.get_text("blocks")
        w, h = page.rect.width, page.rect.height
        print(f"\n--- Página {i+1} ({w:.1f}x{h:.1f}) ---")
        
        # Encontrar todas as ocorrências de ID na página e suas coordenadas
        found = False
        for b in blocks:
            x0, y0, x1, y1, text, block_no, block_type = b
            text_strip = text.strip().replace("\n", " ")
            # Procurar por "Num. <id>" ou padrão de número grande de ID
            match = id_pattern.search(text_strip)
            match_numeric = re.search(r"\b\d{8,11}\b", text_strip)
            
            if match or match_numeric:
                found = True
                print(f"  Bloco {block_no} em ({x0:.1f}, {y0:.1f}, {x1:.1f}, {y1:.1f}):")
                print(f"    Texto: '{text_strip}'")
                
        if not found:
            print("  Nenhum padrão de ID/Num. encontrado nos blocos de texto nativos.")
            
    doc.close()

if __name__ == "__main__":
    pdf_path = r"c:\Users\wesle\OneDrive - tjce.jus.br\Área de Trabalho\IA - testes\preprocessamento_pje\Processo_pje.pdf"
    locate_ids(pdf_path)
