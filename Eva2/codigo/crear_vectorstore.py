"""
crear_vectorstore.py
====================
Script para crear el índice vectorial FAISS desde los documentos .md

EJECUTAR UNA SOLA VEZ:
    python codigo/crear_vectorstore.py

Autor: Benjamin Canales
Fecha: Octubre 2025
"""

import os
import sys
import pickle
from pathlib import Path
from dotenv import load_dotenv
from typing import List
import warnings

warnings.filterwarnings('ignore')

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

import numpy as np
import requests
import json


def obtener_embeddings_http(textos: List[str], api_key: str, base_url: str) -> np.ndarray:
    """
    Genera embeddings usando HTTP directo.
    
    Args:
        textos: Lista de textos
        api_key: GitHub token
        base_url: URL base
    
    Returns:
        np.ndarray: Matriz de embeddings
    """
    print(f"   Generando embeddings para {len(textos)} chunks...")
    
    url = f"{base_url.rstrip('/')}/embeddings"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    try:
        batch_size = 100
        all_embeddings = []
        
        for i in range(0, len(textos), batch_size):
            batch = textos[i:i+batch_size]
            print(f"   Procesando batch {i//batch_size + 1}/{(len(textos)-1)//batch_size + 1}...")
            
            payload = {
                "model": "text-embedding-3-small",
                "input": batch
            }
            
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                raise Exception(f"Error HTTP {response.status_code}: {response.text}")
            
            data = response.json()
            batch_embeddings = [item['embedding'] for item in data['data']]
            all_embeddings.extend(batch_embeddings)
        
        return np.array(all_embeddings, dtype=np.float32)
        
    except Exception as e:
        raise Exception(f"Error al generar embeddings: {e}")


def crear_faiss_index(embeddings: np.ndarray):
    """Crea índice FAISS."""
    import faiss
    
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)
    
    return index


