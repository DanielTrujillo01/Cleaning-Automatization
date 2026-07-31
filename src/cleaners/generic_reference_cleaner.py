import pandas as pd
from src.utils.basic_funtions import (
    cargar_diccionario_dinamico,
    emparejar_texto_a_catalogo,
    llenar_columna_por_mapeo,
    reemplazar_columna_por_mapeo,
    obtener_valores_pendientes,
    generar_mapa_verificacion_columna_referencia,
)


def completar_columna_por_referencia(df, cfg):
    """
    Orquestador GENÉRICO para completar los vacíos de una columna destino a
    partir de una columna fuente, usando cohincidencia parcial (fuzzy) contra
    un catálogo oficial de referencia (fuente -> destino).

    Generaliza la lógica que originalmente vivía en
    'procesar_facultad_por_programa' (Programa -> Facultad) para poder
    reutilizarla con cualquier par de columnas del proyecto, por ejemplo:
        - Programa_Clean  -> Facultad_Clean   (catálogo: dict_programa_facultad.csv)
        - Actividad_Clean  -> Seccion_Clean     (catálogo: dict_actividad_seccion.csv)
        - cualquier otra columna fuente -> columna a completar

    Sigue la misma arquitectura de 2 modos que 'procesar_columna_generica'
    (generic_columns_cleaner.py), para mantener consistencia en el proyecto:

      MODO 1 - Actualización rápida (cfg["actualizar"] = True):
          Aplica diccionario(s) ya corregidos en la revisión HITL
          directamente sobre los vacíos, sin recalcular el fuzzy desde cero.

      MODO 2 - Pipeline completo (cfg["actualizar"] = False / no existe):
          Corre el fuzzy matching desde cero contra el catálogo oficial
          sobre todos los registros con destino vacío, aplica la propuesta
          y la deja guardada para revisión HITL.

    En ambos modos, además, genera 2 reportes de diagnóstico reciclando las
    mismas funciones de basic_funtions.py:
        - Pendientes: valores fuente no vacíos cuyo destino sigue vacío.
        - Mapa de verificación: 100% de las combinaciones fuente->destino,
          marcando inconsistencias (un mismo valor fuente con más de un
          valor destino distinto).

    cfg (dict) - keys esperadas:
        columna_fuente             -> columna de origen ya limpia
                                       (ej. Programa_Clean, Actividad_Clean)
        columna_destino              -> columna a completar
                                       (ej. Facultad_Clean, Seccion_Clean)
        catalogo_referencia_path      -> Path al csv del catálogo oficial
                                       (columna_fuente, columna_destino)
                                       [requerido solo en Modo 2]
        umbral_fuzzy                  -> umbral de cohincidencia 0-100 (default 80)
        actualizar                    -> bool, activa el Modo 1
        solo_completar_vacios          -> bool (default True). Si True (modo
                                       conservador), solo se llenan los
                                       registros donde columna_destino está
                                       vacía. Si False (modo REEMPLAZO), se
                                       sobreescribe columna_destino en TODOS
                                       los registros donde exista match,
                                       tengan o no ya un valor. Aplica tanto
                                       al diccionario manual (Modo 1) como a
                                       la propuesta fuzzy (Modo 2).
        diccionarios_mapeo_paths      -> lista de Path con dict(s) ya revisados en HITL
                                       [usado en Modo 1]
        fuzzy_out_path                 -> Path csv: propuesta fuzzy, solo los que
                                       SÍ superaron el umbral (ambos modos)
        pendientes_out_path            -> Path csv opcional: TODOS los valores fuente
                                       no vacíos cuyo destino sigue vacío, con
                                       conteo de registros afectados (ambos modos)
        mapa_verificacion_out_path     -> Path csv opcional: mapa completo
                                       fuente x destino, marcando inconsistencias
                                       (ambos modos)
        df_actualizado_out             -> Path csv opcional para guardar el df resultante

    Returns:
        df: DataFrame actualizado (misma referencia que el recibido).
        df_fuzzy_hitl: DataFrame de 2 columnas con la propuesta fuzzy para
                       revisión HITL. Los nombres de columnas se arman
                       dinámicamente como f"{columna_fuente}_Detectado" y
                       f"{columna_destino}_Sugerido".
    """
    col_fuente = cfg["columna_fuente"]
    col_destino = cfg["columna_destino"]
    umbral = cfg.get("umbral_fuzzy", 80)
    es_actualizacion = cfg.get("actualizar", False)

    columnas_hitl = [f"{col_fuente}_Detectado", f"{col_destino}_Sugerido"]

    if col_fuente not in df.columns or col_destino not in df.columns:
        print(f"⚠️ Omite procesamiento: faltan columnas '{col_fuente}' o '{col_destino}'.")
        return df, pd.DataFrame(columns=columnas_hitl)

    vacios_antes = int((df[col_destino].isna() | (df[col_destino] == "")).sum())
    print(f"\n🔗 Completando [{col_destino}] a partir de [{col_fuente}] | Vacíos detectados: {vacios_antes}")

    # -------------------------------------------------------------------
    # MODO 1: ACTUALIZACIÓN RÁPIDA (aplica diccionario ya revisado en HITL)
    # -------------------------------------------------------------------
    if es_actualizacion:
        print("  🔄 Modo Actualización Activo")
        diccionarios_paths = cfg.get("diccionarios_mapeo_paths", [])
        solo_vacios = cfg.get("solo_completar_vacios", True)

        if not solo_vacios:
            print("  ⚠️ Modo REEMPLAZO activo: se sobreescribirán registros que ya tenían valor.")

        for path_dict in diccionarios_paths:
            if path_dict.exists():
                print(f"  🔹 Aplicando diccionario HITL revisado: {path_dict.name}")
                dic_map = cargar_diccionario_dinamico(path_dict)
                if solo_vacios:
                    df = llenar_columna_por_mapeo(df, col_fuente, col_destino, dic_map)
                else:
                    df = reemplazar_columna_por_mapeo(df, col_fuente, col_destino, dic_map)
            else:
                print(f"  ⚠️ No se encontró el archivo: {path_dict.name}")

        vacios_despues = int((df[col_destino].isna() | (df[col_destino] == "")).sum())
        print(f"  ✅ Vacíos restantes tras actualización: {vacios_despues}")

        # Regenera la propuesta fuzzy SOLO sobre lo que sigue vacío,
        # para que el ciclo HITL pueda seguir iterando si aún falta cobertura.
        df_fuzzy_hitl = _generar_propuesta_fuzzy(df, col_fuente, col_destino, cfg, umbral, columnas_hitl)
        _reportar_pendientes(df, col_fuente, col_destino, cfg)
        _reportar_verificacion(df, col_fuente, col_destino, cfg)

        if "df_actualizado_out" in cfg:
            df.to_csv(cfg["df_actualizado_out"], index=False)
            print(f"  💾 DataFrame actualizado guardado en: {cfg['df_actualizado_out'].name}")

        return df, df_fuzzy_hitl

    # -------------------------------------------------------------------
    # MODO 2: PIPELINE COMPLETO (fuzzy matching desde cero contra catálogo)
    # -------------------------------------------------------------------
    if "catalogo_referencia_path" not in cfg:
        print("  ⚠️ No se definió 'catalogo_referencia_path'. Se omite el proceso.")
        return df, pd.DataFrame(columns=columnas_hitl)

    df_fuzzy_hitl = _generar_propuesta_fuzzy(df, col_fuente, col_destino, cfg, umbral, columnas_hitl)

    # Aplica la propuesta fuzzy directamente (igual que el paso 4 de
    # procesar_columna_generica); lo que no quede bien puede corregirse
    # y re-aplicarse luego en Modo 1.
    if not df_fuzzy_hitl.empty:
        mapeo_directo = dict(zip(df_fuzzy_hitl[columnas_hitl[0]], df_fuzzy_hitl[columnas_hitl[1]]))
        if cfg.get("solo_completar_vacios", True):
            df = llenar_columna_por_mapeo(df, col_fuente, col_destino, mapeo_directo)
        else:
            df = reemplazar_columna_por_mapeo(df, col_fuente, col_destino, mapeo_directo)

    if "fuzzy_out_path" in cfg:
        df_fuzzy_hitl.to_csv(cfg["fuzzy_out_path"], index=False)
        print(f"  💾 Propuesta Fuzzy guardada para revisión HITL en: {cfg['fuzzy_out_path'].name}")

    if "df_actualizado_out" in cfg:
        df.to_csv(cfg["df_actualizado_out"], index=False)
        print(f"  💾 DataFrame actualizado guardado en: {cfg['df_actualizado_out'].name}")

    vacios_despues = int((df[col_destino].isna() | (df[col_destino] == "")).sum())
    print(f"  ✅ Vacíos restantes tras el fuzzy matching: {vacios_despues}")

    _reportar_pendientes(df, col_fuente, col_destino, cfg)
    _reportar_verificacion(df, col_fuente, col_destino, cfg)

    return df, df_fuzzy_hitl


