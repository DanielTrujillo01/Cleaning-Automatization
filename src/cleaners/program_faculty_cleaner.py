import pandas as pd
from src.utils.basic_funtions import (
    cargar_diccionario_dinamico,
    emparejar_texto_a_catalogo,
    llenar_columna_por_mapeo,
    obtener_valores_pendientes,
    generar_mapa_verificacion_programa_facultad,
)


def procesar_facultad_por_programa(df, cfg):
    """
    Orquestador que completa los vacíos de la columna Facultad (limpia) usando
    cohincidencia parcial (fuzzy) de la columna Programa contra el catálogo
    oficial Programa -> Facultad.

    Sigue la misma arquitectura de 2 modos que 'procesar_columna_generica'
    (generic_columns_cleaner.py), para mantener consistencia en el proyecto:

      MODO 1 - Actualización rápida (cfg["actualizar"] = True):
          Aplica un diccionario ya corregido en la revisión HITL
          (Programa_Detectado -> Facultad_Sugerida) directamente sobre los
          vacíos, sin volver a correr el fuzzy desde cero.

      MODO 2 - Pipeline completo (cfg["actualizar"] = False / no existe):
          Corre el fuzzy matching desde cero contra el catálogo oficial sobre
          TODOS los registros con Facultad vacía, aplica la propuesta y la
          deja guardada para revisión HITL.

    cfg (dict) - keys esperadas:
        columna_programa         -> nombre columna Programa ya limpia (fuente)
        columna_facultad          -> nombre columna Facultad ya limpia (a completar)
        catalogo_facultad_path     -> Path al csv del catálogo oficial (Programa, Facultad)
                                      [requerido solo en Modo 2]
        umbral_fuzzy               -> umbral de cohincidencia 0-100 (default 80)
        actualizar                 -> bool, activa el Modo 1
        diccionarios_mapeo_paths   -> lista de Path con dict(s) ya revisados en HITL
                                      [usado en Modo 1]
        fuzzy_out_path             -> Path csv donde se guarda la propuesta fuzzy
                                      (solo los que SÍ superaron el umbral) (ambos modos)
        pendientes_out_path        -> Path csv opcional: TODOS los Programa no vacíos
                                      cuya Facultad sigue vacía (hayan o no matcheado),
                                      con conteo de registros afectados (ambos modos)
        mapa_verificacion_out_path -> Path csv opcional: TODAS las combinaciones únicas
                                      Programa x Facultad presentes en el df (incluye
                                      vacíos), marcando inconsistencias -mismo Programa
                                      con más de una Facultad distinta- (ambos modos)
        df_actualizado_out         -> Path csv opcional para guardar el df resultante

    Returns:
        df: DataFrame actualizado (misma referencia que el recibido).
        df_fuzzy_hitl: DataFrame de 2 columnas (Programa_Detectado, Facultad_Sugerida)
                       para la revisión humana (HITL).
    """
    col_prog = cfg["columna_programa"]
    col_fac = cfg["columna_facultad"]
    umbral = cfg.get("umbral_fuzzy", 80)
    es_actualizacion = cfg.get("actualizar", False)

    columnas_hitl = ["Programa_Detectado", "Facultad_Sugerida"]

    if col_prog not in df.columns or col_fac not in df.columns:
        print(f"⚠️ Omite procesamiento: faltan columnas '{col_prog}' o '{col_fac}'.")
        return df, pd.DataFrame(columns=columnas_hitl)

    vacios_antes = int((df[col_fac].isna() | (df[col_fac] == "")).sum())
    print(f"\n🎓 Completando [{col_fac}] a partir de [{col_prog}] | Vacíos detectados: {vacios_antes}")

    # -------------------------------------------------------------------
    # MODO 1: ACTUALIZACIÓN RÁPIDA (aplica diccionario ya revisado en HITL)
    # -------------------------------------------------------------------
    if es_actualizacion:
        print("  🔄 Modo Actualización Activo")
        diccionarios_paths = cfg.get("diccionarios_mapeo_paths", [])

        for path_dict in diccionarios_paths:
            if path_dict.exists():
                print(f"  🔹 Aplicando diccionario HITL revisado: {path_dict.name}")
                dic_map = cargar_diccionario_dinamico(path_dict)
                df = llenar_columna_por_mapeo(df, col_prog, col_fac, dic_map)
            else:
                print(f"  ⚠️ No se encontró el archivo: {path_dict.name}")

        vacios_despues = int((df[col_fac].isna() | (df[col_fac] == "")).sum())
        print(f"  ✅ Vacíos restantes tras actualización: {vacios_despues}")

        # Regenera la propuesta fuzzy SOLO sobre lo que sigue vacío,
        # para que el ciclo HITL pueda seguir iterando si aún falta cobertura.
        df_fuzzy_hitl = _generar_propuesta_fuzzy(df, col_prog, col_fac, cfg, umbral, columnas_hitl)
        _reportar_pendientes(df, col_prog, col_fac, cfg)
        _reportar_verificacion(df, col_prog, col_fac, cfg)

        if "df_actualizado_out" in cfg:
            df.to_csv(cfg["df_actualizado_out"], index=False)
            print(f"  💾 DataFrame actualizado guardado en: {cfg['df_actualizado_out'].name}")

        return df, df_fuzzy_hitl

    # -------------------------------------------------------------------
    # MODO 2: PIPELINE COMPLETO (fuzzy matching desde cero contra catálogo)
    # -------------------------------------------------------------------
    if "catalogo_facultad_path" not in cfg:
        print("  ⚠️ No se definió 'catalogo_facultad_path'. Se omite el proceso.")
        return df, pd.DataFrame(columns=columnas_hitl)

    df_fuzzy_hitl = _generar_propuesta_fuzzy(df, col_prog, col_fac, cfg, umbral, columnas_hitl)

    # Aplica la propuesta fuzzy directamente (igual que el paso 4 de
    # procesar_columna_generica), dejando también el csv para revisión HITL:
    # lo que no quede bien puede corregirse y re-aplicarse luego en Modo 1.
    if not df_fuzzy_hitl.empty:
        mapeo_directo = dict(zip(df_fuzzy_hitl[columnas_hitl[0]], df_fuzzy_hitl[columnas_hitl[1]]))
        df = llenar_columna_por_mapeo(df, col_prog, col_fac, mapeo_directo)

    if "fuzzy_out_path" in cfg:
        df_fuzzy_hitl.to_csv(cfg["fuzzy_out_path"], index=False)
        print(f"  💾 Propuesta Fuzzy guardada para revisión HITL en: {cfg['fuzzy_out_path'].name}")

    if "df_actualizado_out" in cfg:
        df.to_csv(cfg["df_actualizado_out"], index=False)
        print(f"  💾 DataFrame actualizado guardado en: {cfg['df_actualizado_out'].name}")

    vacios_despues = int((df[col_fac].isna() | (df[col_fac] == "")).sum())
    print(f"  ✅ Vacíos restantes tras el fuzzy matching: {vacios_despues}")

    _reportar_pendientes(df, col_prog, col_fac, cfg)
    _reportar_verificacion(df, col_prog, col_fac, cfg)

    return df, df_fuzzy_hitl


