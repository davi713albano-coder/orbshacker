<div align="center">
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:1e1f22,55:3c45a5,100:5865f2&height=200&section=header&text=orbshacker%20BR&fontSize=64&fontColor=ffffff&fontAlignY=55&animation=fadeIn" width="100%"/>

<br/>

[![Python](https://img.shields.io/badge/Python-3.8+-3572A5?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Platform](https://img.shields.io/badge/Windows-Only-555555?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/davi713albano-coder/orbshacker)
[![Discord](https://img.shields.io/badge/Discord-Game%20Spoofer-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.com)
[![License](https://img.shields.io/badge/License-GPL%20v3-c0392b?style=for-the-badge&logo=opensourceinitiative&logoColor=white)](./LICENSE)

<br/>

*Versão em Português (PT-BR) com interface moderna no PowerShell, cronômetros ao vivo e logo 2D do Discord.*

> **Créditos e origem:** Este repositório é um fork/versão aprimorada do projeto original [**strykey/orbshacker**](https://github.com/strykey/orbshacker) criado por **Strykey / Daniel Pires / Pannenkoekisus**, redistribuído sob a mesma licença **GPL v3**.

<br/>

<img src="./assets/preview.gif" alt="Preview animado da interface do Orbshacker BR no Windows PowerShell" width="760"/>

</div>

---

## O que é o orbshacker?

O **orbshacker** é uma ferramenta para Windows que simula processos de jogos para completar missões de **Orbs do Discord** (*Quests*) sem precisar baixar centenas de gigabytes de jogos.

Ele consulta a API pública oficial do Discord para descobrir o nome exato do `.exe` esperado por cada jogo, cria uma cópia leve em segundo plano e mantém o processo rodando pelo tempo da missão (**padrão `15:05`**). O Discord lê a lista de processos do Windows, reconhece o jogo e contabiliza a missão normalmente.

- Sem modificação no cliente do Discord.
- Sem injeção de código e sem acesso à sua conta ou token.
- Sem janelas popup espalhadas pela tela.

---

## Novidades desta versão BR

- **Interface moderna com `rich` em Português (PT-BR):** textos humanizados, cards arredondados, tabelas limpas e paleta inspirada no Discord (Blurple `#5865F2`).
- **Ícone oficial do Discord animado em Pixel-Art 2D TrueColor:** renderizado direto no terminal com blocos duplos (`▀`/`▄`/`█`) a partir do SVG oficial do Clyde, com piscadas naturais, olhadinha pro lado e piscadinha comemorativa ao concluir missões — usando **DEC Mode 2026** para zero flicker.
- **Cronômetros ao vivo direto no PowerShell:** sem janelinha Tkinter separada — os processos rodam silenciosamente em segundo plano enquanto o painel exibe barras de progresso e contagem regressiva ao vivo, auto-organizados no próprio terminal.
- **Duração padrão `15:05`:** 15 minutos e 5 segundos de margem para garantir 100% da missão (editável em `MM:SS` pelo menu).
- **Navegação por setas (`↑`/`↓` + `Enter`) sem flicker:** também aceita digitar o número direto ou `Esc` para voltar.
- **Menu de Configurações e Gerenciador de Jogos:** ligue/desligue a auto-limpeza (`AUTO_DELETE`), altere o tempo ou pasta de destino e encerre jogos ativos sem editar arquivos manualmente.

---

## Requisitos

- **Windows 10/11** (recomendado rodar no Windows Terminal ou PowerShell)
- **Python 3.8+**
- **Discord** aberto durante a execução

---

## Instalação e Uso

```powershell
git clone https://github.com/davi713albano-coder/orbshacker.git
cd orbshacker
pip install -r requirements.txt
python orbshacker.py
```

*(Também funciona com `python -m orbshacker`.)*

### Passo a passo rápido
1. Abra o **Discord** e aceite a missão (Quest) do jogo.
2. Rode `python orbshacker.py`.
3. Escolha **Buscar jogo no Discord**, procure o nome do jogo e confirme.
4. O cronômetro de **`15:05`** começa a contar ao vivo direto no PowerShell — você pode iniciar vários jogos ao mesmo tempo e acompanhar todos no painel.
5. Quando aparecer **`✔ Pronto!`** (`00:00`), resgate seus Orbs no Discord.

---

## Modos disponíveis

| Opção | Modo | Quando usar |
| :---: | :--- | :--- |
| `1` | **Buscar jogo no Discord** | Maioria das missões de jogos (usa a API oficial do Discord + backup GitHub). |
| `2` | **Modo Steam Quest** | Jogos que exigem que a Steam reconheça o jogo (`appmanifest_<appid>.acf`). Para Demos, inclua `Demo` na busca. |
| `3` | **Digitar `.exe` manualmente** | Quando o jogo não aparece na busca ou não tem `.exe` cadastrado. |
| `4` | **Cronômetros e jogos ativos** | Encerrar um jogo específico, parar todos ou limpar concluídos. |
| `5` | **Configurações** | Ajustar duração (`MM:SS`), ativar/desativar auto-limpeza e pasta de destino (`settings.json`). |

---

## Aviso Legal e Licença

> **Apenas para fins educacionais.** Este software é fornecido para estudo do funcionamento da detecção de jogos do Discord. O uso indevido pode violar os Termos de Serviço do Discord. Use por sua conta e risco.

Distribuído sob a licença **GNU General Public License v3 (GPL v3)** — veja [LICENSE](./LICENSE).
Código original © 2026 **Strykey / Daniel Pires / Pannenkoekisus** ([strykey/orbshacker](https://github.com/strykey/orbshacker)). Modificações da interface BR e painel ao vivo por **davi713albano-coder**.
