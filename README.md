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
- Janela compacta (pode minimizar) para detecção garantida pelo Discord.

---

## Novidades desta versão BR

- **Interface moderna com `rich` em Português (PT-BR):** textos humanizados, cards arredondados, tabelas limpas e paleta inspirada no Discord (Blurple `#5865F2`).
- **Clyde 2D reativo com 4 estados animados (DEC Mode 2026 sem flicker):**
  - 🔴 **Dormindo (`Discord fechado`):** ícone e borda ficam vermelhos com olhinhos fechados e `zZ` flutuando até você abrir o Discord.
  - 🟣 **Online (`Discord aberto`):** Blurple clássico com piscadas naturais e olhadinha discreta pro lado.
  - ⚡ **Modo Gamer (`Em atividade`):** Blurple elétrico + olhos verde-neon acompanhando o jogo + LED vivo e borda verde.
  - 🏆 **Vitória (`Missão concluída`):** Verde esmeralda + olhinhos felizes `^ ^` + brilhos dourados nos cantos.
- **Status do Discord ao vivo no banner:** detecta automaticamente se o `Discord.exe` (estável, PTB ou Canary) está aberto no Windows.
- **Cronômetros ao vivo direto no PowerShell + janela leve de detecção:** o painel exibe barras de progresso e contagem regressiva ao vivo no terminal, enquanto cada jogo abre uma janelinha compacta (que você pode minimizar) para garantir que o Discord detecte o processo e conte os Orbs.
- **Alerta sonoro + notificação do Windows ao concluir:** quando algum cronômetro zerar (`00:00`), toca um aviso discreto e envia notificação nativa do Windows (configurável no menu).
- **Cache local de 24h da base de jogos:** abre instantaneamente sem precisar baixar os 25 mil jogos toda vez (com botão para atualizar quando quiser).
- **Navegação por setas + seleção múltipla + Jogos Recentes:** use `↑`/`↓` nos menus e resultados da busca, marque **vários jogos de uma vez com `Espaço`** e repita jogos recentes com 1 clique.
- **Duração padrão `15:05`:** 15 minutos e 5 segundos de margem para garantir 100% da missão (editável em `MM:SS` pelo menu **Configurações**).

---

## Requisitos

- **Windows 10/11** (recomendado rodar no Windows Terminal ou PowerShell)
- **Python 3.8+** *(opcional se baixar o `.exe` pronto nas Releases)*
- **Discord** aberto durante a execução

---

## Instalação e Uso

### Opção 1 — Executável pronto (sem instalar Python)
Baixe o `orbshacker.exe` mais recente na aba [**Releases**](https://github.com/davi713albano-coder/orbshacker/releases/latest) e execute.

### Opção 2 — Rodar pelo código-fonte (recomendado)

```powershell
git clone https://github.com/davi713albano-coder/orbshacker.git
cd orbshacker
pip install -r requirements.txt
python orbshacker.py
```

*(Também funciona com `python -m orbshacker`.)*

### Passo a passo rápido
1. Abra o **Discord** e aceite a missão (Quest) do jogo.
2. Rode `python orbshacker.py` (o banner já confirma `● Discord: Aberto e pronto`).
3. Escolha **Buscar jogo no Discord**, procure o jogo, navegue com `↑`/`↓` (ou marque vários com `Espaço`) e aperte `Enter`.
4. O cronômetro de **`15:05`** começa a contar ao vivo direto no PowerShell.
5. Quando aparecer **`✔ Pronto!`** (`00:00`) e tocar a notificação do Windows, resgate seus Orbs no Discord.

---

## Modos disponíveis

| Opção | Modo | Quando usar |
| :---: | :--- | :--- |
| `1` | **Buscar jogo no Discord** | Maioria das missões — setas `↑`/`↓` + `Espaço` para iniciar vários jogos juntos. |
| `2` | **Jogos recentes** | Repete seus últimos jogos iniciados com 1 clique (também aceita `Espaço` p/ vários). |
| `3` | **Modo Steam Quest** | Jogos que exigem que a Steam reconheça o jogo (`appmanifest_<appid>.acf`). Para Demos, inclua `Demo` na busca. |
| `4` | **Digitar `.exe` manualmente** | Quando o jogo não aparece na busca ou não tem `.exe` cadastrado. |
| `5` | **Cronômetros e jogos ativos** | Encerrar um jogo específico, parar todos ou limpar concluídos. |
| `6` | **Configurações** | Ajustar duração (`MM:SS`), alertas, auto-limpeza, pasta e atualizar cache do Discord. |

---

## Aviso Legal e Licença

> **Apenas para fins educacionais.** Este software é fornecido para estudo do funcionamento da detecção de jogos do Discord. O uso indevido pode violar os Termos de Serviço do Discord. Use por sua conta e risco.

Distribuído sob a licença **GNU General Public License v3 (GPL v3)** — veja [LICENSE](./LICENSE).
Código original © 2026 **Strykey / Daniel Pires / Pannenkoekisus** ([strykey/orbshacker](https://github.com/strykey/orbshacker)). Modificações da interface BR e painel ao vivo por **davi713albano-coder**.
