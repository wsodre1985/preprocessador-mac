import os
import sys
import subprocess

def run_workflow(pdf_path):
    filename = os.path.basename(pdf_path).replace('.pdf', '')
    txt_path = f"{filename}.txt"
    docx_path = f"{filename}.docx"
    
    # 1. Tentar extração nativa (Rápida)
    print(f"\n>>> PASSO 1: Extração Nativa ({pdf_path})")
    subprocess.run(["python", "extract_pdf.py", pdf_path, txt_path])
    
    # Verificar se o arquivo TXT existe e tem conteúdo real
    with open(txt_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Se o conteúdo estiver muito "pobre", sugerir OCR
    # (A lógica de aviso já está no extract_pdf.py, mas aqui podemos automatizar)
    
    # 2. Converter para DOCX
    print(f"\n>>> PASSO 2: Convertendo para DOCX")
    subprocess.run(["python", "md_to_docx.py", txt_path, docx_path])
    
    print(f"\n✅ Concluído! Arquivo gerado: {docx_path}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python orchestrator.py <arquivo.pdf>")
    else:
        run_workflow(sys.argv[1])
