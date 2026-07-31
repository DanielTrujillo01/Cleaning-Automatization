import re
import unicodedata
import pandas as pd
from rapidfuzz import process, fuzz
from src.mapping.constan_dict import DICCIONARIO_ABREVIATURAS, CONECTORES


def normalizar_texto_profesional(texto, remover_conectores=True):
    if pd.isna(texto) or texto is None:
        return ""

    texto = str(texto).strip().lower()
    texto = ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')
    texto = re.sub(r"[^\w\s]", " ", texto)

    for abrev_regex, palabra_completa in DICCIONARIO_ABREVIATURAS.items():
        texto = re.sub(abrev_regex, palabra_completa, texto)

    texto = re.sub(r"\s+", " ", texto).strip()

    if remover_conectores:
        palabras = [p for p in texto.split() if p not in CONECTORES]
        return " ".join(palabras)

    return texto


def aplicar_mapeo_conservador(serie, diccionario_mapeo):
    """Aplica un diccionario sobre una serie conservando valores originales sin match."""
    return serie.map(diccionario_mapeo).fillna(serie)


def extraer_codigo_4digitos(val):
    if pd.isna(val) or val is None:
        return ""
    texto = str(val).strip()
    if texto.endswith('.0'):
        texto = texto[:-2]
    match = re.search(r'\b\d{4}\b', texto)
    return match.group(0) if match else ""


def actualizar_catalogo_maestro(df, col_codigo, col_texto_limpio, catalogo_actual):
    catalogo_nuevo = catalogo_actual.copy()
    df_validos = df[(df[col_codigo] != "") & (df[col_texto_limpio].notna()) & (df[col_texto_limpio] != "")]
    codigos_desconocidos = set(df_validos[col_codigo]) - set(catalogo_actual.keys())

    if not codigos_desconocidos:
        print("  ✅ Catálogo de códigos cubría el 100% de los registros.")
        return catalogo_nuevo

    print(f"  ⚠️ Se encontraron {len(codigos_desconocidos)} códigos nuevos.")
    df_nuevos = df_validos[df_validos[col_codigo].isin(codigos_desconocidos)]

    nuevos_mapeos = (
        df_nuevos.groupby(col_codigo)[col_texto_limpio]
        .agg(lambda x: x.mode()[0] if not x.empty else "")
        .to_dict()
    )

    catalogo_nuevo.update(nuevos_mapeos)
    for cod, nombre in nuevos_mapeos.items():
        print(f"     [NUEVO CÓDIGO AGREGADO] -> {cod}: '{nombre}'")

    return catalogo_nuevo


def agrupar_por_bloques_robusto(serie, umbral=88):
    conteos = serie.value_counts()
    valores_unicos = sorted([v for v in conteos.index if v != ""])

    mapeo = {}
    bloques = {}

    for valor in valores_unicos:
        primera_letra = valor[0] if len(valor) > 0 else ""
        bloques.setdefault(primera_letra, []).append(valor)

    for letra, miembros_bloque in bloques.items():
        procesados_en_bloque = set()
        miembros_ordenados = sorted(miembros_bloque, key=lambda x: conteos[x], reverse=True)

        for valor in miembros_ordenados:
            if valor in procesados_en_bloque:
                continue

            coincidencias = process.extract(
                valor,
                miembros_ordenados,
                scorer=fuzz.token_sort_ratio,
                score_cutoff=umbral,
                limit=None
            )

            grupo_valido = []
            cant_palabras_valor = len(valor.split())

            for match in coincidencias:
                candidato = match[0]
                if candidato in procesados_en_bloque:
                    continue

                cant_palabras_candidato = len(candidato.split())
                if abs(cant_palabras_valor - cant_palabras_candidato) <= 1:
                    grupo_valido.append(candidato)

            if grupo_valido:
                canonico = max(grupo_valido, key=lambda x: conteos[x])
                for elemento in grupo_valido:
                    mapeo[elemento] = canonico
                    procesados_en_bloque.add(elemento)

    return mapeo


