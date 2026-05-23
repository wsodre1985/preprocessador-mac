"""
preprocessar_gui.py
===================
Pré-processador de PDFs de processos judiciais do sistema PJe (TJCE).
Voltado a processos CÍVEIS. Suporta fila: arraste ou selecione vários PDFs.

VERSÃO 3 — PJe Cível
  • Extração de IDs do rodapé inferior direito ("Num. XXXXXX - Pág. N")
  • Índice automático de peças (Essenciais / Outras / Puladas / Não Localizadas)
  • OCR via Tesseract (opcional — usado apenas se instalado)
  • Geração automática de DOCX formatado
"""

from tkinterdnd2 import TkinterDnD, DND_FILES
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os
import re
import io
import sys
import fitz
from PIL import Image

# ── OCR (Tesseract) — opcional ───────────────────────────────────────────────
# Se o Tesseract não estiver instalado, páginas digitalizadas recebem um aviso
# ao invés de travar o processamento.
_TESSERACT_DISPONIVEL = False
try:
    import pytesseract
    import sys
    
    if sys.platform == "darwin":
        # Caminhos no macOS (dentro do pacote MEIPASS ou Homebrew)
        _CAMINHOS_TESSERACT = [
            os.path.join(getattr(sys, '_MEIPASS', ''), 'tesseract_bin', 'tesseract'),
            "/opt/homebrew/bin/tesseract",
            "/usr/local/bin/tesseract"
        ]
        # Apontar TESSDATA_PREFIX se estiver embutido no MEIPASS
        _tessdata_dir = os.path.join(getattr(sys, '_MEIPASS', ''), 'tesseract_bin', 'tessdata')
        if os.path.exists(_tessdata_dir):
            os.environ["TESSDATA_PREFIX"] = _tessdata_dir
    else:
        _CAMINHOS_TESSERACT = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]

    for _p in _CAMINHOS_TESSERACT:
        if os.path.exists(_p):
            pytesseract.pytesseract.tesseract_cmd = _p
            break
    pytesseract.get_tesseract_version()   # lança exceção se não encontrar
    _TESSERACT_DISPONIVEL = True
except Exception:
    pass  # OCR desabilitado silenciosamente

fitz.TOOLS.mupdf_display_errors(False)

# ── CONFIGURAÇÕES ────────────────────────────────────────────────────────
DPI = 200
MARGEM_DIREITA_CORTE = 50
IDIOMA_OCR = "por"
LIMIAR_DIGITAL = 150
FAIXA_FLS_ALTURA_FRAC = 0.08

# ── Cores (Tema Escuro Moderno - Slate/Indigo) ───────────────────────────
COR_FUNDO      = "#0F172A"  # Slate 900 (fundo geral)
COR_PAINEL     = "#1E293B"  # Slate 800 (paineis e cards)
COR_AZUL       = "#6366F1"  # Indigo 500 (cor primária)
COR_AZUL_HOVER = "#4F46E5"  # Indigo 600 (hover primário)
COR_VERDE      = "#10B981"  # Emerald 500 (sucesso)
COR_TEXTO      = "#F8FAFC"  # Slate 50 (texto principal)
COR_CINZA      = "#94A3B8"  # Slate 400 (texto secundário/cinza)
COR_BORDA      = "#334155"  # Slate 700 (bordas sutis)
COR_DROP_BORDA = "#818CF8"  # Indigo 400 (borda drag-and-drop)
COR_DROP_FUNDO = "#1E1E38"  # Indigo escuro (fundo drag-and-drop)
COR_FILA_PAR   = "#1E293B"  # Fundo da fila (mesmo do painel)
COR_FILA_IMPAR = "#243249"  # Fundo alternado da fila (leve contraste)
COR_OK         = "#10B981"  # Verde sucesso
COR_ERRO       = "#EF4444"  # Rose 500 (erro)
COR_AGUARD     = "#94A3B8"  # Cinza aguardando
COR_PROC       = "#818CF8"  # Indigo claro processando

