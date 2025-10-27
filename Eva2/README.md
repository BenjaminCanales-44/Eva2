# 🏥 AGENTE INTELIGENTE FARMASALUD CHILE

**Evaluación 2 - Desarrollo de Agente Conversacional Funcional**

---

## 📋 INFORMACIÓN DEL PROYECTO

- **Asignatura**: Soluciones con Inteligencia Artificial
- **Módulo**: Sistemas de Agentes Inteligentes
- **Estudiante**: Benjamin Canales
- **Fecha**: Octubre 2025
- **Empresa**: FarmaSalud Chile (Farmacéutica)

---

## 🎯 OBJETIVO DEL PROYECTO

Desarrollar un **agente conversacional inteligente** para FarmaSalud Chile que automatice la atención al cliente en consultas farmacéuticas, específicamente:

1. **Consulta de medicamentos**: Búsqueda semántica en catálogo de productos farmacéuticos
2. **Asesoría farmacéutica**: Recomendaciones según síntomas, indicaciones y contraindicaciones
3. **Cálculos comerciales**: Descuentos, totales, conversiones de precios
4. **Gestión de políticas**: Información sobre recetas, devoluciones, procedimientos de venta

---

## 🗂️ ARQUITECTURA DEL SISTEMA

### Diagrama de Componentes

```
┌────────────────────────────────────────────────────────────────┐
│                        USUARIO FINAL                           │
└──────────────────────────┬─────────────────────────────────────┘
                           │
                           ▼
         ┌────────────────────────────────────┐
         │   INTERFAZ DE INTERACCIÓN          │
         │  • CLI (agente_farmasalud.py)      │
         │  • Web (app_streamlit.py)          │
         └───────────────┬────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────────────┐
│                    AGENTE PRINCIPAL                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              LLM (GPT-4o-mini)                          │  │
│  │  • Modelo: gpt-4o-mini via GitHub Models               │  │
│  │  • Comunicación: HTTP directo (requests)               │  │
│  │  • Prompt Engineering: Sistema + Instrucciones         │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           SISTEMA DE MEMORIA                            │  │
│  │  • Short-term: Buffer de 10 mensajes                    │  │
│  │  • Contexto: Últimas interacciones                      │  │
│  │  • Persistencia: Durante sesión activa                  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │      MOTOR DE DECISIÓN Y PLANIFICACIÓN (ReAct)          │  │
│  │  • Análisis de consulta del usuario                     │  │
│  │  • Selección de herramienta apropiada                   │  │
│  │  • Ejecución iterativa (máx 2 pasos)                    │  │
│  │  • Validación y formateo de respuesta                   │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌────────────────────────────────────────────────────────────────┐
│                  CAPA DE HERRAMIENTAS                          │
│                                                                 │
│  ┌───────────────────────────┐  ┌──────────────────────────┐  │
│  │ BuscarMedicamentos        │  │    Calcular              │  │
│  │ • RAG con FAISS           │  │ • Operaciones básicas    │  │
│  │ • Embeddings: text-emb-3  │  │ • Validación de input    │  │
│  │ • Top-K: 3 chunks         │  │ • Manejo de errores      │  │
│  └──────────┬────────────────┘  └──────────────────────────┘  │
└─────────────┼───────────────────────────────────────────────────┘
              │
              ▼
┌────────────────────────────────────────────────────────────────┐
│              BASE DE CONOCIMIENTO VECTORIAL                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Vector Store FAISS (Base_De_Datos/vectorstore_faiss/)  │  │
│  │  • index.faiss: Índice vectorial                         │  │
│  │  • chunks.pkl: Fragmentos de documentos                  │  │
│  │  • config.pkl: Configuración del modelo                  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Documentos Fuente (Base_De_Datos/*.md)                 │  │
│  │  • medicamentos.md: Catálogo completo                    │  │
│  │  • recomendaciones.md: Guía de síntomas                  │  │
│  │  • politicas.md: Recetas, devoluciones, procedimientos   │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────┘
```

---

## 🔧 COMPONENTES PRINCIPALES

### 1. **Agente Principal** (`agente_farmasalud.py`)

**Responsabilidad**: Orquestación del flujo conversacional y toma de decisiones.

