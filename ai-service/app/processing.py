import cv2
import numpy as np
from PIL import Image
from pdf2image import convert_from_path


def convert_to_image(file_path: str, filename: str):
    """
    Converte um arquivo (PDF ou imagem) para um objeto de imagem PIL.

    Args:
        file_path (str): O caminho para o arquivo no sistema de arquivos.
        filename (str): O nome original do arquivo para verificar a extensão.

    Returns:
        PIL.Image.Image: O objeto de imagem PIL, ou None se ocorrer um erro.
    """
    try:
        if filename.lower().endswith(".pdf"):
            # Converte o PDF para uma lista de imagens PIL, uma por página
            images = convert_from_path(file_path)
            # Retorna a primeira página se a conversão for bem-sucedida
            return images[0] if images else None
        else:
            # Abre o arquivo de imagem diretamente
            return Image.open(file_path)
    except Exception as e:
        print(f"Erro ao converter o arquivo {filename}: {e}")
        return None


def convert_pil_to_cv(img_pil: Image.Image):
    """
    Converte uma imagem PIL para o formato OpenCV (numpy array BGR).
    """
    # Converte para RGB se tiver canal alpha (RGBA)
    if img_pil.mode == "RGBA":
        img_pil = img_pil.convert("RGB")

    # Converte para array numpy
    numpy_image = np.array(img_pil)

    # Converte de RGB (PIL) para BGR (OpenCV)
    opencv_image = cv2.cvtColor(numpy_image, cv2.COLOR_RGB2BGR)

    return opencv_image


def clean_image_for_analysis(pil_image: Image.Image):
    """
    Aplica pré-processamento a uma imagem PIL para melhorar a qualidade para análise.

    Args:
        pil_image (Image.Image): A imagem de entrada no formato PIL.

    Returns:
        numpy.ndarray: A imagem processada como um array numpy (formato OpenCV).
    """
    # Converte a imagem PIL para o formato OpenCV (array numpy)
    # PIL usa RGB, OpenCV usa BGR, então convertemos a cor
    open_cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

    # Converte a imagem para escala de cinza
    gray_image = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY)

    # Aplica binarização adaptativa para lidar com diferentes condições de iluminação
    processed_image = cv2.adaptiveThreshold(
        gray_image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )

    return processed_image
