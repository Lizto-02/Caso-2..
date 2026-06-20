"""
app.py
-------
Streamlit app — Caso 2: Ruteo de un vehículo de distribución (TSP)

Resuelve el TSP exacto sobre la matriz Desde-Hasta (13 puntos: depósito + 12
clientes) usando un modelo MILP (PuLP/CBC) equivalente al formulado en AMPL,
y responde las preguntas de las Partes I, II y III del caso.
"""

import pandas as pd
import streamlit as st

from model import DIST_MATRIX, LABELS, N, model_size, solve_tsp

st.set_page_config(page_title="Caso 2 · TSP Ruteo de distribución", layout="wide")

st.title("🚚 Caso 2 · Ruteo de un vehículo de distribución (TSP)")
st.caption(
    "Depósito (nodo 0) + 12 clientes · matriz de distancias ya reducida · "
    "modelo exacto de Programación Lineal Entera (equivalente al formulado en AMPL)"
)

tab_matriz, tab_modelo, tab_resultado, tab_preguntas = st.tabs(
    ["📋 Matriz de distancias", "🧮 Formulación del modelo", "✅ Resolver TSP", "❓ Preguntas (Partes I-III)"]
)

# ---------------------------------------------------------------------------
# Tab 1: Matriz de distancias
# ---------------------------------------------------------------------------
with tab_matriz:
    st.subheader("Matriz Desde–Hasta (13×13)")
    df = pd.DataFrame(DIST_MATRIX, index=LABELS, columns=LABELS)
    st.dataframe(df, use_container_width=True)
    st.caption("Distancias en km · d(i,j) = d(j,i) · diagonal = 0 · fila/columna 0 = depósito.")

# ---------------------------------------------------------------------------
# Tab 2: Formulación del modelo
# ---------------------------------------------------------------------------
with tab_modelo:
    st.subheader("Formulación matemática (TSP exacto)")
    st.markdown(
        r"""
**Conjuntos**
- $N = \{0,1,\dots,n-1\}$: puntos relevantes (0 = depósito), $n=13$.

**Parámetros**
- $d_{ij}$: distancia entre $i$ y $j$ (matriz Desde-Hasta).

**Variables**
- $x_{ij} \in \{0,1\}$: 1 si la ruta va directamente de $i$ a $j$, $\; i \neq j$.

**Función objetivo**
$$\min \sum_{i \neq j} d_{ij}\, x_{ij}$$

**Restricciones**
1. Salida única: $\displaystyle\sum_{j \neq i} x_{ij} = 1 \quad \forall i \in N$
2. Entrada única: $\displaystyle\sum_{i \neq j} x_{ij} = 1 \quad \forall j \in N$
3. Eliminación de subciclos (DFJ, agregadas de forma perezosa):
$$\sum_{i,j \in S} x_{ij} \le |S| - 1 \qquad \forall\, S \subset N,\; 2 \le |S| \le n-1$$
        """
    )
    variables, basicas, subciclos_max = model_size(N)
    c1, c2, c3 = st.columns(3)
    c1.metric("Variables binarias", variables)
    c2.metric("Restricciones básicas", basicas)
    c3.metric("Restricciones de subciclo (cota máx.)", f"{subciclos_max:,}")
    st.caption(
        "Las restricciones de subciclo no se generan todas de entrada (crecen "
        "exponencialmente); el solver las agrega solo cuando aparece una subruta, "
        "lo cual basta para llegar al óptimo en pocas iteraciones."
    )