**Características - Planificación (IL2.3)**:
- **Análisis de intención**: Interpreta si la consulta requiere herramientas o respuesta directa
- **Planificación ReAct**: Ejecuta hasta 2 iteraciones de razonamiento-acción-observación
- **Adaptación dinámica**: Ajusta estrategia según resultados intermedios
- **Manejo de errores**: Recuperación ante fallos de herramientas o API

**Flujo de Decisión**:
```
Usuario → LLM (análisis) → ¿Necesita herramienta?
                              │
                    ┌─────────┴─────────┐
                    │                   │
                   SÍ                  NO
                    │                   │
                    ▼                   ▼
           Ejecutar herramienta    Responder
                    │               directamente
                    ▼
           Procesar resultado
                    │
                    ▼
           LLM (respuesta final)
```

---

### 2. **Sistema de Memoria** (IL2.2)

**Implementación**: `MemoriaConversacional` en `agente_farmasalud.py`

#### 📝 **Short-Term Memory**
- **Propósito**: Mantener contexto de conversación activa
- **Implementación**: Buffer circular de últimos 10 mensajes
- **Persistencia**: Durante sesión activa
- **Uso**: Responder preguntas de seguimiento, mantener coherencia

**Ejemplo de uso**:
```
Usuario: "¿Qué puedo tomar para el dolor de cabeza?"
Agente: "Recomiendo Paracetamol 500mg o Ibuprofeno 400mg..."

Usuario: "¿Y cuánto cuesta?" ← Memoria permite entender "esos medicamentos"
Agente: "Paracetamol: $2.990, Ibuprofeno: $4.590"
```

#### 🗄️ **Long-Term Memory** (Vector Store)
- **Propósito**: Conocimiento persistente sobre medicamentos/políticas
- **Implementación**: FAISS con embeddings
- **Recuperación**: Búsqueda semántica (RAG)
- **Actualización**: Re-indexación al modificar documentos fuente

---

### 3. **Herramientas** (`tools_farmasalud.py`) - IL2.1

#### 🔍 **BuscarMedicamentos**

**Tecnología**: Retrieval-Augmented Generation (RAG)

**Pipeline**:
```
Query → Embedding (text-embedding-3-small) → FAISS search → Top-3 chunks → Contexto
```

**Especificaciones técnicas**:
- **Vector Store**: FAISS IndexFlatL2 (búsqueda L2)
- **Dimensión**: 1536 (text-embedding-3-small)
- **Chunk size**: 1500 caracteres
- **Overlap**: 200 caracteres
- **Top-K**: 3 resultados más relevantes

#### 🔢 **Calcular**

**Capacidades**:
- Operaciones aritméticas: `+, -, *, /`
- Paréntesis para precedencia
- Números decimales
- Validación de seguridad

**Casos de uso**:
- Cálculo de descuentos: `8990 * (1 - 0.20)` → precio con 20% off
- Totales con IVA: `(5990 + 3490) * 1.19`
- Precio por unidad: `18990 / 60` → precio por comprimido

---

## 🚀 INSTALACIÓN Y USO

### Requisitos Previos

- Python 3.9+
- Git
- Cuenta GitHub (para GitHub Models API)

### Instalación

```bash
# 1. Clonar o crear carpeta del proyecto
mkdir Eva2
cd Eva2

# 2. Crear carpeta Base_De_Datos y copiar los archivos .md
mkdir Base_De_Datos

# 3. Crear carpeta codigo
mkdir codigo

# 4. Copiar todos los archivos .py a la carpeta codigo/

# 5. Crear entorno virtual
python -m venv venv

# 6. Activar entorno (Windows)
.\venv\Scripts\activate

# 7. Instalar dependencias
pip install -r requirements.txt

# 8. Crear archivo .env en la raíz con:
OPENAI_BASE_URL="https://models.inference.ai.azure.com"
OPENAI_EMBEDDINGS_URL="https://models.github.ai/inference"
GITHUB_TOKEN="tu_token_aqui"
```

### Configuración Inicial

```bash
# Crear vector store (SOLO UNA VEZ)
python codigo/crear_vectorstore.py
```

**Salida esperada**:
```
✅ 3 documentos cargados
✅ [N] chunks creados
✅ Embeddings generados: ([N], 1536)
✅ Índice FAISS creado ([N] vectores)
✅ Vector store guardado
```

