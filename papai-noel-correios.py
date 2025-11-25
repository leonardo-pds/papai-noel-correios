import json
import os
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait
from urllib.parse import urlsplit

# ------ Parâmetros ------
# Credenciais
UserID = ""
UserPW = ""

FolderLocal = os.path.join(os.path.expanduser("~"), 'Desktop\Cartas')
FolderImages = os.path.join(FolderLocal, 'images')
FileJson = os.path.join(FolderLocal, 'data.json')

StartURL="https://blognoel.correios.com.br/core/seguranca/entrar.php?url=https://blognoel.correios.com.br/adocao/index.php"
OptionUF="RJ"
OptionCity="RIO DE JANEIRO"

# ------ Navigation (Básico) ------

def Navigation_CreateWebDriver():
    service = webdriver.FirefoxService(log_output=os.devnull)
    option = webdriver.FirefoxOptions()
    return webdriver.Firefox(options=option, service=service)

def Navigation_SelectOption_ByIdAndOptionText(webDriver, select_id, option_text, timeout=10):
    element = webDriver.find_element(By.ID, select_id)

    WebDriverWait(webDriver, timeout).until(
        lambda d: any(option.text.strip() == option_text for option in element.find_elements(By.TAG_NAME, 'option'))
    )

    select = Select(element)
    select.select_by_visible_text(option_text)

def Navigation_DownloadImage(urlImage, folderDownload):
    image_name = os.path.basename(urlsplit(urlImage).path)

    if not os.path.exists(folderDownload):
        os.makedirs(folderDownload)

    pathImage = os.path.join(folderDownload, image_name)

    if os.path.exists(pathImage):
        return pathImage

    response = requests.get(urlImage, stream=True)
    if response.status_code == 200:
        with open(pathImage, 'wb') as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)
        return pathImage
    return None

# ------ Navigation (Específico) ------

def Navigation_SubmitSignIn (webDriver):
    element = webDriver.find_element(By.ID, "username")
    element.send_keys(UserID)

    element = webDriver.find_element(By.ID, "password")
    element.send_keys(UserPW)

    element = webDriver.find_element(By.NAME, "submitBtn")
    element.click()

def Navigation_SelectStateAndCity (webDriver):
    idUf = "uf"
    Navigation_SelectOption_ByIdAndOptionText(webDriver, idUf, OptionUF)

    idCity = "cidade"
    Navigation_SelectOption_ByIdAndOptionText(webDriver, idCity, OptionCity)

    element = webDriver.find_element(By.ID, "btn-buscar-cartas-por-uf")
    element.click()

def Navigation_ExtractLetterInfos(webDriver, numPages=20):

    def TryGetCartaData(carta):

        def GetValueByXPath(label):
            elems = carta.find_elements(By.XPATH, f".//p[b[text()='{label}']]")
            if not elems or ":" not in elems[0].text:
                return None
            return elems[0].text.split(":", 1)[1].strip()

        try:
            sexo = carta.get_attribute("data-sexo")
            if not sexo:
                return False

            presente = carta.get_attribute("data-presente")
            if not presente:
                return False

            numero = GetValueByXPath("Carta Nº:")
            if not numero:
                return False

            idade_text = GetValueByXPath("Idade:")
            if not idade_text:
                return False

            cidade = GetValueByXPath("Cidade:")
            if not cidade:
                return False

            link = carta.find_elements(By.CLASS_NAME, "iframe")
            if not link or not link[0].get_attribute("href"):
                return False
            detail_link = link[0].get_attribute("href")

            img = carta.find_elements(By.TAG_NAME, "img")
            if not img or not img[0].get_attribute("src"):
                return False
            image_src = img[0].get_attribute("src")

            return {
                "Idade": idade_text,
                "Sexo": sexo,
                "Presente": presente,
                "Número": numero,
                "Cidade": cidade,
                "Detalhes": detail_link,
                "Imagem": image_src,
            }

        except:
            return False

    data = []
    for i in range(1, numPages + 1):
        print(f"Processando página {i}...")

        try:
            cartaElements = WebDriverWait(webDriver, 10).until(
                EC.presence_of_all_elements_located((By.CLASS_NAME, "carta"))
            )
        except:
            cartaElements = []

        for carta in cartaElements:
            cartaData = WebDriverWait(driver, 4).until(lambda d: TryGetCartaData(carta))

            print(f"Download de imagem {cartaData['Número']}: {cartaData['Imagem']}...")
            localImagePath = Navigation_DownloadImage(cartaData['Imagem'], FolderImages)
            cartaData['Imagem'] = localImagePath

            data.append(cartaData)

        if i != numPages:
            try:
                elementButton = WebDriverWait(webDriver, 4).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn-proxima-pagina')]"))
                )
                elementButton.click()
            except:
                print("Botão de próxima página não encontrado. Pesquisa finalizada.")
                return data

    return data

