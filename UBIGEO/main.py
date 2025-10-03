import tabula
import pandas as pd

ruta_pdf = "data.pdf"

try:
   lista_de_tablas = tabula.read_pdf(ruta_pdf, pages="all")

   if lista_de_tablas:
      print(f"Se han leído {len(lista_de_tablas)} tablas del PDF\n")

      # Lista para almacenar los datos limpios
      datos_limpios = []

      # Procesar cada tabla
      for i, tabla in enumerate(lista_de_tablas, start=1):
         print(f"Procesando tabla {i}... (columnas: {len(tabla.columns)})")

         # Verificar si la tabla tiene al menos 2 columnas
         if len(tabla.columns) < 2:
            print(f"  ⚠ Tabla {i} ignorada (muy pocas columnas)")
            continue

         if i == 1:
            # Primera tabla: eliminar primeras 4 filas y tomar últimas 2 columnas
            tabla_limpia = tabla.iloc[4:, -2:].copy()
         else:
            # Resto de tablas: tomar últimas 2 columnas
            tabla_limpia = tabla.iloc[:, -2:].copy()

         # Resetear columnas a índices genéricos antes de concatenar
         tabla_limpia.columns = range(len(tabla_limpia.columns))

         # Agregar a la lista
         datos_limpios.append(tabla_limpia)

      # Concatenar todas las tablas
      df_final = pd.concat(datos_limpios, ignore_index=True)

      # Renombrar columnas
      df_final.columns = ['Distrito', 'Ubigeo']

      # Guardar en CSV
      df_final.to_csv('ubigeo_distritos.csv', index=False, encoding='utf-8-sig')

      print(f"\n✓ Datos exportados exitosamente a 'ubigeo_distritos.csv'")
      print(f"Total de registros: {len(df_final)}")
      print("\nPrimeras 5 filas:")
      print(df_final.head())

   else:
      print("No se pudieron leer las tablas del PDF")

except Exception as e:
   print(f"Error al leer el PDF: {e}")
