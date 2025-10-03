##Obtener el día de hoy
from datetime import datetime
from playwright.sync_api import sync_playwright, Page

URL="https://e-consulta.sunat.gob.pe/cl-at-ittipcam/tcS01Alias"
def obtener_tipo_cambio_sunat():
  try:
     with sync_playwright() as p:
      browser = p.chromium.launch(headless=False)
      page = browser.new_page()
      page.goto(URL)
      page.wait_for_load_state('networkidle')
      page.wait_for_selector('#holder-calendar')

      # Esperar el elemento con clase 'today'
      today_element = page.locator('td.today')
      today_element.wait_for()

      # Extraer el día
      dia = today_element.locator('div.date').inner_text()

      # Extraer tipo de cambio compra
      compra = today_element.locator('div.normal-all-day').inner_text()
      compra_valor = compra.replace('Compra', '').strip()

      # Extraer tipo de cambio venta
      venta = today_element.locator('div.pap-all-day').inner_text()
      venta_valor = venta.replace('Venta', '').strip()

      # Extraer fecha completa del atributo data-date
      fecha = today_element.get_attribute('data-date')

      print(f"Fecha: {fecha}")
      print(f"Día: {dia}")
      print(f"Tipo de Cambio Compra: {compra_valor}")
      print(f"Tipo de Cambio Venta: {venta_valor}")

      browser.close()

      return {
        'fecha': fecha,
        'dia': dia,
        'compra': compra_valor,
        'venta': venta_valor
      }
  except Exception as e:
    return f"Error al obtener el tipo de cambio: {e}"

resultado = obtener_tipo_cambio_sunat()
print(resultado)