# ------ Outros ------

def CreateFolder():
    os.makedirs(FolderLocal, exist_ok=True)

def LettersDataToJsonFile(data, filePath):
    with open(filePath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def JsonFileToLettersData(filePath):
    with open(filePath, 'r', encoding='utf-8') as f:
        return json.load(f)

def BuildLettersHTML(jsonFile, columnCount=4):
    data = JsonFileToLettersData(jsonFile)
    folderRelative = os.path.relpath(FolderImages, FolderLocal)

    presentsCount = {}
    for carta in data:
        presente = carta['Presente']
        if presente in presentsCount:
            presentsCount[presente] += 1
        else:
            presentsCount[presente] = 1
    sortedPresentes = sorted(presentsCount.items(), key=lambda item: item[1], reverse=True)

    htmlContent = f"""
    <html>
    <head>
        <title>Cartas Correios</title>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .summary {{ margin-bottom: 20px; padding: 10px; border: 1px solid #ccc; background-color: #f9f9f9; }}
            .summary table {{ width: 60%; border-collapse: collapse; }}
            .summary td {{ padding: 5px; text-align: left; cursor: pointer; color: blue; text-decoration: underline; }}
            .cartas-container {{ display: flex; flex-wrap: wrap; gap: 20px; }}
            .carta {{ border: 1px solid #ccc; padding: 10px; width: 250px; }}
            .carta img {{ max-width: 240px; max-height: 240px; width: auto; height: auto; }}
            .carta h3 {{ text-align: center; }}
            .carta-details {{ margin-top: 10px; }}
            .category-cell.selected {{ font-weight: bold; }}
        </style>

        <script>
            function filterCartas(type) {{
                const cartas = document.querySelectorAll('.carta');
                cartas.forEach(carta => {{
                    if (type === 'TODAS' || carta.getAttribute('data-presente') === type) {{
                        carta.style.display = 'block';
                    }} else {{
                        carta.style.display = 'none';
                    }}
                }});
            }}
        </script>
    </head>
    <body>
        <div class="summary">
            <h2>Categorias:</h2>
            <table>
                <tr>
    """

    currentColumn = 0
    htmlContent += f'<td class="category-cell selected" onclick="filterCartas(\'TODAS\')">TODAS</td>'
    currentColumn += 1
    for presente, count in sortedPresentes:
        if currentColumn >= columnCount:
            htmlContent += "</tr><tr>"
            currentColumn = 0
        htmlContent += f'<td class="category-cell" onclick="filterCartas(\'{presente}\')">{presente}: {count}</td>'
        currentColumn += 1
    htmlContent += "</tr>"

    htmlContent += """
        </table>
        <h2>Idade:</h2>
        <label for="minAge">Idade Mínima:</label>
        <input id="minAge" type="number" value="0" style="width: 60px; margin-right: 10px;">
        <label for="maxAge">Idade Máxima:</label>
        <input id="maxAge" type="number" value="100" style="width: 60px; margin-right: 10px;">
        <button onclick="filterByAge()">Aplicar Filtro</button>
    </div>
    <div class="cartas-container">
    """

    htmlContent += """
            </table>
        </div>
        <div class="cartas-container">
    """

    for carta in data:
        local_image_path = os.path.join(folderRelative, os.path.basename(carta['Imagem']))
        path = local_image_path.replace("\\", "\\\\")

        htmlContent += f"""
        <div class="carta" data-presente="{carta['Presente']}">
            <h3>Carta Nº {carta['Número']}</h3>
            <img src="{local_image_path}" alt="Carta Image" onclick="showPopup('{path}')">
            <div class="carta-details">
                <p><b>Idade:</b> {carta['Idade']}</p>
                <p><b>Sexo:</b> {carta['Sexo']}</p>
                <p><b>Pedido:</b> {carta['Presente']}</p>
                <p><b>Cidade:</b> {carta['Cidade']}</p>
            </div>
        </div>
        """

    htmlContent += """
        <div id="popup" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background-color:rgba(0,0,0,0.8); z-index:1000; justify-content:center; align-items:center; overflow:auto;">
            <div style="position:relative; background:white; padding:10px; border-radius:5px; max-width:95%; max-height:95%; overflow:auto;">
                <button onclick="rotateImage()" style="position:absolute; top:10px; left:10px; z-index:1001;">Rotate</button>
                <input id="zoomInput" type="number" value="100" style="position:absolute; top:10px; left:70px; z-index:1001; width:60px; text-align:center;" 
                    oninput="validateZoom()" placeholder="Zoom %">
                <img id="popupImage" src="" style="max-width:100%; max-height:100%; transform:rotate(0deg);">
            </div>
        </div>
        <script>
            let currentRotation = 0;
            let currentZoom = 100;
            let currentCategory = 'TODAS';

            function showPopup(imageSrc) {
                const popup = document.getElementById('popup');
                const popupImage = document.getElementById('popupImage');
                popupImage.src = imageSrc;
                popup.style.display = 'flex';
                currentRotation = 0;
                currentZoom = 100; // Reset zoom to 100%
                popupImage.style.transform = 'rotate(0deg) scale(' + currentZoom / 100 + ')';
                document.getElementById('zoomInput').value = currentZoom;
            }

            function closePopup() {
                const popup = document.getElementById('popup');
                popup.style.display = 'none';
            }

            function rotateImage() {
                currentRotation = (currentRotation + 90) % 360;
                const popupImage = document.getElementById('popupImage');
                popupImage.style.transform = `rotate(${currentRotation}deg) scale(${currentZoom / 100})`;
            }

            function validateZoom() {
                const zoomInput = document.getElementById('zoomInput');
                let zoomValue = parseInt(zoomInput.value);

                if (isNaN(zoomValue) || zoomValue <= 0) {
                    zoomInput.value = currentZoom;
                    return;
                }

                currentZoom = zoomValue;
                const popupImage = document.getElementById('popupImage');
                popupImage.style.transform = `rotate(${currentRotation}deg) scale(${currentZoom / 100})`;
            }

            document.addEventListener('keydown', function (event) {
                if (event.key === 'Escape') {
                    closePopup();
                }
            });

            function filterCartas(type) {
                currentCategory = type;
                applyFilters();
                highlightCurrentCategory();  
            }

            function highlightCurrentCategory() {
                document.querySelectorAll(".category-cell").forEach(td => {
                    td.classList.remove("selected");
                });

                const cell = document.querySelector(
                    `td.category-cell[onclick="filterCartas('${currentCategory}')"]`
                );

                if (cell) {
                    cell.classList.add("selected");
                }
            }

            function filterByAge() {
                applyFilters();
            }

            function applyFilters() {
                const parsedMinAge = parseInt(document.getElementById('minAge').value);
                const minAge = isNaN(parsedMinAge) ? 0 : parsedMinAge;
                const parsedMaxAge = parseInt(document.getElementById('maxAge').value);
                const maxAge = isNaN(parsedMaxAge) ? 100 : parsedMaxAge;

                const cartas = document.querySelectorAll('.carta');
                cartas.forEach(carta => {
                    const ageText = carta.querySelector('.carta-details p:nth-child(1)').innerText.replace('Idade:', '').trim().toLowerCase();
                    const isMonths = ageText.includes("mês") || ageText.includes("meses");
                    const age = isMonths ? 0 : parseInt(ageText, 10);

                    const category = carta.getAttribute('data-presente');
                    const matchesCategory = (currentCategory === 'TODAS' || category === currentCategory);
                    const matchesAge = (age >= minAge && age <= maxAge);

                    carta.style.display = (matchesCategory && matchesAge) ? 'block' : 'none';
                });
            }
        </script>
    """

    htmlContent += """
        </div>
    </body>
    </html>
    """

    htmlFilePath = os.path.join(FolderLocal, 'cartas.html')
    with open(htmlFilePath, 'w', encoding='utf-8') as f:
        f.write(htmlContent)
    print(f"HTML gerado: {htmlFilePath}")

# main
fetchData = True
maxPages = 60

if fetchData:
    CreateFolder()

    driver = Navigation_CreateWebDriver()
    driver.get(StartURL)

    Navigation_SubmitSignIn(driver)
    Navigation_SelectStateAndCity(driver)

    lettersData = Navigation_ExtractLetterInfos(driver, maxPages)
    LettersDataToJsonFile(lettersData, FileJson)

BuildLettersHTML(FileJson)