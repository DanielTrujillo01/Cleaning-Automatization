"""
config.py
---------
Configuración global y definición modular de pipelines por columna.
"""

from pathlib import Path

# -------------------------------------------------------------------
# 1. Rutas del Proyecto
# -------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent.parent

INPUT_DIR = BASE_DIR / "data/input"
MAPPING_DIR = BASE_DIR / "src/mapping"
HITL_DIR = BASE_DIR / "src/hitl"
OUTPUT_DF_DIR = BASE_DIR / "data/output"
OUTPUT_FUZZY_DIR = BASE_DIR / "src/hitl"

PATH_BASE2026 = INPUT_DIR / "base2026.csv"
PATH_OUT_BASE_CLEAN = OUTPUT_DF_DIR / "db2026_clean.csv"



# -------------------------------------------------------------------
# 2. RECETAS DE LIMPIEZA POR COLUMNA (Pipeline Genérico)
# -------------------------------------------------------------------
# Puedes agregar cuántas columnas quieras y definir sus pasos específicos.
"""
----Ejemplo de caso de uso:
    {
        "columna_origen": "columna de entrada",
        "columna_destino": "columna de salida para las transformaciones",
        "actualizar": booleano (True/False) para activar el modo actualización rápida,
        "remover_conectores": booleano (True/False) para eliminar conectores comunes,
        "extraer_codigo": booleano (True/False) para extraer códigos numéricos de 4 dígitos,
        "catalogo_codigo_path": Path al archivo CSV que contiene el catálogo de códigos",
        "catalogo_codigo_out": Path al archivo CSV donde se guardará el catálogo actualizado",
        "diccionarios_mapeo_paths": [
            Paths de los archivos CSV que contienen los diccionarios de reemplazo manual
            separados por comas, cada archivo debe tener dos columnas: "original" y "canonico"
        ],
        "aplicar_fuzzy": booleano (True/False) para aplicar agrupamiento Fuzzy después de las transformaciones,
        "umbral_fuzzy": valor numérico (0-100) que define el umbral de similitud para el agrupamiento Fuzzy,
        "fuzzy_out_path": Path al archivo CSV donde se guardará el diccionario de agrupamiento Fuzzy generado"
    },
"""
PIPELINE_COLUMNAS = [
    {
        "columna_origen": "Actividad",
        "columna_destino": "Actividad_Clean",
        "actualizar": True,
        "diccionarios_mapeo_paths": [
                    INPUT_DIR / "dict_actividades.csv"
                ],
        "remover_conectores": True,
        "extraer_codigo": False,
        "aplicar_fuzzy": True,
        "umbral_fuzzy": 88,
        "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_actividad.csv"
    },
#     {
#         "columna_origen": "Seccion",
#         "columna_destino": "Seccion_Clean",
#         "actualizar": False,
#         "remover_conectores": True,
#         "extraer_codigo": False,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_seccion.csv"
#     },
#         {
#         "columna_origen": "Tipo Documento",
#         "columna_destino": "Tipo Documento_Clean",
#         "actualizar": False,
#         "remover_conectores": True,
#         "extraer_codigo": False,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_tipo_documento.csv"
#     },
#     {
#         "columna_origen": "Estamento",
#         "columna_destino": "Estamento_Clean",
#         "actualizar": False,
#         "remover_conectores": True,
#         "extraer_codigo": False,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_estamento.csv"
#     },
#     {
#         "columna_origen": "Programa Academico/ Area /Dependencia",
#         "columna_destino": "Programa Academico/ Area /Dependencia_Clean",
#         "actualizar": False,
#         "remover_conectores": True,
#         "catalogo_codigo_path": MAPPING_DIR / "dict_codigo_programa.csv",
#         "catalogo_codigo_out": OUTPUT_DF_DIR / "dict_codigo_programa.csv",
#         "extraer_codigo": True,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_programa.csv"
#     },
#     {
#         "columna_origen": "Facultad",
#         "columna_destino": "Facultad_Clean",
#         "actualizar": False,
#         "remover_conectores": True,
#         "extraer_codigo": False,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_facultad.csv"
#     },
#     {
#         "columna_origen": "Sede",
#         "columna_destino": "Sede_Clean",
#         "actualizar": False,
#         "remover_conectores": True,
#         "extraer_codigo": False,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_sede.csv"
#     },
#         {
#         "columna_origen": "Sexo",
#         "columna_destino": "Sexo_Clean",
#         "actualizar": False,
#         "remover_conectores": True,
#         "extraer_codigo": False,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_sexo.csv"
# },
]


#    {
#         "columna_origen": "Facultad",
#         "columna_destino": "Facultad_Clean",
#         "actualizar": False,
#         "diccionarios_mapeo_paths": [
#             MAPPING_DIR / "dict_facultades.csv",
#         ],
#         "remover_conectores": True,
#         "extraer_codigo": False,
#         "aplicar_fuzzy": True,
#         "umbral_fuzzy": 88,
#         "fuzzy_out_path": OUTPUT_FUZZY_DIR / "hitl_diccionario_facultad.csv"
#     },