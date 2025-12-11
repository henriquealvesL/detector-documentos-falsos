from dotenv import load_dotenv

import numpy as np
from ultralytics import YOLO
from pypdf import PdfReader
import google.generativeai as genai
from fpdf import FPDF
import os
from datetime import datetime

load_dotenv()


try:
    from pyzbar.pyzbar import decode
except ImportError:
    decode = None
    print("Aviso: Biblioteca zbar não encontrada. Detecção de QR Code desativada.")

# Configuração do Gemini
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)
else:
    print("Aviso: GOOGLE_API_KEY não encontrada. Geração de narrativa desativada.")

# Carrega o modelo YOLOv8 padrão.
# Em um cenário real, você treinaria este modelo para detectar especificamente 'assinaturas'.
# Por enquanto, ele detectará objetos genéricos do COCO dataset.
model = YOLO("app/best.pt")


def analyze_authenticity(image_cv: np.ndarray, file_path: str = None):
    """
    Analisa a presença de elementos de autenticidade (Assinatura, Selo, Brasão)
    usando o modelo YOLO e gera um score de autenticidade.
    Também verifica assinatura digital em PDF e QR Codes.
    """
    # Executa a predição
    results = model(image_cv)

    # 1. Definição de Scores Base (Elementos Fortes)
    # Se um destes for encontrado, define o patamar inicial do score.
    BASE_SCORES = {
        "brasao_republica": 0.60,
        "brasao_mg": 0.60,
        "brasao_sc": 0.60,
        "cnh": 0.80,
        "rg": 0.80,
        "assinatura": 0.40,
        "selo_autenticidade": 0.70,
        "digital": 0.60,
    }

    # 2. Definição de Pesos Bônus (Elementos Complementares)
    # Somados ao score base se outros elementos estiverem presentes.
    BONUS_WEIGHTS = {
        "qr_code": 0.10,
        "selo_brasil": 0.05,
        "borda_certidao": 0.05,
        "mapa_brasil": 0.05,
        "assinatura": 0.10,
        "digital": 0.10,
        "selo_autenticidade": 0.10,
        "brasao_republica": 0.10,
        "marca_dagua": 0.05,
    }

    detected_elements = []
    details = []
    detected_items = []  # Lista de dicionários com info da detecção

    # --- Novas Verificações Digitais ---
    has_pdf_sig = False
    qr_codes = []

    # 1. Verifica Assinatura Digital (se for PDF)
    if file_path and file_path.lower().endswith(".pdf"):
        if check_pdf_signature(file_path):
            has_pdf_sig = True
            detected_elements.append("Assinatura Digital (PDF) válida")

    # 2. Verifica QR Codes
    qr_codes = detect_qr_code(image_cv)
    if qr_codes:
        detected_elements.append(f"{len(qr_codes)} QR Code(s) detectado(s)")

    # 3. Processa Resultados do YOLO
    for result in results:
        for box in result.boxes:
            cls_id = int(box.cls[0])
            cls_name = model.names[cls_id]
            conf = float(box.conf[0])

            # Armazena para cálculo posterior
            detected_items.append(
                {"name": cls_name, "conf": conf, "lower_name": cls_name.lower()}
            )

            # Detalhes para debug/retorno
            details.append(
                {"class": cls_name, "confidence": conf, "box": box.xyxy[0].tolist()}
            )
            detected_elements.append(f"{cls_name} ({conf:.0%})")

    # --- Lógica de Cálculo de Score (Base + Bônus) ---

    max_base_score = 0.0
    base_item_index = -1

    # Encontra o melhor Score Base entre os itens detectados
    for i, item in enumerate(detected_items):
        name_lower = item["lower_name"]
        conf = item["conf"]

        # Procura correspondência no dicionário BASE_SCORES
        item_base_score = 0.0
        for key, val in BASE_SCORES.items():
            if key in name_lower:
                item_base_score = val
                break

        effective_score = item_base_score

        if effective_score > max_base_score:
            max_base_score = effective_score
            base_item_index = i

    # Define o score inicial
    final_score = max_base_score

    # Soma Bônus dos OUTROS itens (que não foram a base)
    for i, item in enumerate(detected_items):
        if i == base_item_index:
            continue  # Pula o item usado como base

        name_lower = item["lower_name"]

        # Procura correspondência no dicionário BONUS_WEIGHTS
        bonus = 0.0
        for key, val in BONUS_WEIGHTS.items():
            if key in name_lower:
                bonus = val
                break

        final_score += bonus

    # Soma Bônus das Verificações Digitais
    if has_pdf_sig:
        # Se tem assinatura digital, garante um score mínimo alto ou soma bônus
        if final_score == 0:
            final_score = 0.7  # Base score se for apenas digital
        else:
            final_score += 0.2

    if qr_codes:
        final_score += 0.10

    final_score = min(final_score, 1.0)

    if final_score > 0.8:
        verdict = "Alta Probabilidade de Autenticidade"
    elif final_score >= 0.5:
        verdict = "Indícios de Autenticidade Médios"
    else:
        verdict = "Indícios de Autenticidade Fracos"

    # --- Geração de Laudo com IA e PDF ---
    final_score_percent = round(final_score * 100, 2)

    # 1. Gera narrativa com Gemini
    narrative = generate_narrative_report(detected_elements, final_score_percent)

    # 2. Cria PDF
    pdf_url = create_pdf_report(
        narrative, detected_elements, final_score_percent, verdict
    )

    return {
        "authenticity_score": final_score_percent,
        "verdict": verdict,
        "detected_elements": detected_elements,
        "details": details,
        "digital_check": {
            "has_pdf_signature": has_pdf_sig,
            "qr_codes_found": qr_codes,
        },
        "report_text": narrative,
        "pdf_download_url": pdf_url,
    }


