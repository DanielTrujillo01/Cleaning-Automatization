from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.parent

DATA_INPUT_DIR = BASE_DIR / "data/input"
DATA_OUTPUT_DIR = BASE_DIR / "data/output"

MAPPING_DIR = BASE_DIR / "src/mapping"
HITL_DIR = BASE_DIR / "src/hitl"

print(MAPPING_DIR)


cfg_column_ref = {
    "columna_fuente": "Escuela/Programa Académico_Clean",
    "columna_destino": "Facultad/Instituto/Área_Clean",
    "catalogo_referencia_path": MAPPING_DIR / "dict_programa_facultad.csv",
    "umbral_fuzzy": 80,
    "actualizar": True,
    "solo_completar_vacios": True,
    "diccionarios_mapeo_paths": [
            HITL_DIR / "hitl_pendientes_programa_por_facultad.csv",
        ],
    "fuzzy_out_path": HITL_DIR / "hitl__programa_facultad_reference.csv",
    "pendientes_out_path": HITL_DIR / "hitl_pendientes_programa_por_facultad.csv",
    "mapa_verificacion_out_path": DATA_OUTPUT_DIR / "verificacion_facultad_programa.csv",
    "df_actualizado_out": DATA_OUTPUT_DIR / "db2026_clean_con_facultad.csv",
}