### Ejecución

#### Opción 1: Interfaz de Consola

```bash
python codigo/agente_farmasalud.py
```

**Comandos disponibles**:
- `salir` / `exit`: Terminar sesión
- `limpiar` / `clear`: Borrar memoria
- `historial`: Ver conversación completa

#### Opción 2: Interfaz Web (Streamlit)

```bash
streamlit run codigo/app_streamlit.py
```

Abre navegador en `http://localhost:8501`

---

## 📊 ANÁLISIS DEL FLUJO DE TRABAJO

### Proceso Organizacional: Atención al Cliente FarmaSalud

**Tareas Cognitivas Identificadas**:

1. **Búsqueda de información de medicamentos** (Alta complejidad)
   - **Problema**: Catálogo extenso con indicaciones, contraindicaciones, precios
   - **Solución**: RAG con búsqueda semántica en documentos internos
   - **Automatización**: Respuestas instantáneas con información precisa

2. **Asesoría según síntomas** (Complejidad media)
   - **Problema**: Recomendaciones personalizadas según síntomas
   - **Solución**: Recuperación de guía de síntomas + razonamiento del LLM
   - **Automatización**: Recomendaciones responsables (siempre sugiere consultar médico)

3. **Cálculos comerciales** (Baja complejidad)
   - **Problema**: Descuentos, totales, conversiones
   - **Solución**: Herramienta de calculadora integrada
   - **Automatización**: Cálculos precisos instantáneos

4. **Consultas de políticas** (Alta repetición)
   - **Problema**: Mismas preguntas sobre recetas, devoluciones, horarios
   - **Solución**: Base de conocimiento vectorial
   - **Automatización**: 100% de consultas de políticas automatizables

---

## 🎓 CUMPLIMIENTO DE INDICADORES DE LOGRO

### ✅ IL2.1: Construcción de Agente Funcional

**Framework utilizado**: Custom implementation + LangChain Tools

**Herramientas implementadas**:
1. ✅ **Consulta**: `BuscarMedicamentos` (RAG con FAISS)
2. ✅ **Razonamiento**: LLM GPT-4o-mini para interpretación
3. ✅ **Cálculo**: `Calcular` para operaciones matemáticas

**Evidencia**:
- Archivo `tools_farmasalud.py`: Definición de herramientas
- Archivo `agente_farmasalud.py`: Integración de herramientas en ciclo ReAct

---

### ✅ IL2.2: Sistema de Memoria

**Short-Term Memory**:
- **Implementación**: `MemoriaConversacional` (clase en agente_farmasalud.py)
- **Capacidad**: 10 mensajes recientes
- **Función**: Mantener contexto conversacional

**Long-Term Memory**:
- **Implementación**: Vector Store FAISS
- **Persistencia**: Disco (carpeta `Base_De_Datos/vectorstore_faiss/`)
- **Función**: Conocimiento persistente de medicamentos/políticas

**Recuperación de contexto**:
- Método `obtener_historial()`: Recupera ventana de conversación
- Método `buscar_similares()`: Recupera conocimiento relevante de FAISS

**Evidencia**:
- Short-term: `agente_farmasalud.py`, clase `MemoriaConversacional`
- Long-term: `crear_vectorstore.py`, generación de índice FAISS

---

### ✅ IL2.3: Planificación y Toma de Decisiones

**Estrategia implementada**: ReAct simplificado (Reasoning + Acting)

**Componentes**:

1. **Análisis de intención**:
   - Sistema prompt que define cuándo usar herramientas
   - Parsing flexible de respuestas del LLM

2. **Ciclo de razonamiento iterativo**:
   - **Iteración 1**: Determina si necesita herramienta
   - **Iteración 2**: Ejecuta herramienta y procesa resultado
   - **Máximo**: 2 iteraciones para evitar loops infinitos

3. **Ajuste dinámico**:
   - Si "HERRAMIENTA" detectado → ejecuta y reintenta
   - Si "RESPUESTA" directa → finaliza y responde
   - Si error → manejo de excepciones y mensaje alternativo

**Condiciones cambiantes**:
- Consultas simples (saludo) → Respuesta directa sin herramientas
- Consultas de medicamentos → Activación de RAG
- Consultas con cálculos → Activación de calculadora
- Consultas complejas → Combinación de herramientas

