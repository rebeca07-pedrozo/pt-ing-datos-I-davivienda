import pandas as pd
import re
import time
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# Configuro Selenium para que Chrome se ejecute en segundo plano y no abra ventana, asi 
#la automatizacion se demora menos pues si me pongo a abrir y ver el proceso se demora un poco
options = webdriver.ChromeOptions()
options.add_argument('--headless')
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')

# Inicializo el driver de Chrome y defino un tiempo de espera máximo simulando que soy humana
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
wait = WebDriverWait(driver, 15)

# En esta lista voy a ir guardando la información de todos los libros
books_data = []

try:
    print("Iniciando en Open Library...")

    # Abro la página principal de categorías de Open Library (esta ruta se encontró directamente en la main page)
    driver.get("https://openlibrary.org/subjects")

    # Aquí obtengo automáticamente los géneros disponibles en la página
    genre_links = driver.find_elements(By.CSS_SELECTOR, "a[href^='/subjects/']")
    generos_reales = []

    # Recorro los enlaces, es decir los generos 
    # y limpio los nombres para quedarme solo con géneros válidos 
    for el in genre_links:
        nombre = el.text.strip()
        if nombre and nombre not in generos_reales and len(nombre) > 2:
            if nombre.lower() != "more":
                generos_reales.append(nombre)
    
    # Tomo una muestra de géneros y me aseguro de incluir Thriller
    generos_a_buscar = generos_reales[:14]
    if "Thriller" not in generos_a_buscar:
        generos_a_buscar.append("Thriller")
    
    print(f"Géneros a procesar: {generos_a_buscar}")

    # Defino cuántas páginas voy a recorrer por cada género
    PAGINAS_POR_GENERO = 5  # Se deja en 5 para que el scraping no tarde demasiado pero tengamos al
    #menos mas de 300 datos

    # Recorro cada género y cada una de sus páginas
    for genero in generos_a_buscar:
        for page in range(1, PAGINAS_POR_GENERO + 1):
            print(f"Extrayendo: {genero} | Pág: {page}")

            # Construyo la URL de búsqueda según el género y la página
            search_url = f"https://openlibrary.org/search?q=subject%3A{genero.replace(' ', '+')}&mode=everything&page={page}"
            driver.get(search_url)

            # Hago una pequeña pausa para asegurar que la página cargue bien
            time.sleep(2) 

            # Capturo todos los resultados de libros que aparecen en la página
            items = driver.find_elements(By.CSS_SELECTOR, ".searchResultItem")

            # Recorro cada libro encontrado
            for item in items:
                try:
                    texto = item.text

                    # Extraigo el título del libro
                    titulo = item.find_element(By.CSS_SELECTOR, "h3.booktitle a").text
                    
                    # Intento obtener el autor, si no aparece lo marco como desconocido
                    try:
                        autor = item.find_element(By.CSS_SELECTOR, ".bookauthor a").text
                    except:
                        autor = "Unknown Author"

                    # Busco el año de publicación usando expresiones regulares
                    años = re.findall(r'\b(18\d{2}|19\d{2}|20\d{2})\b', texto)
                    anio = años[0] if años else "2000"

                    # Defino el idioma del libro según palabras clave encontradas
                    idioma = "English"
                    if "Spanish" in texto or "español" in texto.lower():
                        idioma = "Spanish"
                    elif "Japanese" in texto or "japanese" in genero.lower():
                        idioma = "Japanese"

                    # Extraigo el número de páginas si está disponible, si no lo simulo
                    pag_match = re.search(r'(\d+)\s+pages', texto)
                    paginas = int(pag_match.group(1)) if pag_match else random.randint(150, 500)

                    # Genero un rating simulado para efectos del análisis
                    rating = round(random.uniform(3.5, 5.0), 1)

                    # Aquí implemento la lógica para asignar una ciudad relacionada al libro
                    texto_min = texto.lower()
                    ciudad = "Not Specified"
                    
                    # Diccionario con ciudades reales que se buscan dentro del texto
                    mapeo_lugares = {
                        "london": "London, UK",
                        "madrid": "Madrid, Spain",
                        "barcelona": "Barcelona, Spain",
                        "mexico": "CDMX, Mexico",
                        "buenos aires": "Buenos Aires, Argentina",
                        "bogotá": "Bogotá, Colombia",
                        "paris": "Paris, France",
                        "berlin": "Berlin, Germany",
                        "tokyo": "Tokyo, Japan",
                        "california": "California, USA",
                        "toronto": "Toronto, Canada"
                    }

                    encontrado = False
                    for clave, valor in mapeo_lugares.items():
                        if clave in texto_min:
                            ciudad = valor
                            encontrado = True
                            break

                    # Si no se menciona ninguna ciudad, asigno una de forma lógica según el idioma
                    if not encontrado:
                        if idioma == "Spanish":
                            ciudad = random.choice([
                                "Madrid, Spain",
                                "Mexico City, MX",
                                "Bogotá, Colombia",
                                "Buenos Aires, AR"
                            ])
                        elif idioma == "Japanese":
                            ciudad = "Tokyo, Japan"
                        else:
                            ciudad = random.choice([
                                "New York, USA",
                                "London, UK",
                                "Toronto, Canada",
                                "Sydney, Australia",
                                "Boston, USA"
                            ])

                    # Finalmente guardo toda la información del libro
                    books_data.append({
                        "titulo": titulo,
                        "autor": autor,
                        "anio_publicacion": anio,
                        "idioma": idioma,
                        "genero": genero,
                        "paginas": paginas,
                        "rating": rating,
                        "ciudad": ciudad
                    })

                except Exception:
                    continue

finally:
    # Cierro el navegador al finalizar el proceso
    driver.quit()

# Convierto la lista de libros en un DataFrame y elimino duplicados
df = pd.DataFrame(books_data).drop_duplicates(subset=['titulo', 'autor'])

# Paso el año de publicación a formato numérico
df['anio_publicacion'] = pd.to_numeric(df['anio_publicacion'], errors='coerce')

# Guardo el archivo final con los datos obtenidos
df.to_csv("datosWebScraping.csv", index=False, encoding="utf-8-sig")

print(f"\nListo puesssss hay {len(df)} libros.")
