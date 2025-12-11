import google.generativeai as genai
import os
from dotenv import load_dotenv

# Carrega o .env e configura a API
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

print("Listando modelos disponíveis para sua API Key...")

# Lista todos os modelos
for m in genai.list_models():
    # Verifica se o modelo suporta o método que precisamos ("generateContent")
    if "generateContent" in m.supported_generation_methods:
        print(f"Nome do Modelo: {m.name}")

print("\n...Lista completa.")