def main():
    """Función principal"""
    
    print("=" * 80)
    print("CREACIÓN DE VECTOR STORE FAISS - FARMASALUD CHILE")
    print("=" * 80)
    
    # 1. CONFIGURACIÓN
    print("\n[1/7] Cargando configuración...")
    
    load_dotenv()
    
    github_token = os.getenv("GITHUB_TOKEN")
    embeddings_url = os.getenv("OPENAI_EMBEDDINGS_URL")
    
    if not github_token:
        print("❌ ERROR: GITHUB_TOKEN no encontrado en .env")
        sys.exit(1)
    
    if not embeddings_url:
        print("❌ ERROR: OPENAI_EMBEDDINGS_URL no encontrado en .env")
        sys.exit(1)
    
    print(f"   ✅ Variables cargadas")
    print(f"   • GITHUB_TOKEN: ...{github_token[-8:]}")
    print(f"   • EMBEDDINGS_URL: {embeddings_url}")
    
    # 2. CONFIGURAR RUTAS
    print("\n[2/7] Configurando rutas...")
    
    if Path.cwd().name == "codigo":
        datos_folder = Path("../Base_De_Datos")
        vectorstore_path = Path("../Base_De_Datos/vectorstore_faiss")
    else:
        datos_folder = Path("Base_De_Datos")
        vectorstore_path = Path("Base_De_Datos/vectorstore_faiss")
    
    datos_folder = datos_folder.resolve()
    vectorstore_path = vectorstore_path.resolve()
    
    print(f"   ✅ Carpeta de datos: {datos_folder}")
    print(f"   ✅ Destino: {vectorstore_path}")
    
    if not datos_folder.exists():
        print(f"\n❌ ERROR: Carpeta no existe: {datos_folder}")
        sys.exit(1)
    
    # 3. CARGAR DOCUMENTOS
    print("\n[3/7] Cargando documentos .md...")
    
    try:
        loader = DirectoryLoader(
            str(datos_folder),
            glob="**/*.md",
            loader_cls=TextLoader,
            loader_kwargs={'encoding': 'utf-8'},
            show_progress=True
        )
        
        documentos = loader.load()
        
        if not documentos:
            print(f"\n❌ ERROR: No se encontraron archivos .md")
            sys.exit(1)
        
        print(f"   ✅ {len(documentos)} documentos cargados")
        
        for i, doc in enumerate(documentos, 1):
            source = doc.metadata.get('source', 'unknown')
            filename = Path(source).name
            print(f"      {i}. {filename} ({len(doc.page_content)} caracteres)")
    
    except Exception as e:
        print(f"\n❌ ERROR al cargar: {e}")
        sys.exit(1)
    
    # 4. DIVIDIR EN CHUNKS
    print("\n[4/7] Dividiendo en chunks...")
    
    try:
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1500,
            chunk_overlap=200,
            length_function=len,
            separators=[
                "\n\n## ",
                "\n\n### ",
                "\n\n",
                "\n",
                " "
            ]
        )
        
        chunks = text_splitter.split_documents(documentos)
        
        print(f"   ✅ {len(chunks)} chunks creados")
        print(f"   • Tamaño: 1500 caracteres")
        print(f"   • Solapamiento: 200 caracteres")
    
    except Exception as e:
        print(f"\n❌ ERROR al dividir: {e}")
        sys.exit(1)
    
    # 5. GENERAR EMBEDDINGS
    print("\n[5/7] Generando embeddings...")
    print("   ⏳ Esto puede tomar 30-60 segundos...")
    
    try:
        textos = [chunk.page_content for chunk in chunks]
        embeddings_matrix = obtener_embeddings_http(textos, github_token, embeddings_url)
        
        print(f"   ✅ Embeddings generados: {embeddings_matrix.shape}")
    
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        print("\n💡 Verifica tu token en: https://github.com/settings/tokens")
        sys.exit(1)
    
    # 6. CREAR ÍNDICE FAISS
    print("\n[6/7] Creando índice FAISS...")
    
    try:
        faiss_index = crear_faiss_index(embeddings_matrix)
        print(f"   ✅ Índice creado ({faiss_index.ntotal} vectores)")
    
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
    
    # 7. GUARDAR
    print("\n[7/7] Guardando en disco...")
    
    try:
        vectorstore_path.mkdir(parents=True, exist_ok=True)
        
        if not vectorstore_path.exists():
            raise Exception(f"No se pudo crear carpeta: {vectorstore_path}")
        
        print(f"   📁 Carpeta verificada: {vectorstore_path}")
        
        # Guardar índice FAISS
        import faiss
        faiss_file = str(vectorstore_path / "index.faiss")
        print(f"   💾 Guardando índice FAISS...")
        
        try:
            faiss.write_index(faiss_index, faiss_file)
        except Exception:
            import tempfile
            import shutil
            with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.faiss') as tmp:
                tmp_path = tmp.name
            faiss.write_index(faiss_index, tmp_path)
            shutil.move(tmp_path, faiss_file)
        
        print(f"   ✅ Índice FAISS guardado")
        
        # Guardar chunks
        with open(vectorstore_path / "chunks.pkl", 'wb') as f:
            pickle.dump(chunks, f)
        
        # Guardar config
        config = {
            'model': 'text-embedding-3-small',
            'dimension': embeddings_matrix.shape[1],
            'num_chunks': len(chunks)
        }
        with open(vectorstore_path / "config.pkl", 'wb') as f:
            pickle.dump(config, f)
        
        print(f"   ✅ Vector store guardado")
        
        # Verificar archivos
        files = list(vectorstore_path.glob("*"))
        print(f"   • Archivos creados: {len(files)}")
        for file in files:
            size_kb = file.stat().st_size / 1024
            print(f"      - {file.name} ({size_kb:.1f} KB)")
    
    except Exception as e:
        print(f"\n❌ ERROR al guardar: {e}")
        sys.exit(1)
    
    # FINALIZACIÓN
    print("\n" + "=" * 80)
    print("✅ VECTOR STORE CREADO EXITOSAMENTE")
    print("=" * 80)
    print("\nPróximos pasos:")
    print("  1. Probar herramientas: python codigo/tools_farmasalud.py")
    print("  2. Ejecutar agente: python codigo/agente_farmasalud.py")
    print("  3. Interfaz web: streamlit run codigo/app_streamlit.py")
    print("\n💡 Este script solo necesita ejecutarse una vez")
    print("=" * 80)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Proceso interrumpido")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)