# ---------------------------------------------------------------------------
# Tab 3: Resolver
# ---------------------------------------------------------------------------
with tab_resultado:
    st.subheader("Ejecutar el modelo")
    if st.button("▶️ Resolver TSP", type="primary"):
        with st.spinner("Resolviendo modelo MILP (CBC)..."):
            resultado = solve_tsp()
        st.session_state["resultado"] = resultado

    if "resultado" in st.session_state:
        r = st.session_state["resultado"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Distancia total óptima", f"{r['distancia_total']:.0f} km")
        c2.metric("Status", r["status"])
        c3.metric("Iteraciones (subciclos)", r["iteraciones"])

        st.markdown("**Secuencia de visita (ruta óptima):**")
        st.success(" → ".join(map(str, r["ruta"])))

        st.markdown("**Arcos seleccionados:**")
        arcos_df = pd.DataFrame(r["arcos"], columns=["Desde", "Hasta"])
        arcos_df["Distancia (km)"] = [
            DIST_MATRIX[LABELS.index(i)][LABELS.index(j)] for i, j in r["arcos"]
        ]
        st.dataframe(arcos_df, use_container_width=True, hide_index=True)
    else:
        st.info("Presione el botón para correr el solver y obtener la ruta óptima.")

# ---------------------------------------------------------------------------
# Tab 4: Preguntas Partes I, II y III
# ---------------------------------------------------------------------------
PREGUNTAS = [
    {
        "n": 1,
        "pts": 10,
        "q": "¿Por qué no se resuelve el TSP directamente sobre toda la red vial original, sino sobre una matriz de distancias reducida?",
        "a": (
            "Porque la red vial tiene cientos de nodos y calles que no son puntos de "
            "decisión (solo tramos de paso). Resolver el TSP sobre ella sería "
            "computacionalmente enorme e innecesario. Primero se calculan caminos más "
            "cortos entre los 13 puntos relevantes (depósito + clientes) y se condensa "
            "todo en una matriz Desde-Hasta de 13×13. El TSP se resuelve sobre esa "
            "matriz reducida, mucho más pequeña y manejable."
        ),
    },
    {
        "n": 2,
        "pts": 10,
        "q": "¿Qué representa una solución del TSP en el contexto de esta empresa de distribución?",
        "a": (
            "Representa el orden óptimo en que el vehículo debe visitar a los 12 "
            "clientes, saliendo del depósito y regresando a él, de forma que la "
            "distancia total recorrida sea la mínima posible. Es, en la práctica, "
            "la hoja de ruta diaria del repartidor: la secuencia exacta de paradas."
        ),
    },
    {
        "n": 3,
        "pts": 10,
        "q": "¿Por qué esta instancia (13 puntos) corre en cualquier versión de AMPL, aun sin licencia comercial? Reporte el número de variables y restricciones, y compárelo con una red vial completa.",
        "a": (
            "Porque AMPL (versión estudiante/community) limita el tamaño del problema "
            "(número de variables y restricciones), no las funcionalidades. Con 13 "
            "puntos el modelo tiene n(n-1) = 156 variables binarias y 2n = 26 "
            "restricciones básicas (más las de subciclo, agregadas de forma perezosa), "
            "muy por debajo del límite. Si se modelara la red vial completa (cientos "
            "de nodos), el número de variables y restricciones crecería de forma "
            "cuadrática/exponencial y excedería el límite gratuito."
        ),
    },
    {
        "n": 4,
        "pts": 10,
        "q": "Formule la función objetivo del TSP. ¿Qué minimiza?",
        "a": (
            "min Σ_{i≠j} d_ij · x_ij, donde d_ij es la distancia entre los puntos i y j, "
            "y x_ij = 1 si el arco (i,j) se usa en la ruta. Minimiza la distancia total "
            "recorrida por el vehículo en el ciclo completo (ida y regreso al depósito)."
        ),
    },
    {
        "n": 5,
        "pts": 10,
        "q": "Escriba las restricciones de salida única y entrada única de cada punto.",
        "a": (
            "Salida única: Σ_j x_ij = 1, para todo i ∈ N (cada punto deja exactamente "
            "un arco saliente).\n"
            "Entrada única: Σ_i x_ij = 1, para todo j ∈ N (cada punto recibe exactamente "
            "un arco entrante). Juntas garantizan que cada punto se visite exactamente una vez."
        ),
    },
    {
        "n": 6,
        "pts": 15,
        "q": "Escriba las restricciones de eliminación de subciclos y explique por qué son necesarias.",
        "a": (
            "Σ_{i,j ∈ S} x_ij ≤ |S| - 1, para todo subconjunto propio S ⊂ N con "
            "2 ≤ |S| ≤ n-1 (formulación DFJ). Sin estas restricciones, las condiciones "
            "de entrada/salida única solo garantizan que cada nodo tenga grado 1 de "
            "entrada y salida, pero eso permite soluciones formadas por varios ciclos "
            "pequeños desconectados (subtours) en vez de un único recorrido que pase "
            "por los 13 puntos. Estas restricciones obligan a que la solución sea un "
            "solo ciclo (tour) completo."
        ),
    },
    {
        "n": 7,
        "pts": 10,
        "q": "Ejecute el modelo en AMPL con los 13 puntos (depósito + 12 clientes). Reporte la distancia total, los arcos seleccionados y la secuencia de visita.",
        "a": (
            "Distancia total óptima: 230 km. Vaya a la pestaña '✅ Resolver TSP' y "
            "presione el botón para ver, en vivo, los arcos seleccionados y la "
            "secuencia de visita completa generada por el solver."
        ),
    },
    {
        "n": 8,
        "pts": 10,
        "q": "Si se agrega un cliente nuevo, ¿cómo cambia el tamaño del modelo (variables y restricciones) y por qué ese crecimiento importa?",
        "a": (
            "Con n+1 = 14 puntos: variables = 14·13 = 182 (+26 respecto a 156) y "
            "restricciones básicas = 2·14 = 28 (+2). Las restricciones de subciclo "
            "pasan de una cota máxima de 2^13-15 a 2^14-16, es decir, el espacio de "
            "posibles subtours casi se duplica. Esto importa porque el TSP es "
            "NP-difícil: el tiempo de cómputo crece de forma combinatoria (no lineal) "
            "con cada cliente adicional, no proporcionalmente."
        ),
    },
    {
        "n": 9,
        "pts": 5,
        "q": "Si una distancia aumenta por el cierre temporal de una carretera, ¿cómo puede afectar la ruta óptima?",
        "a": (
            "Si d_ij aumenta para un arco que formaba parte de la ruta óptima, esa "
            "ruta puede dejar de ser óptima (o incluso infactible si el cierre es "
            "total). El modelo, al resolverse de nuevo con la matriz actualizada, "
            "puede generar una secuencia de visita distinta y, en general, una "
            "distancia total igual o mayor a la original."
        ),
    },
    {
        "n": 10,
        "pts": 10,
        "q": "¿Qué información adicional habría que guardar para reconstruir la ruta vial completa entre clientes, no solo la distancia total?",
        "a": (
            "Habría que guardar, para cada par de puntos relevantes, el camino más "
            "corto detallado sobre la red vial original: la secuencia de nodos y "
            "calles intermedias (no solo el valor agregado de distancia), junto con "
            "atributos como sentido de la vía, tiempo estimado o restricciones de "
            "tránsito, para poder dibujar/navegar la ruta real, no solo conocer su longitud."
        ),
    },
]

with tab_preguntas:
    st.subheader("Respuestas — Partes I, II y III")
    total_pts = sum(p["pts"] for p in PREGUNTAS)
    st.caption(f"Preguntas documentadas: {len(PREGUNTAS)} · puntos cubiertos: {total_pts}")
    for p in PREGUNTAS:
        with st.expander(f"Pregunta {p['n']} ({p['pts']} pts) — {p['q']}"):
            st.write(p["a"])
    st.warning(
        "⚠️ El set de preguntas reportado en las imágenes va de la 1 a la 10. "
        "Si la guía menciona 11 preguntas en total, agregue la pregunta faltante "
        "y su respuesta en la lista `PREGUNTAS` de `app.py`."
    )

st.divider()
st.caption("Modelo TSP exacto · PuLP + CBC (sin licencia, equivalente al formulado en AMPL) · Caso 2")