def _reportar_verificacion(df, col_fuente, col_destino, cfg):
    """
    Función auxiliar reciclada entre ambos modos: genera el mapa de
    verificación fuente x destino (100% de los datos) y lo guarda en
    cfg["mapa_verificacion_out_path"] si fue definido. Alerta si detecta
    inconsistencias (mismo valor fuente con más de un valor destino).
    """
    df_mapa = generar_mapa_verificacion_columna_referencia(df, col_fuente, col_destino)

    n_inconsistentes = int(df_mapa["Inconsistente"].sum())
    if n_inconsistentes:
        n_unicos_inconsistentes = df_mapa.loc[df_mapa["Inconsistente"], col_fuente].nunique()
        print(
            f"  ⚠️ Se detectaron {n_unicos_inconsistentes} valores de '{col_fuente}' con "
            f"'{col_destino}' inconsistente ({n_inconsistentes} combinaciones distintas en total)."
        )
    else:
        print(f"  ✅ Verificación: cada '{col_fuente}' mapea a un único '{col_destino}'.")

    if "mapa_verificacion_out_path" in cfg:
        df_mapa.to_csv(cfg["mapa_verificacion_out_path"], index=False)
        print(f"  💾 Mapa de verificación guardado en: {cfg['mapa_verificacion_out_path'].name}")

    return df_mapa


