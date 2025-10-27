"""
app_streamlit.py
================
Interfaz web para el agente de FarmaSalud Chile.

Ejecutar: streamlit run codigo/app_streamlit.py

Autor: Benjamin Canales
Fecha: Octubre 2025
"""

import streamlit as st
import os
import sys
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from agente_farmasalud import AgenteFarmaSalud


# =============================================================================
# CONFIGURACIÓN DE PÁGINA
# =============================================================================

st.set_page_config(
    page_title="FarmaSalud Chile",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =============================================================================
# ESTILOS CSS
# =============================================================================

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #2E7D32;
        text-align: center;
        margin-bottom: 1rem;
    }
    
    .subtitle {
        text-align: center;
        color: #666;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        padding: 10px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# INICIALIZACIÓN
# =============================================================================

def inicializar_agente():
    """Inicializa el agente una sola vez"""
    if "agente" not in st.session_state:
        load_dotenv()
        
        github_token = os.getenv("GITHUB_TOKEN")
        base_url = os.getenv("OPENAI_BASE_URL")
        
        if not github_token or not base_url:
            st.error("❌ Error: Variables de entorno no configuradas")
            st.stop()
        
        st.session_state.agente = AgenteFarmaSalud(github_token, base_url)
    
    if "messages" not in st.session_state:
        st.session_state.messages = []


# =============================================================================
# INTERFAZ PRINCIPAL
# =============================================================================

def main():
    inicializar_agente()
    
    # Header
    st.markdown('<div class="main-header">🏥 FARMASALUD CHILE</div>', 
                unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Asistente Farmacéutico Inteligente</div>',
                unsafe_allow_html=True)
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Panel de Control")
        
        st.info("""
        **Tu asistente farmacéutico 24/7**
        
        Te ayudo con:
        - 💊 Información de medicamentos
        - 🩺 Recomendaciones según síntomas
        - 💰 Cálculos de precios y descuentos
        - 📋 Políticas de recetas y devoluciones
        - 🔍 Búsqueda de productos
        """)
        
        st.markdown("---")
        
        if st.button("🧹 Nueva Conversación", use_container_width=True):
            st.session_state.agente.memoria.limpiar()
            st.session_state.messages = []
            st.success("✅ Memoria limpiada")
            st.rerun()
        
        st.markdown("---")
        st.subheader("📊 Estadísticas")
        st.metric("Mensajes", len(st.session_state.messages))
        
        st.markdown("---")
        st.subheader("💡 Prueba preguntar:")
        
        ejemplos = [
            "¿Qué puedo tomar para el dolor de cabeza?",
            "Calcula 20% descuento en $8990",
            "¿Necesito receta para amoxicilina?",
            "¿Qué medicamento recomiendas para la gripe?",
            "¿Cuál es la política de devoluciones?"
        ]
        
        for ejemplo in ejemplos:
            if st.button(f"🔍 {ejemplo[:35]}...", key=ejemplo, use_container_width=True):
                st.session_state.messages.append({
                    "role": "user",
                    "content": ejemplo
                })
                st.rerun()
        
        st.markdown("---")
        st.caption("⚕️ **Advertencia**: Este asistente proporciona información general. Para diagnósticos y tratamientos, consulta a un médico.")
    
    # Área de chat
    
    # Mostrar historial
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Procesar si hay mensaje pendiente
    try:
        if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
            user_query = st.session_state.messages[-1]["content"]
            
            with st.chat_message("assistant"):
                with st.spinner("🤔 Analizando tu consulta..."):
                    try:
                        respuesta = st.session_state.agente.procesar(user_query)
                        st.markdown(respuesta)
                        
                        # Agregar a historial
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": respuesta
                        })
                    except Exception as e:
                        respuesta = f"❌ Error: {str(e)[:200]}"
                        st.error(respuesta)
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": respuesta
                        })
    
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}"
        st.error(error_msg)
        st.session_state.messages.append({
            "role": "assistant",
            "content": error_msg
        })
    
    # Input del usuario
    if prompt := st.chat_input("Escribe tu pregunta sobre medicamentos o salud..."):
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })
        st.rerun()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.9rem;'>
        <p>🏥 <strong>FarmaSalud Chile</strong> - Tu salud es nuestra prioridad</p>
        <p>📞 Call Center: 600 800 8000 | 📧 atencion@farmasalud.cl</p>
        <p style='font-size: 0.8rem; margin-top: 10px;'>
            Desarrollado por Benjamin Canales | Octubre 2025
        </p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()