# ── PADRÕES DE PEÇAS PROCESSUAIS ─────────────────────────────────────────
PADROES_PECAS = [
    ("DECISÃO INICIAL", [
        r"decis[aã]o\s+inicial",
        r"despacho\s+inicial",
        r"recebo\s+a\s+inicial",
        r"defiro\s+a\s+gratuidade",
        r"cite-se\s+a\s+parte",
        r"intime-se\s+a\s+parte\s+r[eé]",
        r"tutela\s+antecipada\s+concedida",
        r"defiro\s+o\s+pedido\s+de\s+tutela",
        r"indefiro\s+o\s+pedido\s+de\s+tutela",
        r"defiro\s+a\s+tutela",
        r"indefiro\s+a\s+tutela",
        r"defiro\s+o\s+pedido\s+de\s+liminar",
        r"indefiro\s+o\s+pedido\s+de\s+liminar",
        r"defiro\s+a\s+liminar",
        r"indefiro\s+a\s+liminar",
        r"decis[aã]o\s*\n\s*trata-se\s+de",
    ]),
    ("SENTENÇA", [
        r"SENTEN[CÇ]A",
        r"JULGO\s+PROCEDENTE",
        r"JULGO\s+IMPROCEDENTE",
        r"extingo\s+o\s+processo",
    ]),
    ("PETIÇÃO INICIAL", [
        r"propor\s+a\s+presente\s+A[CÇ][AÃ]O",
        r"ajuizar\s+a\s+presente\s+A[CÇ][AÃ]O",
        r"vem\s+[aà]\s+presen[cç]a\s+de\s+Vossa\s+Excel[eê]ncia",
        r"vem,\s+respeitosamente,\s+[aà]\s+presen[cç]a",
        r"EXCELENT[IÍ]SSIMO\s+SENHOR\s+DOUTOR\s+JUIZ",
        r"AO\s+JU[IÍ]ZO\s+DA\s+\d+.*VARA",
    ]),
    ("CONTESTAÇÃO", [
        r"CONTESTA[CÇ][AÃ]O",
        r"apresentar\s+(sua\s+)?CONTESTA[CÇ][AÃ]O",
        r"oferecer\s+(sua\s+)?CONTESTA[CÇ][AÃ]O",
        r"pe[cç]a\s+contestat[oó]ria",
    ]),
    ("RÉPLICA", [
        r"R[EÉ]PLICA",
        r"manifesta[cç][aã]o\s+[aà]\s+contesta[cç][aã]o",
        r"r[eé]plica\s+[aà]\s+contesta[cç][aã]o",
        r"impugna[cç][aã]o\s+[aà]\s+contesta[cç][aã]o",
    ]),
    ("DESPACHO DE ESPECIFICAÇÃO DE PROVAS", [
        r"especifiquem\s+(as\s+)?provas",
        r"indiquem\s+(as\s+)?provas",
        r"manifestarem-se\s+sobre\s+as\s+provas",
    ]),
    ("DECISÃO SANEADORA", [
        r"DECIS[AÃ]O\s+SANEADORA",
        r"SANEAMENTO\s+E\s+ORGANIZA[CÇ][AÃ]O",
        r"saneamento\s+do\s+processo",
    ]),
    ("ACÓRDÃO", [
        r"AC[OÓ]RD[AÃ]O",
        r"vistos,\s+relatados\s+e\s+discutidos",
        r"acordam\s+os\s+Desembargadores",
    ]),
    ("RECURSO", [
        r"APELA[CÇ][AÃ]O",
        r"AGRAVO\s+DE\s+INSTRUMENTO",
        r"EMBARGOS\s+DE\s+DECLARA[CÇ][AÃ]O",
        r"RECURSO\s+INOMINADO",
    ]),
    ("ATA DE AUDIÊNCIA", [
        r"ATA\s+DE\s+AUDI[EÊ]NCIA",
        r"TERMO\s+DE\s+AUDI[EÊ]NCIA",
        r"audi[eê]ncia\s+de\s+concilia[cç][aã]o",
    ]),
    ("LAUDO PERICIAL", [
        r"LAUDO\s+PERICIAL",
        r"PARECER\s+T[EÉ]CNICO",
        r"perito\s+judicial",
        r"laudo\s+de\s+vistoria",
    ]),
    ("PROCURAÇÃO / SUBSTABELECIMENTO", [
        r"PROCURA[CÇ][AÃ]O",
        r"SUBSTABELECIMENTO",
        r"instrumento\s+de\s+mandato",
        r"outorga\s+de\s+poderes",
    ]),
]

# ── LÓGICA DE PROCESSAMENTO ──────────────────────────────────────────────