def _reportar_pendientes(df, col_fuente, col_destino, cfg):
    """
    Función auxiliar reciclada entre ambos modos: calcula el diagnóstico de
    TODOS los valores fuente no vacíos cuyo destino sigue vacío, y lo guarda
    en cfg["pendientes_out_path"] si fue definido.
    """
    df_pendientes = obtener_valores_pendientes(df, col_fuente, col_destino)

    if df_pendientes.empty:
        print("  ✅ Diagnóstico de pendientes: no quedan valores por revisar.")
        return df_pendientes

    total_registros_pendientes = int(df_pendientes["Cantidad_Registros"].sum())
    print(
        f"  📋 Diagnóstico de pendientes: {len(df_pendientes)} valores únicos de "
        f"'{col_fuente}' sin '{col_destino}', afectando {total_registros_pendientes} registros."
    )

    if "pendientes_out_path" in cfg:
        df_pendientes.to_csv(cfg["pendientes_out_path"], index=False)
        print(f"  💾 Diagnóstico de pendientes guardado en: {cfg['pendientes_out_path'].name}")

    return df_pendientes


def _generar_propuesta_fuzzy(df, col_fuente, col_destino, cfg, umbral, columnas_hitl):
    """
    Función auxiliar reciclada entre ambos modos: corre el fuzzy matching de
    los valores fuente contra el catálogo oficial, y arma el df de 2
    columnas para revisión HITL.

    Si cfg["solo_completar_vacios"] es True (default), solo evalúa los
    registros donde el destino sigue vacío. Si es False, evalúa TODOS los
    registros (incluyendo los que ya tienen un valor), porque en modo
    reemplazo la intención es poder corregir también lo que ya está lleno.
    """
    if "catalogo_referencia_path" not in cfg:
        return pd.DataFrame(columns=columnas_hitl)

    catalogo_ref = cargar_diccionario_dinamico(cfg["catalogo_referencia_path"])
    solo_vacios = cfg.get("solo_completar_vacios", True)

    if solo_vacios:
        mask_objetivo = df[col_destino].isna() | (df[col_destino] == "")
    else:
        mask_objetivo = pd.Series(True, index=df.index)

    serie_objetivo = df.loc[mask_objetivo, col_fuente]

    if serie_objetivo.empty:
        print("  ✅ No hay registros pendientes por completar.")
        return pd.DataFrame(columns=columnas_hitl)

    mapeo_destino, _trazabilidad = emparejar_texto_a_catalogo(
        serie_objetivo, catalogo_ref, umbral=umbral
    )

    if not mapeo_destino:
        print(f"  ⚠️ Ningún valor pendiente superó el umbral de cohincidencia ({umbral}%).")
        return pd.DataFrame(columns=columnas_hitl)

    df_fuzzy_hitl = pd.DataFrame(list(mapeo_destino.items()), columns=columnas_hitl)
    print(f"  🔹 {len(df_fuzzy_hitl)} valores nuevos emparejados vía fuzzy (umbral {umbral}%).")

    return df_fuzzy_hitl