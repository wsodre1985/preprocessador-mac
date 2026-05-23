import fitz

def print_pages_text(pdf_path, pages=[0, 1, 2]):
    doc = fitz.open(pdf_path)
    for p_idx in pages:
        if p_idx < len(doc):
            page = doc.load_page(p_idx)
            text = page.get_text()
            print(f"=== TEXTO DA PÁGINA {p_idx + 1} ===")
            print(text)
            print("="*40)
    doc.close()

if __name__ == "__main__":
    pdf_path = r"c:\Users\wesle\OneDrive - tjce.jus.br\Área de Trabalho\IA - testes\preprocessamento_pje\Processo_pje.pdf"
    print_pages_text(pdf_path)
