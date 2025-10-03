import requests
from bs4 import BeautifulSoup
from datetime import datetime

URL = "https://e-consulta.sunat.gob.pe/cl-at-ittipcam/tcS01Alias"

def obtener_tipo_cambio_sunat():

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36'
        # Add other headers like 'Accept-Language', 'Referer', etc., if needed
    }

    try:
        # Hacer request HTTP
        response = requests.get(URL, timeout=10,headers=headers)
        response.raise_for_status()

        # Parsear HTML
        soup = BeautifulSoup(response.content, 'html.parser')

        # Debug: Guardar HTML para ver qué recibe
        with open('debug_response.html', 'w', encoding='utf-8') as f:
            f.write(soup.prettify())

        print("HTML guardado en debug_response.html")

        # Buscar el elemento con clase 'today'
        today_element = soup.find('td', class_='today')

        if not today_element:
            print("No se encontró el elemento con clase 'today'")
            # Intentar buscar por otras clases
            all_tds = soup.find_all('td', class_='calendar-day')
            print(f"Encontrados {len(all_tds)} elementos td.calendar-day")
            return None

        # Extraer datos
        dia = today_element.find('div', class_='date').text.strip()
        fecha = today_element.get('data-date')

        # Extraer compra
        compra_div = today_element.find('div', class_='normal-all-day')
        compra_valor = compra_div.text.replace('Compra', '').strip()

        # Extraer venta
        venta_div = today_element.find('div', class_='pap-all-day')
        venta_valor = venta_div.text.replace('Venta', '').strip()

        return {
            'fecha': fecha,
            'dia': dia,
            'compra': compra_valor,
            'venta': venta_valor
        }
    except Exception as e:
        print(f"Error al obtener tipo de cambio: {e}")
        return None

print(obtener_tipo_cambio_sunat())