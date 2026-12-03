"""Interfaz interactiva para revisar y aplicar agrupamientos fuzzy."""

from pathlib import Path

import pandas as pd
import streamlit as st

from src.config import generic_column_clean as cfg
from src.cleaners.generic_columns_cleaner import procesar_columna_generica
from src.utils.basic_funtions import (
    agrupar_por_bloques_robusto,
)


st.set_page_config(page_title="Revisión de agrupamientos", layout="wide")
st.title("Revisión iterativa del agrupamiento")
st.caption("Edita los canónicos, aplica los cambios a la base y vuelve a generar la propuesta.")


def _propuesta(serie, config):
    umbral = config.get("umbral_fuzzy", 88)
    mapeo = agrupar_por_bloques_robusto(serie.fillna("").astype(str), umbral=umbral)
    return pd.DataFrame(mapeo.items(), columns=["Original", "Canonico"])

configuraciones = cfg.PIPELINE_COLUMNAS
if not configuraciones:
    st.error("No hay columnas configuradas en PIPELINE_COLUMNAS.")
    st.stop()

etiquetas = [f"{c['columna_origen']} → {c['columna_destino']}" for c in configuraciones]
seleccion = st.selectbox("Columna a revisar", range(len(configuraciones)), format_func=lambda i: etiquetas[i])
config = configuraciones[seleccion]

base_path = st.text_input("Archivo base CSV", str(cfg.PATH_BASE2026))
salida_path = st.text_input("Archivo actualizado", str(cfg.OUTPUT_DF_DIR / "db2026_actualizado.csv"))
dict_path = config.get("fuzzy_out_path")

if "df_base" not in st.session_state or st.session_state.get("active_config") != seleccion:
    try:
        st.session_state.df_base = pd.read_csv(base_path)
        st.session_state.active_config = seleccion
        st.session_state.iteracion = 0
        st.session_state.pop("propuesta", None)
    except Exception as exc:
        st.error(f"No se pudo leer la base: {exc}")
        st.stop()

df_base = st.session_state.df_base
columna = config["columna_destino"]

if st.button("Generar agrupamiento inicial", type="primary") or "propuesta" not in st.session_state:
    trabajo = df_base.copy()
    # El pipeline deja listo el campo limpio y genera la propuesta actual.
    trabajo = procesar_columna_generica(trabajo, config)
    st.session_state.df_base = trabajo
    st.session_state.propuesta = _propuesta(trabajo[columna], config)

st.subheader(f"Iteración {st.session_state.get('iteracion', 0) + 1}")
if "propuesta" in st.session_state:
    propuesta = st.session_state.propuesta.copy()
    if propuesta.empty:
        st.success("No se encontraron más pares para revisar.")
    else:
        st.write(f"{len(propuesta)} pares propuestos")
        editada = st.data_editor(
            propuesta,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Original": st.column_config.TextColumn("Texto detectado", disabled=True),
                "Canonico": st.column_config.TextColumn("Canónico", required=True),
            },
            key=f"editor_{seleccion}_{st.session_state.iteracion}",
        )
        aplicar = st.button("Aplicar correcciones y regenerar agrupamiento")
        if aplicar:
            if editada["Canonico"].isna().any() or editada["Canonico"].astype(str).str.strip().eq("").any():
                st.error("Cada texto canónico debe tener un valor.")
            else:
                pares = dict(zip(editada["Original"], editada["Canonico"].astype(str).str.strip()))
                # Mantiene el diccionario revisado para la próxima ejecución del pipeline.
                anteriores = {}
                if dict_path and Path(dict_path).exists():
                    anterior_df = pd.read_csv(dict_path).fillna("")
                    if len(anterior_df.columns) >= 2:
                        anteriores.update(zip(anterior_df.iloc[:, 0].astype(str), anterior_df.iloc[:, 1].astype(str)))
                anteriores.update(pares)
                serie = st.session_state.df_base[columna]
                st.session_state.df_base[columna] = serie.map(pares).fillna(serie)
                Path(salida_path).parent.mkdir(parents=True, exist_ok=True)
                st.session_state.df_base.to_csv(salida_path, index=False)
                if dict_path:
                    Path(dict_path).parent.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(anteriores.items(), columns=["Original", "Canonico"]).to_csv(dict_path, index=False)
                st.session_state.iteracion += 1
                st.session_state.propuesta = _propuesta(st.session_state.df_base[columna], config)
                st.success(f"Base actualizada en {salida_path}. Se generó una nueva propuesta.")
                st.rerun()
