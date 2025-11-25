# Repositório papai-noel-correios 🎅🎁

Contém Script Python que acessa a página da **[Campanha Papai Noel dos Correios](https://blognoel.correios.com.br/blognoel/index.php)** e baixa as informações para visualização e filtragem convenientes das cartas.

Verificado nos anos 2024 e 2025 com Python 3.11.

## Instruções

Antes de rodar o script, realize as seguintes operações:

- instale as dependências necessárias (comandos a seguir);
- altere as variáveis UserID e UserPW com as suas credenciais dos Correios;
- altere as variáveis OptionUF e OptionCity com o estado e a cidade de interesse respectivamente (devem coincidir com as opções do site);
- altere a pasta de download definido na variável FolderLocal (opcional).

### Comandos

- python -m pip install requests
- python -m pip install selenium