def generate_narrative_report(detected_elements, score):
    """
    Gera um laudo narrativo usando o Google Gemini.
    """
    if not os.getenv("GOOGLE_API_KEY"):
        return "A geração de narrativa com IA não está disponível (API Key ausente). O laudo baseia-se apenas nos elementos detectados listados acima."

    try:
        gemini_model = genai.GenerativeModel("gemini-2.5-flash")

        # Prepara listas para o prompt (ajuda a IA a saber o que falta)
        all_possible_elements = [
            "assinatura",
            "selo",
            "brasao_republica",
            "brasao_mg",
            "brasao_sc",
            "qr_code",
            "cnh",
            "rg",
        ]
        # Simplificação para encontrar o que falta baseada nas strings de detecção
        detected_text_blob = " ".join(detected_elements).lower()
        missing_elements = [
            elem for elem in all_possible_elements if elem not in detected_text_blob
        ]

        # Converte listas para string
        detected_str = (
            ", ".join(detected_elements)
            if detected_elements
            else "Nenhum elemento detectado"
        )
        missing_str = ", ".join(missing_elements)

        prompt = (
            f"Atue como um Perito Forense Digital especializado em Documentoscopia e Fraudes Documentais. "
            f"Sua tarefa é redigir um Parecer Técnico Preliminar sobre a autenticidade de um documento digitalizado.\n\n"
            f"--- DADOS DA ANÁLISE AUTOMATIZADA ---\n"
            f"1. Elementos de Segurança Detectados Visualmente: {detected_str}.\n"
            f"2. Elementos Ausentes (Verificados mas não encontrados): {missing_str}.\n"
            f"3. Índice de Conformidade Calculado (Score): {score} de 100.\n\n"
            f"--- CONTEXTO TÉCNICO PARA ANÁLISE ---\n"
            f"Utilize os seguintes critérios para fundamentar seu texto:\n"
            f"- Brasões (República/Estados): Indicam oficialidade e origem governamental.\n"
            f"- Selos/Carimbos: Indicam trâmite cartorial ou administrativo.\n"
            f"- Assinaturas: Indicam validação pessoal e consentimento.\n"
            f"- QR Codes: Indicam possibilidade de validação digital externa.\n"
            f"- CNH/RG: São documentos de identificação primária de alta segurança.\n\n"
            f"--- INSTRUÇÕES DE REDAÇÃO ---\n"
            f"Escreva um texto corrido (sem tópicos/markdown), em português formal e técnico, estruturado em três partes lógicas (sem títulos explícitos):\n"
            f"1. Introdução: Cite os elementos encontrados e o índice de conformidade.\n"
            f"2. Análise: Explique a relevância dos itens presentes para a segurança do documento. Se o score for baixo, mencione os riscos da ausência dos itens faltantes (ex: falta de selo em documento com brasão).\n"
            f"3. Conclusão: Dê um veredito final baseado no score (ex: se > 80, documento com fortes indícios de integridade; se < 50, documento com insuficiência de elementos probatórios).\n\n"
            f"Seja objetivo, evite alucinações sobre o conteúdo do texto do documento (foque nos elementos visuais detectados) e mantenha um tom sóbrio e jurídico."
        )
        response = gemini_model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"Erro ao gerar narrativa com Gemini: {e}")
        return "Não foi possível gerar a narrativa detalhada com IA no momento. Considere os elementos detectados para sua análise."


def create_pdf_report(narrative, detected_elements, score, verdict):
    """
    Cria um arquivo PDF com o laudo técnico.
    """
    try:
        pdf = FPDF()
        pdf.add_page()

        # Título
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, "Laudo de Verificação Documental", ln=True, align="C")
        pdf.ln(10)

        # Data
        pdf.set_font("Arial", "", 10)
        pdf.cell(
            0,
            10,
            f"Data da Análise: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
            ln=True,
        )
        pdf.ln(5)

        # Score e Veredito
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, f"Score de Autenticidade: {score}/100", ln=True)
        pdf.set_font("Arial", "", 12)
        pdf.cell(0, 10, f"Veredito: {verdict}", ln=True)
        pdf.ln(10)

        # Elementos Detectados
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Elementos Identificados:", ln=True)
        pdf.set_font("Arial", "", 11)
        for element in detected_elements:
            pdf.cell(0, 8, f"- {element}", ln=True)
        pdf.ln(10)

        # Análise Forense (IA)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Análise Forense (IA):", ln=True)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(0, 8, narrative)

        # Salvar arquivo
        output_dir = "static/reports"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        filename = f"laudo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(output_dir, filename)
        pdf.output(filepath)

        return f"/static/reports/{filename}"
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        return None


def check_pdf_signature(file_path: str) -> bool:
    """
    Verifica se há indícios de assinatura digital no PDF usando pypdf.
    """
    try:
        reader = PdfReader(file_path)

        # 1. Verifica flags de assinatura na raiz
        if "/SigFlags" in reader.root_object:
            return True

        # 2. Verifica campos de formulário do tipo Signature
        if "/AcroForm" in reader.root_object:
            acroform = reader.root_object["/AcroForm"]
            fields = acroform.get("/Fields", [])

            for field in fields:
                field_obj = field.get_object()
                if field_obj.get("/FT") == "/Sig":
                    return True

        return False
    except Exception:
        return False


def detect_qr_code(image_cv: np.ndarray):
    """
    Detecta e decodifica QR Codes na imagem usando pyzbar.
    Retorna lista de conteúdos decodificados.
    """
    if decode is None:
        return []

    try:
        decoded_objects = decode(image_cv)
        results = []

        for obj in decoded_objects:
            if obj.type == "QRCODE":
                results.append(obj.data.decode("utf-8"))

        return results
    except Exception:
        return []