def cargar_diccionario_dinamico(path_csv):
    """Carga un CSV de 2 columnas como un diccionario estandarizado."""
    df = pd.read_csv(path_csv)
    df.columns = [c.strip() for c in df.columns]
    col_k, col_v = df.columns[0], df.columns[1]

    # Normalizar si son strings
    df[col_k] = df[col_k].astype(str).str.strip().apply(normalizar_texto_profesional)
    df[col_v] = df[col_v].astype(str).str.strip().apply(normalizar_texto_profesional)

    return dict(zip(df[col_k], df[col_v]))


# =====================================================================
# NUEVAS FUNCIONES: matching contra catálogo externo (Programa -> Facultad)
# =====================================================================

def emparejar_texto_a_catalogo(serie, catalogo_mapeo, umbral=80, scorer=fuzz.token_sort_ratio):
    """
    Busca, para cada valor único de una serie, la mejor cohincidencia parcial
    dentro de las CLAVES de un catálogo externo ya validado (ej. Programa -> Facultad).

    Recicla la misma lógica de rapidfuzz que 'agrupar_por_bloques_robusto', pero en
    vez de agrupar valores de una serie entre sí, los enfrenta contra un catálogo
    oficial de referencia.

    Args:
        serie: pd.Series con los valores a emparejar (ej. Programa_Clean).
        catalogo_mapeo: dict {texto_catalogo: valor_destino} (ej. {programa: facultad}).
        umbral: score mínimo de cohincidencia (0-100) para aceptar el match.
        scorer: función de rapidfuzz a usar (default token_sort_ratio).

    Returns:
        mapeo_final: dict {valor_original: valor_destino} listo para aplicar.
        trazabilidad: dict {valor_original: (clave_catalogo_match, score)} para auditoría.
    """
    claves_catalogo = list(catalogo_mapeo.keys())
    valores_unicos = [v for v in serie.dropna().unique() if v != ""]

    mapeo_final = {}
    trazabilidad = {}

    if not claves_catalogo:
        return mapeo_final, trazabilidad

    for valor in valores_unicos:
        match = process.extractOne(
            valor,
            claves_catalogo,
            scorer=scorer,
            score_cutoff=umbral
        )
        if match:
            clave_match, score, _ = match
            mapeo_final[valor] = catalogo_mapeo[clave_match]
            trazabilidad[valor] = (clave_match, score)

    return mapeo_final, trazabilidad


def generar_mapa_verificacion_columna_referencia(df, col_fuente, col_destino):
    """
    Arma un agrupamiento de VERIFICACIÓN con TODAS las combinaciones únicas
    de (col_fuente, col_destino) presentes en el df (ej. Programa_Clean vs
    Facultad_Clean, o Actividad_Clean vs Seccion_Clean), sin filtrar por
    vacíos. A diferencia de 'obtener_valores_pendientes' (que solo mira lo
    que falta) o de 'df_fuzzy_hitl' (que solo mira lo que matcheó), este
    reporte cubre el 100% de los datos y sirve para detectar
    INCONSISTENCIAS: un mismo valor de col_fuente mapeado a más de un valor
    distinto de col_destino a lo largo de la base.

    Es genérica: funciona para cualquier par columna_fuente -> columna_destino
    del proyecto (Programa/Facultad, Actividad/Seccion, etc.).

    Args:
        df: DataFrame ya procesado.
        col_fuente: columna de origen (ej. Programa_Clean, Actividad_Clean).
        col_destino: columna a verificar (ej. Facultad_Clean, Seccion_Clean).

    Returns:
        DataFrame con columnas:
            [col_fuente, col_destino, "Cantidad_Registros",
             "Valores_Distintos", "Inconsistente"]
        ordenado por col_fuente y luego por Cantidad_Registros descendente.
        Los vacíos de col_destino se muestran explícitamente como "(VACIO)".
    """
    df_base = df[[col_fuente, col_destino]].copy()
    df_base[col_destino] = df_base[col_destino].replace("", pd.NA)

    conteo = (
        df_base.groupby([col_fuente, col_destino], dropna=False)
        .size()
        .reset_index(name="Cantidad_Registros")
    )
    conteo[col_destino] = conteo[col_destino].fillna("(VACIO)")

    conteo["Valores_Distintos"] = conteo.groupby(col_fuente)[col_destino].transform("nunique")
    conteo["Inconsistente"] = conteo["Valores_Distintos"] > 1

    conteo = conteo.sort_values(
        [col_fuente, "Cantidad_Registros"], ascending=[True, False]
    ).reset_index(drop=True)

    return conteo