def parse_cronologia_pje(doc):
    """Varre as primeiras páginas do PDF para mapear os IDs e os nomes dos documentos."""
    index_text = ""
    start_doc_page = 0
    total_pages = len(doc)
    
    for i in range(total_pages):
        page = doc.load_page(i)
        text = page.get_text()
        
        # O rodapé "Num. <id> - Pág. <pag>" só aparece nas páginas dos documentos, não no índice
        if re.search(r"Num\.\s*\d+\s*-\s*Pág\.\s*\d+", text):
            start_doc_page = i
            break
        else:
            index_text += text + "\n"
            
    # Abordagem robusta para capturar documentos na tabela cronológica
    first_id_match = re.search(r"\b\d{8,11}\b", index_text)
    header_part = index_text[:first_id_match.start()] if first_id_match else index_text
    tem_movimento = "movimento" in header_part.lower()
    
    matches = list(re.finditer(r"\b\d{8,11}\b", index_text))
    doc_map = {}
    
    for idx, match in enumerate(matches):
        doc_id = match.group(0)
        start_pos = match.start()
        end_pos = matches[idx + 1].start() if idx + 1 < len(matches) else len(index_text)
        
        block_text = index_text[start_pos:end_pos]
        raw_lines = [l.strip() for l in block_text.splitlines() if l.strip()]
        
        first_line = raw_lines[0]
        if first_line.startswith(doc_id):
            first_line = first_line[len(doc_id):].strip()
        raw_lines[0] = first_line
        
        filtered_lines = []
        for line in raw_lines:
            line = re.sub(r"\d{2}/\d{2}/\d{4}", "", line).strip()
            line = re.sub(r"\d{2}:\d{2}", "", line).strip()
            if line:
                filtered_lines.append(line)
                
        if len(filtered_lines) >= 2:
            doc_type = filtered_lines[-1]
            if tem_movimento and len(filtered_lines) >= 3:
                movimento = filtered_lines[0]
                doc_name = " ".join(filtered_lines[1:-1])
            else:
                movimento = "Sem movimento"
                doc_name = " ".join(filtered_lines[:-1])
        elif len(filtered_lines) == 1:
            doc_name = filtered_lines[0]
            doc_type = filtered_lines[0]
            movimento = "Sem movimento"
        else:
            doc_name = f"Documento ID {doc_id}"
            doc_type = "Desconhecido"
            movimento = "Sem movimento"
            
        doc_map[doc_id] = {
            "nome": doc_name,
            "tipo": doc_type,
            "data": "N/A",
            "paginas_pdf": []  # Lista de páginas físicas do PDF (1-indexed)
        }
        
    # Tentar capturar o número do processo (CNJ) na capa/índice
    num_processo = "Desconhecido"
    cnj_match = re.search(r"N[úu]mero:\s*(\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4})", index_text)
    if cnj_match:
        num_processo = cnj_match.group(1)
        
    return doc_map, start_doc_page, num_processo

def extrair_id_pje(page):
    """Extrai o ID do documento e a página do rodapé do PJE."""
    texto = page.get_text()
    match = re.search(r"Num\.\s*(\d+)\s*-\s*Pág\.\s*(\d+)", texto)
    if match:
        return match.group(1), int(match.group(2))
    
    # Se não encontrar no texto completo, varrer blocos perto do rodapé
    for block in page.get_text("blocks"):
        block_text = block[4].strip()
        match = re.search(r"Num\.\s*(\d+)\s*-\s*Pág\.\s*(\d+)", block_text)
        if match:
            return match.group(1), int(match.group(2))
            
    return None, None

def limpar_texto_pje(texto):
    """Limpa textos repetitivos do rodapé/lateral do PJE."""
    if not texto:
        return ""
    linhas = texto.splitlines()
    limpas = []
    for linha in linhas:
        l = linha.lower().strip()
        # Ignorar linhas contendo assinaturas ou URLs do PJE
        if "pje.tjce.jus.br" in l:
            continue
        if "assinado eletronicamente por:" in l or "assinado eletronicamente" in l:
            continue
        if "número do documento:" in l or "numero do documento:" in l:
            continue
        if "este documento foi gerado pelo" in l:
            continue
        if l.startswith("num.") and " - pág." in l:
            continue
        limpas.append(linha)
    return "\n".join(limpas).strip()

def limpar_cabecalhos_comuns(texto):
    """Descarta cabeçalhos repetitivos institucionais do TJCE ou fórum."""
    if not texto:
        return ""
    linhas = texto.splitlines()
    limpas = []
    
    padroes_remover = [
        r"poder\s+judici[aá]rio",
        r"tribunal\s+de\s+justi[cç]a",
        r"f[oó]rum\s+de\s+",
        r"secretaria\s+da\s+",
        r"vara\s+c[ií]vel",
        r"estado\s+do\s+cear[aá]",
        r"e-mail\s*:",
        r"fone\s*:",
    ]
    
    for linha in linhas:
        l = linha.lower().strip()
        remover = False
        for p in padroes_remover:
            if re.search(p, l):
                remover = True
                break
        if remover:
            continue
        limpas.append(linha)
        
    return "\n".join(limpas).strip()

def detectar_tipo_pagina(page):
    """Detecta se página é nativa digital ou digitalizada."""
    texto = page.get_text()
    texto_limpo = limpar_texto_pje(texto)
    num_chars = sum(1 for c in texto_limpo if c.isalnum())
    if num_chars >= LIMIAR_DIGITAL:
        return ("digital", texto)
    else:
        return ("scanned", None)

def pagina_para_imagem(page):
    """Converte página em imagem PIL para OCR."""
    largura = page.rect.width - MARGEM_DIREITA_CORTE
    clip = fitz.Rect(0, 0, largura, page.rect.height)
    mat = fitz.Matrix(DPI / 72, DPI / 72)
    pix = page.get_pixmap(matrix=mat, clip=clip)
    return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

def ocr_pagina(page):
    """Executa OCR na página. Retorna texto extraído ou aviso se Tesseract indisponível."""
    if not _TESSERACT_DISPONIVEL:
        return "[AVISO: página digitalizada — instale o Tesseract para extrair o texto]"
    try:
        img = pagina_para_imagem(page)
        return pytesseract.image_to_string(img, lang=IDIOMA_OCR)
    except Exception as e:
        return f"[AVISO: OCR falhou nesta página — {e}]"