**Evidencia**: `agente_farmasalud.py`, método `procesar()`

---

### ✅ IL2.4: Documentación Técnica

**Este README.md cumple con**:
- ✅ Descripción completa del diseño
- ✅ Diagrama de arquitectura de componentes
- ✅ Explicación de orquestación entre módulos
- ✅ Relación con flujo automatizado (atención farmacéutica)
- ✅ Instrucciones de instalación y uso
- ✅ Evidencia de código por indicador de logro

---

## 📁 ESTRUCTURA DEL PROYECTO

```
Eva2/
├── codigo/
│   ├── agente_farmasalud.py       # Agente principal con memoria y planificación
│   ├── app_streamlit.py           # Interfaz web interactiva
│   ├── crear_vectorstore.py       # Script de creación de índice FAISS
│   └── tools_farmasalud.py        # Definición de herramientas (RAG + Calculadora)
│
├── Base_De_Datos/
│   ├── medicamentos.md            # Catálogo de medicamentos
│   ├── recomendaciones.md         # Guía de síntomas y tratamientos
│   ├── politicas.md               # Políticas de venta y procedimientos
│   └── vectorstore_faiss/         # Índice vectorial generado
│       ├── index.faiss
│       ├── chunks.pkl
│       └── config.pkl
│
├── .env                           # Variables de entorno (NO subir a Git)
├── .gitignore                     # Exclusiones de Git
├── requirements.txt               # Dependencias del proyecto
└── README.md                      # Este archivo
```

---

## 🧪 PRUEBAS Y VALIDACIÓN

### Casos de Prueba

#### Test 1: Consulta de medicamento
```
Usuario: "¿Qué puedo tomar para el dolor de cabeza?"
Esperado: Activación de BuscarMedicamentos + recomendación de Paracetamol o Ibuprofeno
```

#### Test 2: Memoria conversacional
```
Usuario: "¿Qué antibióticos tienen?"
Agente: [Busca en documentos]
Usuario: "¿Cuál me recomiendas?" ← Requiere recordar contexto de antibióticos
Esperado: Respuesta contextual sin re-preguntar
```

#### Test 3: Cálculo de descuento
```
Usuario: "Calcula 20% de descuento en $8990"
Esperado: Uso de Calcular → "8990 * 0.8" = $7.192
```

#### Test 4: Política de recetas
```
Usuario: "¿Necesito receta para comprar amoxicilina?"
Esperado: Búsqueda en políticas → "Sí, requiere receta retenida"
```

---

## 🛠️ TECNOLOGÍAS UTILIZADAS

| Componente | Tecnología | Versión |
|------------|-----------|---------|
| Lenguaje | Python | 3.9+ |
| Framework | LangChain (parcial) | 0.1.20 |
| LLM | GPT-4o-mini | GitHub Models |
| Embeddings | text-embedding-3-small | GitHub Models |
| Vector Store | FAISS | 1.8.0 |
| Web Framework | Streamlit | 1.32.0 |
| HTTP Client | Requests | 2.31.0 |
| Gestión Env | python-dotenv | 1.0.1 |

---

## ⚠️ LIMITACIONES CONOCIDAS

1. **Memoria long-term**: No hay persistencia entre sesiones
2. **Escalabilidad**: FAISS IndexFlatL2 no es óptimo para >100K vectores
3. **Validación médica**: No reemplaza consulta con profesional de la salud

---

## 🚀 MEJORAS FUTURAS

1. **Memoria persistente**: Integrar SQLite para historial multi-sesión
2. **Más herramientas**: 
   - Consulta de stock en tiempo real
   - Generación de recetas en PDF
   - Sistema de recordatorios de medicamentos
3. **Multilenguaje**: Soporte para inglés y otros idiomas
4. **Evaluación de calidad**: Métricas de satisfacción del usuario

---

## 👤 AUTOR

- **Benjamin Canales**
- Estudiante de Ingeniería
- Duoc UC
- Octubre 2025

---

## 📄 LICENCIA

Este proyecto es parte de una evaluación académica.  
Institución: Duoc UC  
Asignatura: Soluciones con Inteligencia Artificial

---

**Versión**: 1.0.0  
**Última actualización**: Octubre 2025