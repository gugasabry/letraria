# Atualizações pelo GitHub

O Letraria se atualiza sozinho a partir do repositório público
**https://github.com/gugasabry/letraria**. Este guia explica como o repositório
precisa estar organizado e como publicar uma versão nova.

## Como funciona

1. Ao abrir, o jogo testa a Internet em segundo plano.
   - **Sem Internet:** o Léo pergunta se a criança quer conectar. "Sim, conectar" abre a
     tela de Wi-Fi, que procura redes e pede a senha num teclado na tela.
     A mesma tela fica em **Configurações → Internet e Wi-Fi**.
   - **Com Internet:** o jogo lê o arquivo `VERSION` do GitHub:
     `https://raw.githubusercontent.com/gugasabry/letraria/main/VERSION`
2. Se a versão do GitHub for **maior** que a do arquivo `VERSION` local, o Léo avisa
   que há atualização. A atualização também pode ser pedida em
   **Configurações → Atualizar o jogo**.
3. Ao aceitar, o jogo baixa o repositório inteiro em `.zip`
   (`https://codeload.github.com/gugasabry/letraria/zip/refs/heads/main`), confere se o
   pacote é mesmo do Letraria (precisa ter `main.py` e `VERSION`), grava só os arquivos
   que mudaram e reinicia sozinho.

**O progresso não é perdido.** Perfis, estrelas e ranking ficam fora da pasta do jogo
(`~/.local/share/letraria` no TV Box, `%LOCALAPPDATA%\letraria` no Windows). As pastas
`.venv`, `venv`, `.git`, `.idea` e `__pycache__` da instalação nunca são tocadas.

O código fica em `core/updater.py` (versão, download e instalação) e `core/network.py`
(teste de Internet e Wi-Fi). As telas são `scenes/update_scene.py` e
`scenes/wifi_scene.py`.

## Regras do repositório

| Regra | Por quê |
| --- | --- |
| Repositório **público** | O TV Box baixa sem login nem token. |
| Branch **`main`** | É a branch que o jogo consulta (`UPDATE_BRANCH` em `config.py`). |
| `main.py` e `VERSION` **na raiz** do repositório | O instalador recusa pacotes sem eles. Não coloque o jogo dentro de uma subpasta. |
| Inclua `assets/`, `voice/`, `uppbeat/` e `content/` | O TV Box joga offline: imagens, músicas e vozes precisam vir no pacote. |
| **Não use Git LFS** | O `.zip` do GitHub traz só "ponteiros" no lugar de arquivos LFS, e o jogo quebraria. |
| Nenhum arquivo acima de 100 MB | Limite do GitHub. O jogo inteiro tem hoje cerca de 120 MB. |
| Não envie `.venv/`, `__pycache__/`, `letraria.zip`, `capturas/` | Já estão no `.gitignore`. |

O `.gitattributes` força quebra de linha LF nos `.sh` e `.py`. Assim os scripts baixados
pelo TV Box rodam sem precisar do `sed -i 's/\r$//'`.

Estrutura esperada na raiz do repositório:

```
letraria/
├── VERSION              ← número da versão (ex.: 1.0.0)
├── main.py
├── config.py
├── publicar.bat         ← envia o jogo e aumenta o VERSION
├── run_tvbox.sh
├── instalar_tvbox.sh
├── assets/  content/  core/  data/  graphics/  scenes/  ui/  tools/  tests/
├── voice/               ← MP3 das falas (gerados por tools/gerar_vozes.py)
├── uppbeat/             ← músicas
├── .gitignore
└── .gitattributes
```

## Entrar na conta do GitHub (Windows)

O Git está instalado. Ele **não pede a senha da conta no terminal** e o
`publicar.bat` **não guarda senha**. Desde 2021 o GitHub recusa a senha da conta
no `git push`. O que vale é um acesso salvo pelo Windows, criado numa página do
navegador.

O nome e o e-mail do autor já ficam no Git. Eles só identificam o commit. Não
servem de senha:

```powershell
git config --global user.name "gugasabry"
git config --global user.email "guga_sabry@hotmail.com"
```

Para autorizar o envio, na pasta do jogo:

```powershell
cd C:\Users\guga_\OneDrive\Documentos\Letraria
.\publicar.bat --entrar
```

O que acontece, nesta ordem:

1. O programa avisa que a senha não entra no comando.
2. Abre uma janela do **Git Credential Manager** e, em seguida, o navegador na
   página de login do GitHub.
3. No site, entre com **guga_sabry@hotmail.com** e a senha da conta. Se o GitHub
   pedir código por e-mail ou aplicativo, digite esse código na própria página.
4. O site pergunta se o Git Credential Manager pode acessar a conta. Confirme.
5. O Windows guarda esse acesso. Nas próximas publicações o navegador não abre.

Se a janela ficar atrás do editor, olhe a barra de tarefas. Não digite a senha
no PowerShell. Se o login for interrompido, rode `.\publicar.bat --entrar` de novo.

