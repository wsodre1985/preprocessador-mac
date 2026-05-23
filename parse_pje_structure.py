import fitz
import re

def test_parse_pje(pdf_path):
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    
    # 1. Parsear as páginas de índice (normalmente páginas 1, 2, 3...)
    # Vamos ler as páginas iniciais até encontrar a primeira página que tem o rodapé "Num. <id> - Pág. <pag>"
    # Isso indica que as páginas anteriores eram o índice gerado pelo PJE.
    
    index_text = ""
    start_doc_page = 0
    
    for i in range(total_pages):
        page = doc.load_page(i)
        text = page.get_text()
        
        # Verificar se tem o rodapé do PJE
        if re.search(r"Num\.\s*\d+\s*-\s*Pág\.\s*\d+", text):
            start_doc_page = i
            break
        else:
            index_text += text + "\n"
            
    print(f"Páginas de índice detectadas: 1 a {start_doc_page}")
    
    # Vamos extrair os documentos do index_text
    # O formato no texto costuma ser:
    # <ID>
    # <DATA ASSINATURA>
    # <MOVIMENTO>
    # <DOCUMENTO_NOME>
    # <DOCUMENTO_TIPO>
    
    # Vamos tentar capturar com regex.
    # Exemplo:
    # 196517137
    # 17/03/2026 18:00
    # Sem movimento
    # Certidão de Decurso de Prazo
    # Certidão de Decurso de Prazo
    
    # Regex para encontrar blocos correspondentes:
    # Procuramos por: um número de ID (8 a 11 dígitos), seguido de data/hora, seguido de movimento,
    # e depois os nomes.
    
    pattern = re.compile(
        r"(\b\d{8,11}\b)\s*\n\s*(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2})\s*\n\s*([^\n]+)\s*\n\s*([^\n]+)\s*\n\s*([^\n]+)"
    )
    
    matches = pattern.findall(index_text)
    
    doc_map = {}
    print(f"\nDocumentos mapeados no índice ({len(matches)} encontrados):")
    for match in matches:
        doc_id, doc_date, movement, doc_name, doc_type = match
        # Limpar espaços extras
        doc_id = doc_id.strip()
        doc_name = doc_name.strip()
        doc_type = doc_type.strip()
        doc_map[doc_id] = {
            "nome": doc_name,
            "tipo": doc_type,
            "data": doc_date,
            "paginas_pdf": [] # Páginas físicas do PDF onde este documento aparece
        }
        print(f"ID: {doc_id} | Nome: {doc_name} | Tipo: {doc_type}")
        
    # 2. Varrer as páginas do documento a partir de start_doc_page
    print(f"\nMapeando páginas físicas do PDF a partir da página {start_doc_page + 1}...")
    
    for i in range(start_doc_page, total_pages):
        page = doc.load_page(i)
        text = page.get_text()
        
        # Procurar o ID e a Pág. do documento no rodapé
        match = re.search(r"Num\.\s*(\d+)\s*-\s*Pág\.\s*(\d+)", text)
        if match:
            doc_id = match.group(1)
            doc_pag = int(match.group(2))
            
            if doc_id in doc_map:
                doc_map[doc_id]["paginas_pdf"].append(i + 1)
            else:
                # Caso o ID não esteja no índice (por exemplo, se o regex de índice falhou para este ID)
                doc_map[doc_id] = {
                    "nome": f"Documento ID {doc_id}",
                    "tipo": "Desconhecido",
                    "data": "N/A",
                    "paginas_pdf": [i + 1]
                }
        else:
            # Tentar achar ID por outros métodos (ex: pesquisando números grandes no final da página)
            # Ou simplesmente associar à página anterior se fizer sentido, ou marcar como Sem ID
            pass
            
    # 3. Mostrar o índice gerado
    print("\n" + "="*50)
    print("ÍNDICE RECONSTRUÍDO DO PROCESSO PJE")
    print("="*50)
    
    # Ordenar os documentos pela primeira página física do PDF em que aparecem
    sorted_docs = sorted(
        [d for d in doc_map.items() if d[1]["paginas_pdf"]],
        key=lambda x: x[1]["paginas_pdf"][0]
    )
    
    for doc_id, info in sorted_docs:
        pags = info["paginas_pdf"]
        if pags:
            pags_str = f"pág. {pags[0]}-{pags[-1]}" if len(pags) > 1 else f"pág. {pags[0]}"
            print(f"- {info['nome']} ({info['tipo']})")
            print(f"  ID: {doc_id} | PDF: {pags_str}")
            
    doc.close()

if __name__ == "__main__":
    pdf_path = r"c:\Users\wesle\OneDrive - tjce.jus.br\Área de Trabalho\IA - testes\preprocessamento_pje\Processo_pje.pdf"
    test_parse_pje(pdf_path)
