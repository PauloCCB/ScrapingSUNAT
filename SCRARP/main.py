

from sunat_scraper import SunatScrapper


def consultar_ruc(ruc: str):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False) #Se abre el navegador Chrome (lo ves en tu pantalla porque headless=False)
        page = browser.new_page() # Se crea una nueva pestaña vacía
        
        # Navegar a la página
        page.goto('https://e-consultaruc.sunat.gob.pe/cl-ti-itmrconsruc/FrameCriterioBusquedaWeb.jsp')
        
        # Ingresar RUC
        page.fill('#txtRuc', ruc)
        
        # Click en buscar
        page.click('#btnAceptar')
        
        # Esperar a que cargue la nueva página
        # Espera a que la página termine de cargar completamente
        page.wait_for_load_state('networkidle')

        page.wait_for_selector('h4.list-group-item-heading')
        
        # Obtener el DOM completo
        #html_content = page.content()
        # Extraer el texto del h4
        ruc_info = page.locator('h4.list-group-item-heading').nth(1).inner_text()
                # Separar RUC y nombre si lo necesitas
        ruc_numero, nombre = ruc_info.split(' - ')
        tipo_contribuyente=page.locator('p.list-group-item-text').nth(0).inner_text()
        nombre_comercial=page.locator('p.list-group-item-text').nth(1).inner_text()

        fecha_inicio_actividades=page.locator('p.list-group-item-text').nth(3).inner_text()

        activo=False
        if((page.locator('p.list-group-item-text').nth(4).inner_text())=="ACTIVO") :
            activo=True
        
        condicion_contribuyente=page.locator('p.list-group-item-text').nth(5).inner_text()

        texto_completo_domicilio_fiscal=page.locator('p.list-group-item-text').nth(6).inner_text()
        """if texto_completo_domicilio_fiscal == "-":
                return {
                    "direccion": "No especificado",
                    "departamento": "No especificado", 
                    "provincia": "No especificado",
                    "distrito": "No especificado"
                }"""

        partes = texto_completo_domicilio_fiscal.rsplit("-", 2)
        if len(partes) == 3:
                distrito = partes[2].strip()
                provincia = partes[1].strip()
                direccion_y_depto = partes[0].strip()

                partes_direccion = direccion_y_depto.rsplit(" ", 1)
                if len(partes_direccion) == 2:
                    departamento = partes_direccion[1].strip()
                    direccion = partes_direccion[0].strip()
                else:
                    direccion = direccion_y_depto
                    departamento = "No especificado"
        else:
            direccion = texto_completo_domicilio_fiscal.strip()
            departamento = provincia = distrito = "No especificado"
        
        tabla_rubros=page.locator('.tblResultado').nth(0)
        primera_fila = tabla_rubros.locator('tr').nth(0)
        segunda_fila = tabla_rubros.locator('tr').nth(1)
        actividad_economica1 =  primera_fila.text_content()
        actividad_economica2=segunda_fila.text_content()

        tabla_agente=page.locator('.tblResultado').nth(3)
        agente_retencion=True

        primera_fila=tabla_agente.locator('tr').nth(0).text_content()

        if(primera_fila=="NINGUNO"):
            agente_retencion=False
            

        page.click('.btnInfNumTra')
        page.wait_for_load_state('networkidle')

        """html_content=page.content()
        
        with open('archivo2.html','w',encoding='utf-8') as archivo2:
            archivo2.write(html_content)"""

        ultima_fila = page.locator('table.table tbody tr').last
        cantidad_trabajadores = ultima_fila.locator('td').nth(1).text_content()
        cantidad_prestoradores_servicios = ultima_fila.locator('td').nth(3).text_content()
        

        page.click('.btnNuevaConsulta')
        page.wait_for_load_state('networkidle')

        page.click('.btnInfRepLeg')
        page.wait_for_load_state('networkidle')

        """html_content=page.content()
        with open('archivo3.html','w',encoding='utf-8') as archivo3:
            archivo3.write(html_content)
        
        browser.close()"""

        primera_fila=page.locator('table.table tbody tr').first

        tipoDocumento=primera_fila.locator('td').nth(0).text_content()
        nroDocumento= primera_fila.locator('td').nth(1).text_content()
        nombre_representante= primera_fila.locator('td').nth(2).text_content()
        cargo= primera_fila.locator('td').nth(3).text_content()
        fechaDesde= primera_fila.locator('td').nth(4).text_content()
        
        return {
            'numeroDocumento': ruc_numero,
            'tipoContribuyente':tipo_contribuyente,
            'razonSocial': nombre,
            'nombreComercial':nombre_comercial,
            'fechaInicioActividades':fecha_inicio_actividades,
            "activo":activo,
            "condicion_contribuyente":condicion_contribuyente,
            "direccion":direccion,
            "distrito":distrito,
            "provincia":provincia,
            "departamento":departamento,
            "actividadEconomica":actividad_economica1,
            "actividadEconomica2":actividad_economica2,
            "agenteRetencion":agente_retencion,
            "cantidadTrabajadores":cantidad_trabajadores,
            "prestadoresdeServicios":cantidad_prestoradores_servicios,
            "tipoDocumento":tipoDocumento,
            "nroDocumento":nroDocumento,
            "nombre_representante":nombre_representante,
            "cargo":cargo,
            "fechaDesde":fechaDesde
        }




# Ejemplo de uso
##print(consultar_ruc('20525955096'))

# Instanciar la clase
scraper = SunatScrapper()

# Llamar al método consultar_ruc
resultado = scraper.consultar_ruc('20601243513')
print(resultado)
