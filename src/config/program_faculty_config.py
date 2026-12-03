from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DATA_DIR = BASE_DIR / "data"
MAPPING_DIR = BASE_DIR / "src/mapping"
HITL_DIR = BASE_DIR / "src/hitl"

# -------------------------------------------------------------------
# CONFIG - Modo 2: Pipeline completo (primera corrida, desde cero)
# -------------------------------------------------------------------
cfg_column_ref = {
    "columna_fuente": "Escuela/Programa Académico_Clean",
    "columna_destino": "Facultad/Instituto/Área_Clean",
    "catalogo_referencia_path": MAPPING_DIR / "dict_programa_facultad.csv",
    "umbral_fuzzy": 80,
    "actualizar": False,
    "diccionarios_mapeo_paths": [
            HITL_DIR / "hitl_pendientes_programa_por_facultad.csv",
        ],
    "solo_completar_vacios": True,
    "fuzzy_out_path": HITL_DIR / "hitl_facultad_por_programa.csv",
    "pendientes_out_path": HITL_DIR / "pendientes_facultad_por_programa.csv",
    "mapa_verificacion_out_path": DATA_DIR / "output",
    "df_actualizado_out": DATA_DIR / "output/db2026_clean_con_facultad.csv",
}

"""
cfg_facultad = {
    "columna_programa": "Programa Academico/ Area /Dependencia_Clean",
    "columna_facultad": "Facultad_Clean",
    "catalogo_facultad_path": MAPPING_DIR / "dict_programa_facultad.csv",
    "umbral_fuzzy": 80,
    "diccionarios_mapeo_paths": [
        DATA_DIR / "input/dict_dependencia.csv",
    ],
    "actualizar": False,
    "fuzzy_out_path": HITL_DIR / "hitl_facultad_por_programa.csv",
    "pendientes_out_path": HITL_DIR / "pendientes_facultad_por_programa.csv",
    "df_actualizado_out": DATA_DIR / "output/db2026_clean_con_facultad.csv",
}

db2026_clean, df_hitl_facultad = procesar_facultad_por_programa(db2026_clean, cfg_facultad)

# -> Revisas manualmente 'data/output/hitl_facultad_por_programa.csv':
#    corriges los pares (Programa_Detectado, Facultad_Sugerida) que no quedaron bien,
#    y ese mismo archivo corregido lo vuelves a apuntar en el Modo 1.

# -------------------------------------------------------------------
# CONFIG - Modo 1: Actualización rápida (con el csv ya corregido a mano)
# -------------------------------------------------------------------
cfg_facultad_update = {
    "columna_programa": "Programa Academico/ Area /Dependencia_Clean",
    "columna_facultad": "Facultad_Clean",
    "actualizar": True,
    "diccionarios_mapeo_paths": [
        HITL_DIR / "hitl_facultad_por_programa.csv",  # ya corregido
    ],
    "catalogo_facultad_path": MAPPING_DIR / "dict_programa_facultad.csv"    ,
    "umbral_fuzzy": 80,
    "fuzzy_out_path": HITL_DIR / "hitl_facultad_por_programa_v2.csv",
    "df_actualizado_out": DATA_DIR / "output/db2026_clean_con_facultad.csv",
}

db2026_clean, df_hitl_facultad_v2 = procesar_facultad_por_programa(db2026_clean, cfg_facultad_update)
"""