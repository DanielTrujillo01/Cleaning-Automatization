from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.parent

DATA_INPUT_DIR = BASE_DIR / "data/input"
DATA_OUTPUT_DIR = BASE_DIR / "data/output"

MAPPING_DIR = BASE_DIR / "src/mapping"
HITL_DIR = BASE_DIR / "src/hitl"

print(MAPPING_DIR)


cfg_column_ref = {
    "columna_fuente": "Actividad_Clean",
    "columna_destino": "Seccion_Clean",
    "catalogo_referencia_path": DATA_INPUT_DIR / "dict_actividad_seccion.csv",
    "umbral_fuzzy": 80,
    "actualizar": True,
    "solo_completar_vacios": False,
    "diccionarios_mapeo_paths":[
        DATA_INPUT_DIR / "dict_actividad_seccion.csv",
    ], 
    "fuzzy_out_path": HITL_DIR / "hitl_actividad_seccion_reference.csv",
    "pendientes_out_path": HITL_DIR / "hitl_pendientes_seccion_por_actividad.csv",
    "mapa_verificacion_out_path": DATA_OUTPUT_DIR / "verificacion_actividad_seccion.csv",
    "df_actualizado_out": DATA_OUTPUT_DIR / "db2026_clean_con_seccion.csv",
}
