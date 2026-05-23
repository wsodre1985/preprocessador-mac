"""
test_run.py
===========
Script de teste do pipeline de pré-processamento PJe Cível.
Processa o Processo_pje.pdf e gera TXT + DOCX, reportando progresso no terminal.
"""
import os
import sys
import time

dir_atual = os.path.dirname(os.path.abspath(__file__))
if dir_atual not in sys.path:
    sys.path.append(dir_atual)

try:
    import preprocessar_gui
    import md_to_docx
    print("[+] Módulos importados com sucesso.")
except Exception as e:
    print(f"[!] Erro ao importar módulos: {e}")
    sys.exit(1)

# Reportar disponibilidade do Tesseract
if preprocessar_gui._TESSERACT_DISPONIVEL:
    print("[+] Tesseract OCR: DISPONÍVEL — páginas digitalizadas serão transcritas.")
else:
    print("[~] Tesseract OCR: não encontrado — páginas digitalizadas receberão aviso de placeholder.")

def main():
    pdf_path = os.path.join(dir_atual, "Processo_pje.pdf")
    if not os.path.exists(pdf_path):
        print(f"[!] Erro: arquivo não encontrado: {pdf_path}")
        sys.exit(1)

    print(f"\n[-] Processando: {pdf_path}")
    start_time = time.time()

    _last_pct = [0]
    def on_progress(pct):
        if pct - _last_pct[0] >= 5:  # reportar a cada 5%
            _last_pct[0] = pct
            elapsed = time.time() - start_time
            print(f"    {pct:3d}% — {elapsed:.0f}s decorridos")

    try:
        texto = preprocessar_gui.processar_pdf(pdf_path, progress_callback=on_progress)
        elapsed = time.time() - start_time
        tokens = len(texto) // 4
        print(f"\n[-] PDF processado em {elapsed:.1f}s | ~{tokens:,} tokens estimados")

        # Salvar TXT
        caminho_txt = preprocessar_gui.salvar_txt(pdf_path, texto)
        tamanho_kb = os.path.getsize(caminho_txt) // 1024
        print(f"[+] TXT salvo: {caminho_txt}  ({tamanho_kb} KB)")

        # Converter para DOCX
        caminho_docx = caminho_txt.replace("_LIMPO.txt", ".docx")
        md_to_docx.md_to_docx(caminho_txt, caminho_docx)
        tamanho_docx_kb = os.path.getsize(caminho_docx) // 1024
        print(f"[+] DOCX salvo: {caminho_docx}  ({tamanho_docx_kb} KB)")

        # Mostrar primeiras 60 linhas (índice)
        print("\n=== INÍCIO DO ÍNDICE ===")
        for linha in texto.splitlines()[:60]:
            try:
                print(linha)
            except UnicodeEncodeError:
                print(linha.encode("ascii", errors="replace").decode("ascii"))
        print("=== FIM DO ÍNDICE ===\n")

        print("[+] Teste concluído com sucesso!")

    except Exception:
        import traceback
        print("[!] Erro durante o processamento:")
        traceback.print_exc()

if __name__ == "__main__":
    main()