## Primeira publicação (Windows)

1. O Git já foi instalado com `winget install --id Git.Git -e`. Se um terminal
   antigo não achar o comando `git`, feche e abra o terminal.
2. O repositório **letraria** precisa estar público e vazio (sem README) em
   https://github.com/gugasabry/letraria.
3. Entre na conta, se ainda não entrou: `.\publicar.bat --entrar`.
4. Publique a 1.0.0. O comando cria o Git local, mantém o `VERSION` em `1.0.0`
   e envia a branch `main`:

```powershell
cd C:\Users\guga_\OneDrive\Documentos\Letraria
.\publicar.bat --primeira
```

Confira se `https://raw.githubusercontent.com/gugasabry/letraria/main/VERSION`
mostra `1.0.0`. O GitHub pode levar alguns minutos para servir esse arquivo.

## Publicar uma versão nova

1. Faça as mudanças e teste no computador:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe main.py --check
```

2. Se mudou alguma fala, gere as vozes novas (precisa de Internet):

```powershell
.\.venv\Scripts\python.exe tools\gerar_vozes.py
```

3. Publique com o `publicar.bat`. Ele aumenta o `VERSION`, grava o `pyproject.toml`
   com o mesmo número, commita e envia. O acesso salvo no passo `--entrar` é
   reutilizado. O navegador só abre de novo se esse acesso tiver sido apagado.
   Sem o número maior, nenhum TV Box atualiza. A comparação é a do jogo:
   `1.0.10` é maior que `1.0.9`.

```powershell
.\publicar.bat --correcao "o que foi corrigido"
.\publicar.bat --conteudo "o que entrou de novo"
.\publicar.bat --grande "a mudança grande"
```

| Comando | Exemplo |
| --- | --- |
| `--correcao` | `1.0.0` → `1.0.1` |
| `--conteudo` | `1.0.1` → `1.1.0` |
| `--grande` | `1.1.0` → `2.0.0` |

Para ver o plano sem enviar: `.\publicar.bat --simular --correcao "texto"`.

Os TV Boxes com Internet veem a versão nova na próxima vez que o jogo abrir. O GitHub
pode levar até 5 minutos para servir o `VERSION` novo.

## Testar antes de liberar para todos

Use uma branch de teste e aponte só um aparelho para ela:

```powershell
git checkout -b teste
# ... mudanças, aumente VERSION ...
git push -u origin teste
```

No TV Box de teste:

```sh
LETRARIA_UPDATE_BRANCH=teste ./run_tvbox.sh
```

Quando estiver tudo certo, junte com a `main` (`git checkout main`,
`git merge teste`, `git push`).

## Wi-Fi no TV Box

A tela de Wi-Fi usa o NetworkManager (`nmcli`). O `instalar_tvbox.sh` já instala o
`network-manager`, põe o usuário no grupo `netdev` e cria a regra do polkit que deixa o
jogo conectar redes sem pedir senha de administrador.

Em um TV Box instalado antes desta versão, rode uma vez:

```sh
cd /home/unboxing/Letraria
sed -i 's/\r$//' instalar_tvbox.sh && sh instalar_tvbox.sh
sudo reboot
```

Para testar o Wi-Fi pelo terminal: `nmcli device wifi list`.

## Variáveis úteis

| Variável | Efeito |
| --- | --- |
| `LETRARIA_NO_NETWORK=1` | Desliga o teste de Internet, a pergunta do Léo e a checagem de versão. |
| `LETRARIA_UPDATE_REPO=usuario/repo` | Usa outro repositório (padrão `gugasabry/letraria`). |
| `LETRARIA_UPDATE_BRANCH=nome` | Usa outra branch (padrão `main`). |
| `LETRARIA_FAKE_WIFI=1` | Simula redes Wi-Fi (senha `letraria123`) para testar a tela. |

## Problemas comuns

| Sintoma | Causa provável |
| --- | --- |
| Nunca aparece "Nova versão" | `VERSION` não foi aumentado, a branch não é `main` ou o repositório é privado. |
| "O pacote não parece ser do Letraria" | `main.py` ou `VERSION` não estão na raiz do repositório. |
| Imagens ou vozes quebradas depois de atualizar | Arquivos enviados com Git LFS, ou faltou enviar `assets/` ou `voice/`. |
| "Sem permissão para mudar o Wi-Fi" | Rode de novo o `instalar_tvbox.sh` e reinicie o TV Box. |
| "Pouco espaço livre" | Libere espaço no cartão/eMMC (`df -h`). |
| O terminal pede senha e recusa | A senha da conta não funciona no Git. Rode `publicar.bat --entrar` e entre no navegador. |
| Janela de login não aparece | Olhe a barra de tarefas. Rode `publicar.bat --entrar` de novo. |

Arquivos apagados do repositório **não** são apagados dos TV Boxes; eles ficam lá sem
uso. Se precisar remover algo de verdade, faça pelo `ssh`.