def _reportar_verificacion(df, col_prog, col_fac, cfg):
    """
    Función auxiliar reciclada entre ambos modos: genera el mapa de
    verificación Programa x Facultad (100% de los datos) y lo guarda en
    cfg["mapa_verificacion_out_path"] si fue definido. Además alerta si
    detecta inconsistencias (mismo Programa con más de una Facultad).
    """
    df_mapa = generar_mapa_verificacion_programa_facultad(df, col_prog, col_fac)

    n_inconsistentes = int(df_mapa["Inconsistente"].sum())
    if n_inconsistentes:
        n_programas_inconsistentes = df_mapa.loc[df_mapa["Inconsistente"], col_prog].nunique()
        print(
            f"  ⚠️ Se detectaron {n_programas_inconsistentes} programas con Facultad "
            f"inconsistente ({n_inconsistentes} combinaciones distintas en total)."
        )
    else:
        print("  ✅ Verificación: cada Programa mapea a una única Facultad.")

    if "mapa_verificacion_out_path" in cfg:
        df_mapa.to_csv(cfg["mapa_verificacion_out_path"], index=False)
        print(f"  💾 Mapa de verificación guardado en: {cfg['mapa_verificacion_out_path'].name}")

    return df_mapa


def _reportar_pendientes(df, col_prog, col_fac, cfg):
    """
    Función auxiliar reciclada entre ambos modos: calcula el diagnóstico de
    TODOS los Programa no vacíos cuya Facultad sigue vacía (con match fuzzy
    o sin él), y lo guarda en cfg["pendientes_out_path"] si fue definido.
    """
    df_pendientes = obtener_valores_pendientes(df, col_prog, col_fac)

    if df_pendientes.empty:
        print("  ✅ Diagnóstico de pendientes: no quedan programas por revisar.")
        return df_pendientes

    total_registros_pendientes = int(df_pendientes["Cantidad_Registros"].sum())
    print(
        f"  📋 Diagnóstico de pendientes: {len(df_pendientes)} programas únicos sin "
        f"Facultad, afectando {total_registros_pendientes} registros."
    )

    if "pendientes_out_path" in cfg:
        df_pendientes.to_csv(cfg["pendientes_out_path"], index=False)
        print(f"  💾 Diagnóstico de pendientes guardado en: {cfg['pendientes_out_path'].name}")

    return df_pendientes


def _generar_propuesta_fuzzy(df, col_prog, col_fac, cfg, umbral, columnas_hitl):
    """
    Función auxiliar reciclada entre ambos modos: corre el fuzzy matching de los
    valores de Programa (solo donde Facultad sigue vacía) contra el catálogo
    oficial, y arma el df de 2 columnas para revisión HITL.
    """
    if "catalogo_facultad_path" not in cfg:
        return pd.DataFrame(columns=columnas_hitl)

    catalogo_prog_fac = cargar_diccionario_dinamico(cfg["catalogo_facultad_path"])

    mask_vacios = df[col_fac].isna() | (df[col_fac] == "")
    serie_pendiente = df.loc[mask_vacios, col_prog]

    if serie_pendiente.empty:
        print("  ✅ No hay registros pendientes por completar.")
        return pd.DataFrame(columns=columnas_hitl)

    mapeo_facultad, _trazabilidad = emparejar_texto_a_catalogo(
        serie_pendiente, catalogo_prog_fac, umbral=umbral
    )

    if not mapeo_facultad:
        print(f"  ⚠️ Ningún programa pendiente superó el umbral de cohincidencia ({umbral}%).")
        return pd.DataFrame(columns=columnas_hitl)

    df_fuzzy_hitl = pd.DataFrame(list(mapeo_facultad.items()), columns=columnas_hitl)
    print(f"  🔹 {len(df_fuzzy_hitl)} programas nuevos emparejados vía fuzzy (umbral {umbral}%).")

    return df_fuzzy_hitl