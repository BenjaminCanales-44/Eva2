"""
tools_farmasalud.py
===================
Herramientas para el agente inteligente de FarmaSalud Chile.
- Búsqueda en base de conocimiento (RAG)
- Calculadora para descuentos y conversiones

Autor: Benjamin Canales
Fecha: Octubre 2025
"""

import os
import pickle
from pathlib import Path
from typing import List
import numpy as np
import requests

from langchain_core.tools import Tool


# =============================================================================
# CACHÉ EN MEMORIA
# =============================================================================

_vector_store_cache = None
_chunks_cache = None


# =============================================================================
# FUNCIONES DE CARGA DEL VECTOR STORE
# =============================================================================

def obtener_vector_store():
    """
    Carga el vector store FAISS desde disco.
    
    Returns:
        tuple: (faiss_index, chunks)
    """
    global _vector_store_cache, _chunks_cache
    
    if _vector_store_cache is not None and _chunks_cache is not None:
        print(">> Reutilizando Vector Store desde caché...")
        return _vector_store_cache, _chunks_cache
    
    print(">> Cargando Vector Store desde disco...")
    
    # Detectar ruta
    if Path.cwd().name == "codigo":
        vectorstore_path = Path("../Base_De_Datos/vectorstore_faiss")
    else:
        vectorstore_path = Path("Base_De_Datos/vectorstore_faiss")
    
    vectorstore_path = vectorstore_path.resolve()
    
    if not vectorstore_path.exists():
        raise FileNotFoundError(
            f"❌ ERROR: Vector store no encontrado en: {vectorstore_path}\n"
            f"   Debes ejecutar primero: python codigo/crear_vectorstore.py"
        )
    
    try:
        import faiss
        
        faiss_file = str(vectorstore_path / "index.faiss")
        
        if not Path(faiss_file).exists():
            raise FileNotFoundError(f"Archivo no encontrado: {faiss_file}")
        
        try:
            index = faiss.read_index(faiss_file)
        except Exception:
            import shutil
            import tempfile
            with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.faiss') as tmp:
                tmp_path = tmp.name
            shutil.copy(faiss_file, tmp_path)
            index = faiss.read_index(tmp_path)
            os.unlink(tmp_path)
        
        with open(vectorstore_path / "chunks.pkl", 'rb') as f:
            chunks = pickle.load(f)
        
        print(f"   ✅ Vector Store cargado ({index.ntotal} vectores)")
        
        _vector_store_cache = index
        _chunks_cache = chunks
        
        return index, chunks
        
    except Exception as e:
        raise Exception(f"❌ ERROR al cargar vector store: {e}")


def buscar_similares(query: str, k: int = 3) -> List[str]:
    """
    Busca los k chunks más similares a la query.
    
    Args:
        query: Texto de búsqueda
        k: Número de resultados
    
    Returns:
        List[str]: Textos relevantes
    """
    index, chunks = obtener_vector_store()
    
    github_token = os.environ.get("GITHUB_TOKEN")
    embeddings_url = os.environ.get("OPENAI_EMBEDDINGS_URL")
    
    if not github_token or not embeddings_url:
        raise ValueError("Variables GITHUB_TOKEN y OPENAI_EMBEDDINGS_URL requeridas")
    
    # Generar embedding
    url = f"{embeddings_url.rstrip('/')}/embeddings"
    headers = {
        "Authorization": f"Bearer {github_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "text-embedding-3-small",
        "input": [query]
    }
    
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    
    if response.status_code != 200:
        raise Exception(f"Error al generar embedding: {response.status_code}")
    
    data = response.json()
    query_embedding = np.array([data['data'][0]['embedding']], dtype=np.float32)
    
    # Buscar en FAISS
    distances, indices = index.search(query_embedding, k)
    
    resultados = []
    for idx in indices[0]:
        if idx < len(chunks):
            resultados.append(chunks[idx].page_content)
    
    return resultados


# =============================================================================
# DEFINICIÓN DE HERRAMIENTAS
# =============================================================================

def buscar_medicamentos_farmasalud(query: str) -> str:
    """
    Busca información en la base de conocimiento de FarmaSalud.
    
    Args:
        query: Pregunta del usuario
    
    Returns:
        str: Información relevante encontrada
    """
    print(f"\n🔍 [TOOL] BusquedaMedicamentosFarmaSalud")
    print(f"   Query: '{query}'")
    
    try:
        resultados = buscar_similares(query, k=3)
        
        if not resultados:
            mensaje = "No se encontró información relevante en nuestra base de datos."
            print(f"   ⚠️  {mensaje}")
            return mensaje
        
        contexto = "\n\n--- INFORMACIÓN ENCONTRADA ---\n\n".join(resultados)
        
        print(f"   ✅ {len(resultados)} fragmentos recuperados")
        print(f"   📄 Vista previa: {contexto[:150]}...")
        
        return contexto
        
    except FileNotFoundError as e:
        print(f"   ❌ {e}")
        return str(e)
        
    except Exception as e:
        error_msg = f"Error al buscar: {str(e)}"
        print(f"   ❌ {error_msg}")
        return error_msg


def calculadora_farmacia(expression: str) -> str:
    """
    Calculadora para operaciones matemáticas (descuentos, totales).
    
    Args:
        expression: Expresión matemática
    
    Returns:
        str: Resultado del cálculo
    """
    print(f"\n🔢 [TOOL] CalculadoraFarmacia")
    print(f"   Expresión: '{expression}'")
    
    try:
        allowed_chars = "0123456789+-*/(). "
        if not all(c in allowed_chars for c in expression):
            error_msg = "Expresión no válida. Solo números y operadores básicos."
            print(f"   ❌ {error_msg}")
            return f"Error: {error_msg}"
        
        resultado = eval(expression)
        
        # Formatear resultado
        if isinstance(resultado, float):
            if resultado == int(resultado):
                resultado = int(resultado)
            else:
                resultado = round(resultado, 2)
        
        respuesta = f"El resultado de '{expression}' es: ${resultado:,}".replace(",", ".")
        
        print(f"   ✅ {respuesta}")
        return respuesta
        
    except ZeroDivisionError:
        error_msg = "Error: División por cero no permitida."
        print(f"   ❌ {error_msg}")
        return error_msg
        
    except Exception as e:
        error_msg