def construir_indice_pje(doc_map, num_processo):
    """Constrói o bloco de ÍNDICE a partir do mapa de documentos do PJE."""
    linhas = ["═" * 59]
    linhas.append(f" ÍNDICE DE PEÇAS — {num_processo}")
    linhas.append("═" * 59)
    
    # Definição de mapeamento para busca de peças essenciais
    essenciais_defs = [
        ("Petição Inicial", ["petição inicial", "inicial"]),
        ("Decisão Inicial", ["decisão inicial", "despacho inicial", "recebimento da inicial", "tutela", "liminar"]),
        ("Contestação", ["contestação", "defesa", "peça de defesa"]),
        ("Réplica", ["réplica", "impugnação à contestação", "manifestação do autor"]),
        ("Despacho de Especificação de Provas", ["especificação de provas", "especifiquem provas"]),
        ("Decisão Saneadora (Saneamento)", ["decisão saneadora", "saneamento", "saneamento e organização"]),
        ("Sentença Parcial", ["sentença parcial", "decisão parcial de mérito"]),
        ("Certidão de Decurso de Prazo", ["certidão de decurso de prazo", "certidão de decurso"]),
        ("Ata de Audiência", ["ata de audiência", "termo de audiência"]),
        ("Memoriais", ["memoriais", "alegações finais", "razões finais"])
    ]
    
    essenciais_encontrados = {}
    outras_lidas = []
    pecas_puladas = []
    
    for doc_id, info in doc_map.items():
        nome_doc = info["nome"].lower()
        tipo_doc = info["tipo"].lower()
        pags = info["paginas_pdf"]
        
        # Verificar se foi pulado (economia de tokens)
        se_pulado = any(x in nome_doc or x in tipo_doc for x in ["substabelecimento", "carta de preposição", "preposição"])
        if se_pulado:
            pecas_puladas.append((info["nome"], doc_id))
            continue
            
        # Classificar como essencial
        classificado_como_essencial = False
        for label, padroes in essenciais_defs:
            match_found = False
            for p in padroes:
                if p == "inicial":
                    # Evitar correspondência parcial com "decisão inicial" ou "despacho inicial"
                    if nome_doc == "inicial" or tipo_doc == "inicial":
                        match_found = True
                        break
                elif p in nome_doc or p in tipo_doc:
                    match_found = True
                    break
            
            if match_found:
                lbl_final = label
                if label == "Memoriais":
                    if "autor" in nome_doc or "requerente" in nome_doc:
                        lbl_final = "Memoriais do Autor"
                    elif "réu" in nome_doc or "requerido" in nome_doc:
                        lbl_final = "Memoriais do Réu"
                
                essenciais_encontrados.setdefault(lbl_final, []).append((info["nome"], doc_id, pags))
                classificado_como_essencial = True
                break
                
        if not classificado_como_essencial:
            outras_lidas.append((info["nome"], doc_id, pags))
            
    # Escrever PEÇAS ESSENCIAIS
    linhas.append(" PEÇAS ESSENCIAIS")
    linhas.append(" ─────────────────")
    idx_essencial = 1
    
    for label, _ in essenciais_defs:
        chaves_busca = [label]
        if label == "Memoriais":
            chaves_busca = ["Memoriais do Autor", "Memoriais do Réu", "Memoriais"]
            
        encontrou_qualquer = False
        for ch in chaves_busca:
            if ch in essenciais_encontrados:
                for nome, doc_id, pags in essenciais_encontrados[ch]:
                    encontrou_qualquer = True
                    pags_str = f" [pág. {pags[0]}-{pags[-1]}]" if pags else " [não paginado]"
                    linhas.append(f" {idx_essencial:02d}. {ch} (ID {doc_id}){pags_str}")
                    idx_essencial += 1
                    
    # Escrever OUTRAS PEÇAS LIDAS
    linhas.append("")
    linhas.append(" OUTRAS PEÇAS LIDAS")
    linhas.append(" ─────────────────")
    for nome, doc_id, pags in outras_lidas:
        pags_str = f" [pág. {pags[0]}-{pags[-1]}]" if pags else " [não paginado]"
        linhas.append(f" {idx_essencial:02d}. {nome} (ID {doc_id}){pags_str}")
        idx_essencial += 1
        
    # Escrever PEÇAS PULADAS (economia de tokens)
    linhas.append("")
    linhas.append(" PEÇAS PULADAS (economia de tokens)")
    linhas.append(" ─────────────────")
    if pecas_puladas:
        for nome, doc_id in pecas_puladas:
            linhas.append(f" — {nome} (ID {doc_id})")
    else:
        linhas.append(" —")
        
    # Escrever NÃO LOCALIZADAS
    linhas.append("")
    linhas.append(" NÃO LOCALIZADAS")
    linhas.append(" ─────────────────")
    essenciais_reais = [
        "Petição Inicial", "Decisão Inicial", "Contestação", "Réplica", 
        "Despacho de Especificação de Provas", "Decisão Saneadora (Saneamento)"
    ]
    ausentes = []
    for label in essenciais_reais:
        if label not in essenciais_encontrados:
            obs = "prazo em curso ou réu revel" if label == "Réplica" else "não proferido"
            if label == "Petição Inicial":
                obs = "obrigatória"
            elif label == "Decisão Inicial":
                obs = "não proferida"
            elif label == "Contestação":
                obs = "réu revel ou prazo em curso"
            ausentes.append(f" — {label}: NÃO ENCONTRADA ({obs})")
            
    if ausentes:
        linhas.extend(ausentes)
    else:
        linhas.append(" —")
        
    linhas.append("")
    linhas.append("═" * 59)
    linhas.append("")
    
    return "\n".join(linhas)

