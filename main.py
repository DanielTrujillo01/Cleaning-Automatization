"""
main.py
-------
Ejecución del pipeline dinámico genérico sobre N columnas.
"""

import pandas as pd
from src.config import (
    generic_column_clean as cfg,
    program_faculty_config as cfg_facultad,
)
from src.cleaners import (
    generic_columns_cleaner,
    program_faculty_cleaner,
)


def run_pipeline_generic():
    print("🚀 Iniciando Pipeline Genérico...")
    db = pd.read_csv(cfg.PATH_BASE2026)

    # Evaluar si alguna columna está en modo actualización
    hay_actualizaciones = any(
        c.get("actualizar", False) for c in cfg.PIPELINE_COLUMNAS
    )

    for config_col in cfg.PIPELINE_COLUMNAS:
        db = generic_columns_cleaner.procesar_columna_generica(db, config_col)

    # Asignar la ruta de guardado correspondiente
    ruta_salida = cfg.OUTPUT_DF_DIR / (
        "db2026_actualizado.csv"
        if hay_actualizaciones
        else "db2026_clean.csv"
    )

    db.to_csv(ruta_salida, index=False)
    print(f"\n💾 Guardado exitoso en: {ruta_salida.name}")


def run_faculty_pipeline():
    print("🚀 Iniciando Pipeline de Facultad por Programa...")
    db = pd.read_csv(cfg.PATH_BASE2026)

    # Ejecutar el pipeline de facultad por programa
    db, df_hitl_facultad = (
        program_faculty_cleaner.procesar_facultad_por_programa(
            db,
            cfg_facultad.cfg_facultad,
        )
    )

    # Guardar resultados
    db.to_csv(cfg_facultad.cfg_facultad["df_actualizado_out"], index=False)
    df_hitl_facultad.to_csv(
        cfg_facultad.cfg_facultad["fuzzy_out_path"],
        index=False,
    )

    print(
        f"\n💾 Guardado exitoso en: "
        f"{cfg_facultad.cfg_facultad['df_actualizado_out'].name}"
    )
    print(
        f"💾 Diccionario Fuzzy guardado en: "
        f"{cfg_facultad.cfg_facultad['fuzzy_out_path'].name}"
    )


def main():
    while True:
        print("\n====================================")
        print("        MENÚ DE PIPELINES")
        print("====================================")
        print("1. Pipeline genérico")
        print("2. Pipeline Facultad por Programa")
        print("0. Salir")

        opcion = input("\nSeleccione una opción: ").strip()

        if opcion == "1":
            run_pipeline_generic()
            break
        elif opcion == "2":
            run_faculty_pipeline()
            break
        elif opcion == "0":
            print("👋 Saliendo...")
            break
        else:
            print("❌ Opción inválida. Intente nuevamente.")


if __name__ == "__main__":
    main()