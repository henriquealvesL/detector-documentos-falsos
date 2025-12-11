from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import os
import uuid
import sys

# Adiciona o diretório do arquivo atual ao sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import processing
import detector

app = FastAPI()

# Monta a pasta static para servir os PDFs gerados
if not os.path.exists("static"):
    os.makedirs("static")
app.mount("/static", StaticFiles(directory="static"), name="static")

origins = [
    "http://localhost:5173",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/analyze/")
async def analyze_document(documento: UploadFile = File(...)):
    temp_dir = "/tmp"
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)

    # Gera caminhos únicos para os arquivos
    path_documento = os.path.join(temp_dir, f"{uuid.uuid4()}_{documento.filename}")

    try:
        # Salva os arquivos temporariamente
        with open(path_documento, "wb") as f:
            f.write(await documento.read())

        # 1. Converte arquivos para imagem PIL
        img_doc_pil = processing.convert_to_image(path_documento, documento.filename)

        if img_doc_pil is None:
            raise HTTPException(
                status_code=400,
                detail="Falha ao converter o documento para imagem.",
            )

        # 2. Converte PIL para OpenCV (numpy array)
        img_doc_cv = processing.convert_pil_to_cv(img_doc_pil)

        # 3. Executa a análise de autenticidade
        resultado_analise = detector.analyze_authenticity(img_doc_cv, path_documento)

        return resultado_analise

    except HTTPException as e:
        raise e
    except Exception as e:
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")
    finally:
        # 4. Remove os arquivos temporários
        if os.path.exists(path_documento):
            os.remove(path_documento)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