def processar_pdf(caminho_pdf, progress_callback=None):
    """Processa PDF PJe com detecção híbrida e retorna texto limpo com índice.
    
    Args:
        caminho_pdf: Caminho absoluto para o arquivo PDF.
        progress_callback: função opcional chamada com (pagina_atual, total_paginas)
                           para atualizar barra de progresso na GUI.
    Returns:
        String com o texto completo (índice + blocos de conteúdo).
    """
    doc = fitz.open(caminho_pdf)
    total = len(doc)

    # Ler a cronologia/índice do PJE nas páginas iniciais
    doc_map, start_doc_page, num_processo = parse_cronologia_pje(doc)
    
    blocos = []
    ultimo_doc_id = None
    ultimo_pag_num = 0
    paginas_processadas = 0
    total_a_processar = total - start_doc_page

    for i in range(start_doc_page, total):
        page = doc.load_page(i)
        tipo, texto_digital = detectar_tipo_pagina(page)
        
        # Extrair ID do documento e página do PJE do rodapé
        doc_id, pag_num = extrair_id_pje(page)
        
        # Herança de ID por aproximação quando rodapé não é detectado
        if not doc_id:
            if ultimo_doc_id:
                doc_id = ultimo_doc_id
                pag_num = ultimo_pag_num + 1
            else:
                doc_id = "Sem_ID"
                pag_num = i + 1
                
        if doc_id != "Sem_ID":
            ultimo_doc_id = doc_id
            ultimo_pag_num = pag_num
            
        if doc_id not in doc_map and doc_id != "Sem_ID":
            doc_map[doc_id] = {
                "nome": f"Documento ID {doc_id}",
                "tipo": "Desconhecido",
                "data": "N/A",
                "paginas_pdf": []
            }
            
        if doc_id in doc_map:
            doc_map[doc_id]["paginas_pdf"].append(i + 1)
            
        # Filtrar substabelecimentos e preposições (economia de tokens)
        se_pulado = False
        if doc_id in doc_map:
            nome_doc = doc_map[doc_id]["nome"].lower()
            tipo_doc = doc_map[doc_id]["tipo"].lower()
            if any(x in nome_doc or x in tipo_doc
                   for x in ["substabelecimento", "carta de preposição", "preposição"]):
                se_pulado = True

        if se_pulado:
            texto_final = "[Conteúdo omitido — substabelecimento/preposição]"
        else:
            if tipo == "digital":
                texto_final = limpar_texto_pje(texto_digital)
            else:
                # Página digitalizada: usar OCR se disponível
                texto_ocr = ocr_pagina(page)
                texto_final = limpar_texto_pje(texto_ocr)

            texto_final = limpar_cabecalhos_comuns(texto_final)

        # Classificação heurística pelo conteúdo da primeira página do doc
        nome_atual = doc_map[doc_id]["nome"] if doc_id in doc_map else ""
        tipo_atual = doc_map[doc_id]["tipo"] if doc_id in doc_map else ""
        
        eh_generico = (
            not nome_atual
            or nome_atual.startswith("Documento ID")
            or nome_atual.lower() in ["decisão", "despacho", "petição", "petição (outras)", "desconhecido"]
            or tipo_atual.lower() in ["decisão", "despacho", "petição", "petição (outras)", "desconhecido"]
        )
        
        if eh_generico:
            if pag_num == 1 and texto_final and not se_pulado:
                for rotulo, padroes in PADROES_PECAS:
                    if any(re.search(padrao, texto_final[:1000], re.IGNORECASE)
                           for padrao in padroes):
                        doc_map[doc_id]["nome"] = rotulo
                        doc_map[doc_id]["tipo"] = rotulo
                        break

        if texto_final.strip():
            nome_peca = doc_map[doc_id]["nome"] if doc_id in doc_map else "Sem ID"
            cabecalho = f"[ID: {doc_id} - Pág. {pag_num} (PDF pág. {i + 1})]  ★ {nome_peca}"
            blocos.append(f"{cabecalho}\n{texto_final.strip()}")

        # Atualizar progresso
        paginas_processadas += 1
        if progress_callback and total_a_processar > 0:
            pct = int(paginas_processadas * 100 / total_a_processar)
            progress_callback(pct)

    doc.close()

    indice = construir_indice_pje(doc_map, num_processo)
    corpo = ("\n\n" + "─" * 60 + "\n\n").join(blocos)
    return indice + "\n\n" + corpo

