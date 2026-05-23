import os
import sys
from PIL import Image

try:
    from paddleocr import PaddleOCR
    import fitz  # PyMuPDF
except ImportError as e:
    print(f"Erro de importação: {e}")
    print("Certifique-se de que instalou os requisitos: pip install paddlepaddle numpy paddleocr pymupdf")
    sys.exit(1)

def test_paddle(pdf_path, page_number=0):
    print(f"--- TESTANDO PADDLEOCR NA PÁGINA {page_number + 1} ---")
    
    # 1. Carregar o PDF e extrair a página como imagem
    print("1. Convertendo página do PDF para imagem...", flush=True)
    try:
        doc = fitz.open(pdf_path)
        page = doc.load_page(page_number)
        
        # Resolução boa para OCR (DPI 200)
        zoom = 200 / 72
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        
        # Salva img temporária pois o Paddle usa path ou ndarray CV2
        temp_img_path = "temp_paddle_test.png"
        pix.save(temp_img_path)
    except Exception as e:
        print(f"Erro ao lidar com PDF: {e}")
        return

    # 2. Iniciar PaddleOCR
    print("2. Iniciando modelo PaddleOCR (isso pode demorar na primeira vez para baixar os pesos)...", flush=True)
    # lang='pt' para português. use_angle_cls=True tenta corrigir ângulos rotacionados
    ocr = PaddleOCR(use_angle_cls=True, lang='pt', show_log=False)
    
    # 3. Executar o OCR
    print("3. Executando reconhecimento...", flush=True)
    result = ocr.ocr(temp_img_path, cls=True)
    
    # 4. Processar e imprimir o texto
    print("\n" + "="*40)
    print("RESULTADO DO PADDLEOCR:")
    print("="*40 + "\n")
    
    texto_extraido = []
    # O resultado pode vir com multiplas caixas (bounding boxes)
    for idx in range(len(result)):
        res = result[idx]
        if res is not None:
             for line in res:
                 # line[1][0] contém a string de texto. line[1][1] é o nível de confiança
                 texto = line[1][0]
                 texto_extraido.append(texto)
                 
    texto_final = "\n".join(texto_extraido)
    print(texto_final)
    
    print("\n" + "="*40)
    
    # Salvar em TXT para avaliar
    out_path = "resultado_paddle_teste.txt"
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(texto_final)
    print(f"Salvo uma cópia em {out_path} na pasta atual.")

    # Limpeza
    if os.path.exists(temp_img_path):
        os.remove(temp_img_path)

if __name__ == "__main__":
    if len(sys.argv) < 2:
         print("Uso: python test_paddle.py <caminho_do_pdf> [numero_da_pagina_iniciando_em_0]")
         sys.exit(1)
         
    pdf_path = sys.argv[1]
    page_num = 0
    if len(sys.argv) > 2:
         page_num = int(sys.argv[2])
         
    test_paddle(pdf_path, page_num)