# Alias de compatibilidad: el nombre anterior seguía usándose específicamente
# para Programa -> Facultad; ahora la función es genérica pero el alias
# evita romper código previo que ya la importaba con el nombre viejo.
generar_mapa_verificacion_programa_facultad = generar_mapa_verificacion_columna_referencia


def obtener_valores_pendientes(df, col_fuente, col_destino):
    """
    Arma el agrupamiento de diagnóstico: valores NO VACÍOS de 'col_fuente'
    (ej. Programa_Clean) para los cuales 'col_destino' (ej. Facultad_Clean)
    sigue vacía. Incluye TODOS los pendientes, hayan o no encontrado
    cohincidencia en el fuzzy matching (a diferencia del df_fuzzy_hitl, que
    solo trae los que sí superaron el umbral).

    Se ordena por 'Cantidad_Registros' descendente para priorizar en la
    revisión HITL los programas que más registros afectan.

    Args:
        df: DataFrame a inspeccionar.
        col_fuente: columna de origen (ej. Programa_Clean).
        col_destino: columna que se busca completar (ej. Facultad_Clean).

    Returns:
        DataFrame con columnas [col_fuente, "Cantidad_Registros"].
    """
    mask_vacios = df[col_destino].isna() | (df[col_destino] == "")
    serie_pendiente = df.loc[mask_vacios, col_fuente]
    serie_pendiente = serie_pendiente[serie_pendiente.notna() & (serie_pendiente != "")]

    if serie_pendiente.empty:
        return pd.DataFrame(columns=[col_fuente, "Cantidad_Registros"])

    conteos = (
        serie_pendiente.value_counts()
        .reset_index()
    )
    conteos.columns = [col_fuente, "Cantidad_Registros"]
    conteos = conteos.sort_values("Cantidad_Registros", ascending=False).reset_index(drop=True)

    return conteos


def llenar_columna_por_mapeo(df, col_fuente, col_destino, mapeo, solo_vacios=True):
    """
    Aplica un mapeo {valor_col_fuente: valor_a_asignar} sobre 'col_destino',
    tomando como llave los valores de 'col_fuente'.

    Args:
        df: DataFrame a modificar.
        col_fuente: columna que se usa como llave de búsqueda (ej. Programa_Clean).
        col_destino: columna a completar/reemplazar (ej. Facultad_Clean).
        mapeo: dict {valor_col_fuente: valor_a_asignar_en_col_destino}.
        solo_vacios: si True (default, modo CONSERVADOR), solo toca los
            registros donde col_destino está vacío -- nunca pisa un valor
            ya existente. Si False (modo REEMPLAZO), evalúa el mapeo sobre
            TODOS los registros y sobreescribe col_destino en cualquiera
            donde el mapeo tenga un match, tenga o no ya un valor.

        En ambos casos, si un valor de col_fuente no está en el mapeo, el
        valor original de col_destino se conserva (nunca se vacía por falta
        de match).

    Returns:
        df modificado (misma referencia).
    """
    if solo_vacios:
        mask = df[col_destino].isna() | (df[col_destino] == "")
        if not mask.any():
            return df
    else:
        mask = pd.Series(True, index=df.index)

    valores_mapeados = df.loc[mask, col_fuente].map(mapeo)
    df.loc[mask, col_destino] = valores_mapeados.where(
        valores_mapeados.notna(), df.loc[mask, col_destino]
    )

    return df


def reemplazar_columna_por_mapeo(df, col_fuente, col_destino, mapeo):
    """
    Variante EXPLÍCITA de 'llenar_columna_por_mapeo' en modo reemplazo:
    sobreescribe 'col_destino' en TODOS los registros donde el mapeo tenga
    un match (no solo en los vacíos). Se deja como función aparte -- en vez
    de solo un parámetro -- porque es una operación destructiva y conviene
    que sea explícita en el código/llamado, no un booleano que se pueda
    pasar por accidente.

    Los registros sin match en el mapeo conservan su valor original de
    col_destino (nunca se vacían).
    """
    return llenar_columna_por_mapeo(df, col_fuente, col_destino, mapeo, solo_vacios=False)