def salvar_txt(caminho_pdf, texto):
    """Salva texto no mesmo diretório do PDF."""
    base = os.path.splitext(caminho_pdf)[0]
    caminho_txt = base + "_LIMPO.txt"
    with open(caminho_txt, "w", encoding="utf-8") as f:
        f.write(texto)
    return caminho_txt

def parse_caminhos_drop(data):
    """Extrai caminhos do evento drag-and-drop."""
    data = data.strip()
    caminhos = []
    i = 0
    while i < len(data):
        if data[i] == "{":
            fim = data.index("}", i)
            caminhos.append(data[i+1:fim])
            i = fim + 1
        elif data[i] == " ":
            i += 1
        else:
            fim = data.find(" ", i)
            if fim == -1:
                fim = len(data)
            caminhos.append(data[i:fim])
            i = fim
    return [c for c in caminhos if c.lower().endswith(".pdf")]

# ── INTERFACE GRÁFICA ────────────────────────────────────────────────────

class App(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pré-processador de Processos PJE (Cível)")
        self.geometry("600x640")
        self.resizable(False, False)
        self.configure(bg=COR_FUNDO)
        
        # Configurar estilos do TTK para a Scrollbar do Tema Escuro
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure("Vertical.TScrollbar", gripcount=0,
                             background=COR_BORDA, darkcolor=COR_PAINEL, lightcolor=COR_PAINEL,
                             troughcolor=COR_FUNDO, bordercolor=COR_BORDA, arrowcolor=COR_CINZA)
        self.style.map("Vertical.TScrollbar",
                       background=[('active', COR_AZUL), ('pressed', COR_AZUL_HOVER)])
        
        self._fila = []
        self._processando = False
        self._construir()
        self._configurar_drop()

    def _construir(self):
        # Botões
        frame_btns = tk.Frame(self, bg=COR_FUNDO)
        frame_btns.pack(side="bottom", padx=28, pady=(8, 14), fill="x")

        self.btn_limpar = tk.Button(frame_btns, text="🧹 Limpar fila",
                                    font=("Segoe UI", 10), bg=COR_PAINEL,
                                    fg=COR_TEXTO, bd=0, relief="flat",
                                    activebackground=COR_BORDA,
                                    activeforeground=COR_TEXTO,
                                    highlightthickness=1,
                                    highlightbackground=COR_BORDA,
                                    cursor="hand2", pady=8,
                                    command=self._limpar_fila)
        self.btn_limpar.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.btn_limpar.bind("<Enter>", lambda e: self.btn_limpar.config(bg=COR_BORDA))
        self.btn_limpar.bind("<Leave>", lambda e: self.btn_limpar.config(bg=COR_PAINEL))

        self.btn = tk.Button(frame_btns, text="⚡ Processar fila",
                             font=("Segoe UI", 10, "bold"),
                             bg=COR_AZUL, fg="white", bd=0, relief="flat",
                             activebackground=COR_AZUL_HOVER,
                             activeforeground="white",
                             cursor="hand2", pady=8,
                             command=self._iniciar_processamento)
        self.btn.pack(side="left", fill="x", expand=True)
        self.btn.bind("<Enter>", lambda e: self.btn.config(bg=COR_AZUL_HOVER))
        self.btn.bind("<Leave>", lambda e: self.btn.config(bg=COR_AZUL))

        # Log
        frame_log = tk.Frame(self, bg=COR_PAINEL, bd=0,
                             highlightbackground=COR_BORDA,
                             highlightthickness=1)
        frame_log.pack(side="bottom", padx=28, pady=(0, 4), fill="x")

        self.txt_log = tk.Text(frame_log, height=4, font=("Consolas", 8),
                               bg="#0A0F1D", fg="#E2E8F0", bd=0,
                               insertbackground="white",
                               state="disabled", wrap="word",
                               padx=8, pady=4)
        self.txt_log.pack(fill="x")

        # Barra de progresso
        frame_prog = tk.Frame(self, bg=COR_FUNDO)
        frame_prog.pack(side="bottom", padx=28, pady=(0, 4), fill="x")

        self.lbl_prog_nome = tk.Label(frame_prog, text="",
                                      font=("Segoe UI", 8), bg=COR_FUNDO,
                                      fg=COR_CINZA)
        self.lbl_prog_nome.pack(anchor="w")

        self.canvas_prog = tk.Canvas(frame_prog, height=8, bg=COR_BORDA,
                                     bd=0, highlightthickness=0)
        self.canvas_prog.pack(fill="x")
        self._barra = self.canvas_prog.create_rectangle(0, 0, 0, 8,
                                                        fill=COR_AZUL, width=0)
        self.lbl_pct = tk.Label(frame_prog, text="",
                                font=("Segoe UI", 8), bg=COR_FUNDO,
                                fg=COR_CINZA)
        self.lbl_pct.pack(anchor="e")

        # Título
        tk.Label(self, text="Pré-processador de Processos PJE (Cível)",
                 font=("Segoe UI", 15, "bold"), bg=COR_FUNDO,
                 fg=COR_TEXTO).pack(side="top", pady=(20, 2))
        tk.Label(self, text="Arraste vários PDFs ou clique para selecionar",
                 font=("Segoe UI", 9), bg=COR_FUNDO,
                 fg=COR_CINZA).pack(side="top", pady=(0, 12))

        # Área de drop
        self.frame_drop = tk.Frame(self, bg=COR_DROP_FUNDO, bd=0,
                                   highlightbackground=COR_DROP_BORDA,
                                   highlightthickness=2, cursor="hand2")
        self.frame_drop.pack(side="top", padx=28, fill="x", ipady=18)

        self.lbl_drop_icone = tk.Label(self.frame_drop, text="📂",
                                       font=("Segoe UI", 26),
                                       bg=COR_DROP_FUNDO, fg=COR_AZUL)
        self.lbl_drop_icone.pack(pady=(10, 2))

        self.lbl_drop = tk.Label(self.frame_drop,
                                 text="Arraste PDFs aqui ou clique para selecionar",
                                 font=("Segoe UI", 10, "bold"),
                                 bg=COR_DROP_FUNDO, fg=COR_AZUL)
        self.lbl_drop.pack(pady=(0, 10))

        for w in (self.frame_drop, self.lbl_drop_icone, self.lbl_drop):
            w.bind("<Button-1>", self._selecionar_arquivos)
            w.bind("<Enter>", lambda e: self._hover_drop(True))
            w.bind("<Leave>", lambda e: self._hover_drop(False))

        # Fila
        tk.Label(self, text="Fila de processamento",
                 font=("Segoe UI", 9, "bold"), bg=COR_FUNDO,
                 fg=COR_CINZA).pack(side="top", anchor="w", padx=28, pady=(14, 2))

        frame_lista = tk.Frame(self, bg=COR_BORDA, bd=0,
                               highlightbackground=COR_BORDA,
                               highlightthickness=1)
        frame_lista.pack(side="top", padx=28, fill="both", expand=True)

        self.canvas_lista = tk.Canvas(frame_lista, bg=COR_PAINEL,
                                      bd=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame_lista, orient="vertical",
                                  style="Vertical.TScrollbar",
                                  command=self.canvas_lista.yview)
        self.canvas_lista.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas_lista.pack(side="left", fill="both", expand=True)

        self.frame_itens = tk.Frame(self.canvas_lista, bg=COR_PAINEL)
        self.canvas_lista.create_window((0, 0), window=self.frame_itens,
                                        anchor="nw")
        self.frame_itens.bind("<Configure>",
                              lambda e: self.canvas_lista.configure(
                                  scrollregion=self.canvas_lista.bbox("all")))

    def _hover_drop(self, ativo):
        cor = "#2E2A5C" if ativo else COR_DROP_FUNDO
        self.frame_drop.config(bg=cor)
        for c in self.frame_drop.winfo_children():
            c.config(bg=cor)

    def _configurar_drop(self):
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self._on_drop)
        self.frame_drop.drop_target_register(DND_FILES)
        self.frame_drop.dnd_bind("<<Drop>>", self._on_drop)

    def _on_drop(self, event):
        caminhos = parse_caminhos_drop(event.data)
        for c in caminhos:
            self._adicionar_arquivo(c)

    def _selecionar_arquivos(self, event=None):
        caminhos = filedialog.askopenfilenames(
            title="Selecionar PDFs do processo",
            filetypes=[("Arquivos PDF", "*.pdf")]
        )
        for c in caminhos:
            self._adicionar_arquivo(c)

    def _adicionar_arquivo(self, caminho):
        if any(item["caminho"] == caminho for item in self._fila):
            return
        item = {"caminho": caminho, "nome": os.path.basename(caminho),
                "status": "aguardando", "tokens": None, "lbl_status": None}
        self._fila.append(item)
        self._renderizar_item(item, len(self._fila) - 1)

    def _renderizar_item(self, item, idx):
        cor_bg = COR_FILA_PAR if idx % 2 == 0 else COR_FILA_IMPAR
        row = tk.Frame(self.frame_itens, bg=cor_bg)
        row.pack(fill="x")

        tk.Label(row, text="📄", font=("Segoe UI", 11),
                 bg=cor_bg, fg=COR_TEXTO).pack(side="left", padx=(8, 4), pady=4)

        nome_curto = item["nome"]
        if len(nome_curto) > 48:
            nome_curto = nome_curto[:45] + "…"
        tk.Label(row, text=nome_curto, font=("Segoe UI", 8),
                 bg=cor_bg, fg=COR_TEXTO, anchor="w").pack(side="left",
                                                            fill="x", expand=True)

        lbl = tk.Label(row, text="⏳ aguardando", font=("Segoe UI", 8),
                       bg=cor_bg, fg=COR_AGUARD, width=18, anchor="e")
        lbl.pack(side="right", padx=8)
        item["lbl_status"] = lbl

    def _atualizar_status(self, item, status, tokens=None):
        lbl = item.get("lbl_status")
        if not lbl:
            return
        if status == "processando":
            lbl.config(text="⚙️ processando…", fg=COR_PROC)
        elif status == "ok":
            txt = f"✅ ~{tokens:,} tokens" if tokens else "✅ concluído"
            lbl.config(text=txt, fg=COR_OK)
        elif status == "erro":
            lbl.config(text="❌ erro", fg=COR_ERRO)

    def _limpar_fila(self):
        if self._processando:
            return
        self._fila.clear()
        for w in self.frame_itens.winfo_children():
            w.destroy()
        self._set_progresso(0)
        self.lbl_prog_nome.config(text="")

    def _log(self, msg):
        self.txt_log.config(state="normal")
        self.txt_log.insert("end", msg + "\n")
        self.txt_log.see("end")
        self.txt_log.config(state="disabled")

    def _set_progresso(self, pct, nome=""):
        self.canvas_prog.update_idletasks()
        largura = self.canvas_prog.winfo_width()
        x = int(largura * pct / 100)
        self.canvas_prog.coords(self._barra, 0, 0, x, 8)
        self.lbl_pct.config(text=f"{pct:.0f}%" if pct > 0 else "")
        if nome:
            self.lbl_prog_nome.config(text=nome)

    def _iniciar_processamento(self):
        if self._processando:
            return
        pendentes = [i for i in self._fila if i["status"] == "aguardando"]
        if not pendentes:
            messagebox.showwarning("Atenção",
                                   "Nenhum arquivo na fila.\nArraste PDFs ou clique em selecionar.")
            return
        self._processando = True
        self.btn.config(state="disabled", text="Processando…", bg=COR_CINZA)
        self.btn_limpar.config(state="disabled")
        threading.Thread(target=self._tarefa_fila, daemon=True).start()

    def _tarefa_fila(self):
        pendentes = [i for i in self._fila if i["status"] == "aguardando"]
        total_arq = len(pendentes)
        for n, item in enumerate(pendentes, 1):
            item["status"] = "processando"
            self.after(0, self._atualizar_status, item, "processando")
            self.after(0, self._log,
                       f"\n[{n}/{total_arq}] Iniciando: {item['nome']}")
            self.after(0, self._set_progresso, 0,
                       f"[{n}/{total_arq}] {item['nome']}")
            
            # Callback de progresso por página — atualiza a barra em tempo real
            def _prog(pct, _item=item, _n=n, _tot=total_arq):
                nome = _item['nome']
                self.after(0, self._set_progresso, pct,
                           f"[{_n}/{_tot}] {nome} — pág. {pct}%")
            
            try:
                texto = processar_pdf(item["caminho"], progress_callback=_prog)
                tokens = len(texto) // 4
                caminho_txt = salvar_txt(item["caminho"], texto)
                
                # Converter automaticamente para DOCX formatado
                self.after(0, self._log, "📄 Gerando versão DOCX...")
                try:
                    dir_atual = os.path.dirname(os.path.abspath(__file__))
                    if dir_atual not in sys.path:
                        sys.path.append(dir_atual)
                    import md_to_docx
                    docx_path = caminho_txt.replace("_LIMPO.txt", ".docx")
                    md_to_docx.md_to_docx(caminho_txt, docx_path)
                    info_docx = " e DOCX"
                except Exception as e_docx:
                    self.after(0, self._log, f"⚠️ Erro ao gerar DOCX: {e_docx}")
                    info_docx = ""

                item["status"] = "ok"
                item["tokens"] = tokens
                self.after(0, self._atualizar_status, item, "ok", tokens)
                self.after(0, self._log,
                           f"✅ Concluído — ~{tokens:,} tokens → TXT{info_docx}")
            except Exception as e:
                item["status"] = "erro"
                self.after(0, self._atualizar_status, item, "erro")
                self.after(0, self._log, f"❌ Erro: {e}")

        self.after(0, self._finalizar)

    def _finalizar(self):
        self._processando = False
        self._set_progresso(100, "Fila concluída")
        ok   = sum(1 for i in self._fila if i["status"] == "ok")
        erro = sum(1 for i in self._fila if i["status"] == "erro")
        self.btn.config(state="normal", text="Processar fila", bg=COR_AZUL)
        self.btn_limpar.config(state="normal")
        msg = f"Processamento concluído!\n\n✅ {ok} arquivo(s) gerado(s)"
        if erro:
            msg += f"\n❌ {erro} erro(s)"
        messagebox.showinfo("Concluído", msg)


if __name__ == "__main__":
    app = App()
    app.mainloop()
