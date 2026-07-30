import pandas as pd
from src.utils.basic_funtions import (
    normalizar_texto_profesional,
    aplicar_mapeo_conservador,
    extraer_codigo_4digitos,
    cargar_diccionario_dinamico,
    actualizar_catalogo_maestro,
    agrupar_por_bloques_robusto,
)

def procesar_columna_generica(df, cfg_col):
    """
    Función orquestadora genérica con soporte para modo actualización rápida.
    """
    col_orig = cfg_col["columna_origen"]
    col_dest = cfg_col["columna_destino"]
    es_actualizacion = cfg_col.get("actualizar", False)

    # -------------------------------------------------------------------
    # MODO 1: ACTUALIZACIÓN RÁPIDA (Iterativo sobre datos ya normalizados)
    # -------------------------------------------------------------------
    if es_actualizacion:
        print(f"\n🔄 Modo Actualización Activo en columna: [{col_dest}]")

        if col_dest not in df.columns:
            print(f"⚠️ La columna '{col_dest}' no existe en el DataFrame. Se usará '{col_orig}' como base.")
            df[col_dest] = df[col_orig].apply(
                lambda x: normalizar_texto_profesional(x, remover_conectores=cfg_col.get("remover_conectores", True))
            )

        # Aplicar diccionarios de reemplazo manual
        diccionarios_paths = cfg_col.get("diccionarios_mapeo_paths", [])
        for path_dict in diccionarios_paths:
            if path_dict.exists():
                print(f"  🔹 Aplicando diccionario de reemplazo: {path_dict.name}")
                dic_map = cargar_diccionario_dinamico(path_dict)
                df[col_dest] = aplicar_mapeo_conservador(df[col_dest], dic_map)
            else:
                print(f"  ⚠️ No se encontró el archivo: {path_dict.name}")

        # Regenerar agrupación Fuzzy para evaluar cómo quedó
        if cfg_col.get("aplicar_fuzzy", False):
            umbral = cfg_col.get("umbral_fuzzy", 88)
            print(f"  🔹 Generando nuevo agrupamiento Fuzzy (Umbral: {umbral})...")
            dic_fuzzy = agrupar_por_bloques_robusto(df[col_dest], umbral=umbral)

            if "fuzzy_out_path" in cfg_col:
                df_fuz = pd.DataFrame(list(dic_fuzzy.items()), columns=["Original", "Canonico"])
                df_fuz.to_csv(cfg_col["fuzzy_out_path"], index=False)
                print(f"  💾 Nueva propuesta Fuzzy guardada en: {cfg_col['fuzzy_out_path'].name}")

        return df  

    # -------------------------------------------------------------------
    # MODO 2: PIPELINE COMPLETO (Procesamiento desde cero)
    # -------------------------------------------------------------------
    if col_orig not in df.columns:
        print(f"⚠️ Omite procesamiento: La columna '{col_orig}' no existe.")
        return df

    print(f"\n⚙️ Procesando columna desde cero: [{col_orig}] -> [{col_dest}]")

    # 1. Normalización de texto básica
    df[col_dest] = df[col_orig].apply(
        lambda x: normalizar_texto_profesional(x, remover_conectores=cfg_col.get("remover_conectores", True))
    )

    # 2. Extracción de código (Opcional)
    if cfg_col.get("extraer_codigo", False) and "catalogo_codigo_path" in cfg_col:
        print("  🔹 Extrayendo códigos numéricos...")
        col_cod_temp = f"_code_{col_orig}"
        df[col_cod_temp] = df[col_orig].apply(extraer_codigo_4digitos)

        dic_cat_df = pd.read_csv(cfg_col["catalogo_codigo_path"], dtype=str)
        dic_cat_df.columns = [c.strip() for c in dic_cat_df.columns]
        col_k, col_v = dic_cat_df.columns[0], dic_cat_df.columns[1]

        dic_cat = dict(zip(dic_cat_df[col_k].str.strip(), dic_cat_df[col_v].str.strip()))

        dic_cat_actualizado = actualizar_catalogo_maestro(df, col_cod_temp, col_dest, dic_cat)
        mapeados = aplicar_mapeo_conservador(df[col_cod_temp], dic_cat_actualizado)
        df[col_dest] = mapeados.where(mapeados != "", df[col_dest])

        if "catalogo_codigo_out" in cfg_col:
            df_out = pd.DataFrame(list(dic_cat_actualizado.items()), columns=["Codigo", "Programa"])
            df_out.to_csv(cfg_col["catalogo_codigo_out"], index=False)
            print(f"  💾 Catálogo de códigos guardado en: {cfg_col['catalogo_codigo_out'].name}")

        df.drop(columns=[col_cod_temp], inplace=True)

    # 3. Aplicar diccionarios
    diccionarios_paths = cfg_col.get("diccionarios_mapeo_paths", [])
    for path_dict in diccionarios_paths:
        if path_dict.exists():
            print(f"  🔹 Aplicando diccionario de reemplazo: {path_dict.name}")
            dic_map = cargar_diccionario_dinamico(path_dict)
            df[col_dest] = aplicar_mapeo_conservador(df[col_dest], dic_map)

    # 4. Agrupación Fuzzy
    if cfg_col.get("aplicar_fuzzy", False):
        umbral = cfg_col.get("umbral_fuzzy", 88)
        print(f"  🔹 Generando agrupamiento Fuzzy (Umbral: {umbral})...")
        dic_fuzzy = agrupar_por_bloques_robusto(df[col_dest], umbral=umbral)
        df[col_dest] = aplicar_mapeo_conservador(df[col_dest], dic_fuzzy)

        if "fuzzy_out_path" in cfg_col:
            df_fuz = pd.DataFrame(list(dic_fuzzy.items()), columns=["Original", "Canonico"])
            df_fuz.to_csv(cfg_col["fuzzy_out_path"], index=False)
            print(f"  💾 Diccionario Fuzzy guardado en: {cfg_col['fuzzy_out_path'].name}")

    return df