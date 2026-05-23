import fitz
import sys
import os

def check_text_quality(text):
    """
    Verifica se o texto extraído parece ser útil ou se é um 'PDF de imagem'.
    """
    if not text.strip():
        return False
    # Se houver muito pouco texto por página (média < 100 caracteres), provavelmente é imagem
    if len(text.strip()) < 100:
        return False
    return True

def extract_pdf_to_text(pdf_path, txt_path):
    print(f"--- Iniciando extração inteligente: {pdf_path} ---", flush=True)
    
    try:
        doc = fitz.open(pdf_path)
        full_text = []
        needs_ocr = False
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text()
            
            if not check_text_quality(text):
                print(f"[!] Página {page_num + 1} parece ser uma imagem ou tem baixa qualidade de texto.")
                needs_ocr = True
            
            full_text.append(f"\n--- PÁGINA {page_num + 1} ---\n")
            full_text.append(text)
            
        # Salva o resultado da extração nativa
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.writelines(full_text)
            
        if needs_ocr:
            print("\n[AVISO] Detectadas páginas que precisam de OCR.")
            print("DICA: Use o AXION-OCR para processar este arquivo para Markdown.")
            # Aqui poderíamos disparar o AXION automaticamente se estiver no PATH:
            # os.system(f"python -m axion_ocr {pdf_path} --output {txt_path.replace('.txt', '.md')}")
        else:
            print(f"Extração nativa concluída com sucesso. {len(doc)} páginas processadas.")
            
    except Exception as e:
        print(f"Erro na extração: {e}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python extract_pdf.py <pdf_path> <txt_path>")
        sys.exit(1)
    extract_pdf_to_text(sys.argv[1], sys.argv[2])
